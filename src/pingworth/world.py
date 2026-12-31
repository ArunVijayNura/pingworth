"""Made-up app users whose true reactions are known. The policies never see these hidden traits."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

KINDS = ["Offer", "Reminder", "New content"]
PILOT_DAYS, DAYS = 21, 90
NONE = -1


@dataclass
class World:
    """All numbers here are assumptions. Change them and run the comparison again."""

    pull: tuple = (0.05, 0.09, 0.07)  # chance that a ping brings back an average user who would not have come that day
    mute: tuple = (0.006, 0.002, 0.003)  # chance that one ping makes an average user turn notifications off
    leave: float = 0.25  # share of those people who delete the app instead
    tired: float = 0.25  # each ping in the last week lowers the pull and raises the risk by about this much
    opens_anyway: float = 0.6  # chance that a person who was coming anyway comes in through the ping


@dataclass
class Users:
    visit: np.ndarray  # chance of a visit on a day with no ping
    likes: np.ndarray  # personal pull of each kind of ping
    touchy: np.ndarray  # how easily pings annoy this person

    @classmethod
    def make(cls, rng: np.random.Generator, n: int) -> Users:
        return cls(np.clip(rng.beta(0.9, 3.2, n), 0.01, 0.95), rng.lognormal(-0.18, 0.6, (n, 3)), rng.lognormal(-0.32, 0.8, n))


@dataclass
class State:
    """What the app can see on a given day."""

    day: int
    active: np.ndarray  # visits in the last 14 days, 0 to 14
    recent: np.ndarray  # pings in the last 7 days
    reachable: np.ndarray  # still has the app, with notifications on


@dataclass
class Log:
    rows: list = field(default_factory=list)

    def table(self) -> dict[str, np.ndarray]:
        return {k: np.concatenate([r[k] for r in self.rows]) for k in self.rows[0]}


Policy = Callable[[State, np.random.Generator], np.ndarray]


def run(world: World, users: Users, policy: Policy, rng: np.random.Generator, days: int, log: Log | None = None, start: dict | None = None) -> dict:
    """Plays `days` days. `policy` returns a kind of ping for each user, or NONE."""
    n = len(users.visit)
    s = start or {
        "installed": np.ones(n, bool),
        "on": np.ones(n, bool),
        "visits": rng.random((n, 14)) < users.visit[:, None],
        "pings": np.zeros((n, 7), bool),
    }
    s = {k: v.copy() for k, v in s.items()}
    total, sent, opened, by_day = np.zeros(n), np.zeros(n), np.zeros(n), []
    pull, mute = np.array(world.pull), np.array(world.mute)
    for day in range(days):
        reachable = s["installed"] & s["on"]
        state = State(day, s["visits"].sum(1), s["pings"].sum(1), reachable)
        kind = np.where(reachable, policy(state, rng), NONE)
        got = kind != NONE
        k = np.where(got, kind, 0)
        weary = np.exp(-world.tired * state.recent)
        came = s["installed"] & (rng.random(n) < users.visit)
        # People who hardly visit are harder to bring back, but not impossible.
        chance = np.minimum(pull[k] * users.likes[np.arange(n), k] * weary * (0.5 + 1.5 * users.visit), 1)
        brought = got & ~came & (rng.random(n) < chance)
        visit = came | brought
        by_ping = brought | (got & came & (rng.random(n) < world.opens_anyway * weary))
        off = got & (rng.random(n) < np.minimum(mute[k] * users.touchy * np.exp(world.tired * state.recent), 1))
        gone = off & (rng.random(n) < world.leave)
        if log is not None:
            r = reachable
            keep = {"active": state.active, "recent": state.recent, "kind": kind, "visit": visit, "opened": by_ping, "off": off, "gone": gone}
            log.rows.append({name: v[r] for name, v in keep.items()})
        s["on"] &= ~off
        s["installed"] &= ~gone
        s["visits"] = np.column_stack([s["visits"][:, 1:], visit])
        s["pings"] = np.column_stack([s["pings"][:, 1:], got])
        total, sent, opened = total + visit, sent + got, opened + by_ping
        by_day.append((visit.mean(), (s["installed"] & s["on"]).mean()))
    return {
        "visits": total.mean(),
        "sent": sent.mean(),
        "opens": opened.sum() / max(sent.sum(), 1),
        "reachable": (s["installed"] & s["on"]).mean(),
        "left": 1 - s["installed"].mean(),
        "by_day": np.array(by_day),
        "end": s,
    }
