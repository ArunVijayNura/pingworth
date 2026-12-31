"""Runs every rule on the same users.   python -m pingworth.compare"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .value import learn, pilot, policies
from .world import DAYS, PILOT_DAYS, Log, Users, World, run

WORLDS = {
    "Main": {},
    "Pings work twice as well": {"pull": (0.10, 0.18, 0.14)},
    "Pings work half as well": {"pull": (0.025, 0.045, 0.035)},
    "Users are twice as easy to annoy": {"mute": (0.012, 0.004, 0.006)},
    "Users are half as easy to annoy": {"mute": (0.003, 0.001, 0.0015)},
}


def one(job: tuple) -> list[dict]:
    name, seed, n = job
    world, rng = World(**WORLDS[name]), np.random.default_rng(seed)
    log = Log()
    run(world, Users.make(rng, n), pilot, rng, PILOT_DAYS, log)
    m = learn(log)
    fresh = Users.make(rng, n)  # the rules are scored on people who were not in the pilot
    rows = []
    for rule, policy in policies(m, DAYS).items():
        r = run(world, fresh, policy, np.random.default_rng(seed + 1), DAYS)
        rows.append({"world": name, "seed": seed, "rule": rule} | {k: r[k] for k in ("visits", "sent", "opens", "reachable", "left")})
    return rows


def compare(seeds: int = 10, n: int = 20_000, first: int = 1000) -> pd.DataFrame:
    jobs = [(w, first + 10 * s, n) for w in WORLDS for s in range(seeds)]
    with ProcessPoolExecutor(4) as pool:
        df = pd.DataFrame([row for rows in pool.map(one, jobs) for row in rows])
    quiet = df[df["rule"] == "No pings at all"].set_index(["world", "seed"])["visits"]
    df["extra"] = df["visits"] - quiet.reindex(pd.MultiIndex.from_frame(df[["world", "seed"]])).to_numpy()
    return df


if __name__ == "__main__":
    df = compare()
    out = df.groupby(["world", "rule"], sort=False)[["visits", "extra", "sent", "opens", "reachable", "left"]].mean()
    out["extra_spread"] = df.groupby(["world", "rule"], sort=False)["extra"].std()
    print(out.round(3).to_string())
    out.round(4).to_csv(Path(__file__).resolve().parents[2] / "data/results.csv")
