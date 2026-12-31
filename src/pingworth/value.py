"""Is this ping worth it? Learns from a small random pilot, then weighs today's visit against losing the user."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .world import KINDS, NONE, Log, State, World

ACTIVE_EDGES = np.array([1, 3, 6, 10])  # visits in the last 14 days: 0, 1-2, 3-5, 6-9, 10+
BANDS = ["0 visits", "1-2 visits", "3-5 visits", "6-9 visits", "10+ visits"]
MOST = 7  # pings in the last 7 days


def band(active: np.ndarray) -> np.ndarray:
    return np.searchsorted(ACTIVE_EDGES, active, side="right")


@dataclass
class Learned:
    """What the pilot showed, for each activity band, recent pings and kind of ping."""

    base: np.ndarray  # [band] chance of a visit with no ping
    lift: np.ndarray  # [band, recent, kind] extra chance of a visit because of the ping
    opens: np.ndarray  # [band, kind] share of pings opened
    off: np.ndarray  # [band, recent, kind] chance of turning notifications off
    gone: float  # share of those people who delete the app
    extra: np.ndarray  # [band, kind] average extra visits for each ping, to compare with opens


def _smooth(hits: np.ndarray, n: np.ndarray, prior: np.ndarray, weight: float) -> np.ndarray:
    """Pulls small samples towards a safer average."""
    return (hits + weight * prior) / (n + weight)


def learn(log: Log) -> Learned:
    t = log.table()
    b, r, k = band(t["active"]), np.minimum(t["recent"], MOST), t["kind"]
    quiet = k == NONE
    base = np.array([t["visit"][quiet & (b == i)].mean() for i in range(len(BANDS))])
    extra = t["visit"] - base[b]
    nb, nk = len(BANDS), len(KINDS)
    lift, opens = np.zeros((nb, nk)), np.zeros((nb, nk))
    for j in range(nk):
        m = k == j
        overall = extra[m].mean()
        for i in range(nb):
            c = m & (b == i)
            lift[i, j] = _smooth(extra[c].sum(), c.sum(), overall, 500)
            opens[i, j] = t["opened"][c].mean()
    # One shared slope for tiredness: how the extra visits and the switch-offs move with recent pings.
    sent = ~quiet
    low, high = sent & (r <= 1), sent & (r >= 3)
    gap = r[high].mean() - r[low].mean()
    ratio = max(extra[high].mean(), 1e-4) / max(extra[low].mean(), 1e-4)
    fade = float(np.clip(-np.log(ratio) / gap, 0, 1))
    grow = float(np.clip(np.log(max(t["off"][high].mean(), 1e-5) / max(t["off"][low].mean(), 1e-5)) / gap, 0, 1))
    steps, middle = np.arange(MOST + 1), r[sent].mean()
    off_rate = np.array(
        [
            [_smooth(t["off"][(k == j) & (b == i)].sum(), ((k == j) & (b == i)).sum(), t["off"][k == j].mean(), 2000) for j in range(nk)]
            for i in range(nb)
        ]
    )
    return Learned(
        base,
        np.maximum(lift, 0)[:, None, :] * np.exp(-fade * (steps - middle))[None, :, None],
        opens,
        np.minimum(off_rate[:, None, :] * np.exp(grow * (steps - middle))[None, :, None], 1),
        float(t["gone"].sum() / max(t["off"].sum(), 1)),
        np.maximum(lift, 0),
    )


@dataclass
class Plan:
    choice: np.ndarray  # [days left, band, recent] kind to send, or NONE
    worth: np.ndarray  # [days left, band, recent, kind] extra visits from sending instead of waiting
    price: np.ndarray  # [days left, band, recent, kind] future visits put at risk


def make_plan(m: Learned, days: int) -> Plan:
    """Works back from the last day. The value of a user is the visits still to come, and a switch-off loses part of it."""
    nb, nk = len(BANDS), len(KINDS)
    recent = np.arange(MOST + 1)
    keep = recent * 6 / 7  # one seventh of last week's pings drop out of the window each day
    future = np.zeros((nb, MOST + 1))  # visits still to come from a user who can be reached
    choice = np.full((days + 1, nb, MOST + 1), NONE)
    worth, price = np.zeros((days + 1, nb, MOST + 1, nk)), np.zeros((days + 1, nb, MOST + 1, nk))

    def at(x: np.ndarray) -> np.ndarray:
        return np.array([np.interp(x, recent, f) for f in future])

    for left in range(1, days + 1):
        after = left - 1
        wait = m.base[:, None] + at(keep)
        lost = at(np.minimum(keep + 1, MOST)) - (1 - m.gone) * m.base[:, None] * after  # what a switch-off costs
        risk = m.off * np.maximum(lost, 0)[:, :, None]
        send = m.base[:, None, None] + m.lift + at(np.minimum(keep + 1, MOST))[:, :, None] - risk
        worth[left], price[left] = send - wait[:, :, None], risk
        best = send.argmax(2)
        choice[left] = np.where(send.max(2) > wait, best, NONE)
        future = np.maximum(send.max(2), wait)
    return Plan(choice, worth, price)


# --- the usual rules -------------------------------------------------------------------------------------------------


def pilot(state: State, rng: np.random.Generator) -> np.ndarray:
    """Half of the days no ping, otherwise a random kind. Random is what makes the comparison fair."""
    n = len(state.active)
    return np.where(rng.random(n) < 0.5, NONE, rng.integers(0, len(KINDS), n))


def never(state: State, rng: np.random.Generator) -> np.ndarray:
    return np.full(len(state.active), NONE)


def daily(m: Learned):
    """One ping a day, of the kind this person opens most."""
    return lambda s, rng: m.opens[band(s.active)].argmax(1)


def weekly_cap(m: Learned, cap: int):
    """The common rule: the most opened kind, up to a weekly limit."""
    return lambda s, rng: np.where(s.recent < cap, m.opens[band(s.active)].argmax(1), NONE)


def best_openers(m: Learned, cap: int = 3):
    """Ping only the people who open the most: the more active half."""
    return lambda s, rng: np.where((s.recent < cap) & (band(s.active) >= 2), m.opens[band(s.active)].argmax(1), NONE)


def pingworth(m: Learned, days: int):
    """Always looks the same number of days ahead, so it never burns users near the end of a test to look good."""
    plan = make_plan(m, days)
    return lambda s, rng: plan.choice[days, band(s.active), np.minimum(s.recent, MOST)]


def policies(m: Learned, days: int) -> dict:
    return {
        "No pings at all": never,
        "One a day": daily(m),
        "Up to 3 a week": weekly_cap(m, 3),
        "Up to 1 a week": weekly_cap(m, 1),
        "Only people who open a lot": best_openers(m),
        "PingWorth": pingworth(m, days),
    }


__all__ = ["World", "learn", "make_plan", "policies"]
