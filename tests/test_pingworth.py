from dataclasses import replace
from functools import lru_cache

import numpy as np
import pytest

from pingworth.value import BANDS, MOST, band, learn, make_plan, never, pilot, policies
from pingworth.world import DAYS, KINDS, NONE, PILOT_DAYS, Log, State, Users, World, run


@lru_cache
def learned(n=12_000, **world):
    rng, log = np.random.default_rng(4), Log()
    run(World(**world), Users.make(rng, n), pilot, rng, PILOT_DAYS, log)
    return learn(log)


def play(rule, days=30, n=3000, world=None):
    rng = np.random.default_rng(9)
    return run(world or World(), Users.make(rng, n), rule, np.random.default_rng(2), days)


def test_no_pings_means_nobody_is_lost():
    r = play(never)
    assert r["sent"] == 0 and r["reachable"] == 1 and r["left"] == 0


def test_the_same_seed_gives_the_same_result():
    assert play(never)["visits"] == play(never)["visits"]


def test_people_who_switched_off_get_no_pings():
    always = World(mute=(1, 1, 1))
    r = play(lambda s, rng: np.zeros(len(s.active), int), days=60, world=always)
    assert r["sent"] < 25 and r["reachable"] < 0.05


def test_pilot_is_about_half_quiet_and_otherwise_even():
    s = State(0, np.zeros(40_000), np.zeros(40_000), np.ones(40_000, bool))
    k = pilot(s, np.random.default_rng(1))
    assert (k == NONE).mean() == pytest.approx(0.5, abs=0.02)
    assert [(k == i).mean() for i in range(3)] == pytest.approx([1 / 6] * 3, abs=0.02)


def test_bands_cover_every_activity_level():
    assert list(band(np.array([0, 1, 2, 3, 5, 6, 9, 10, 14]))) == [0, 1, 1, 2, 2, 3, 3, 4, 4] and len(BANDS) == 5


def test_opens_flatter_active_users():
    m = learned()
    assert (m.opens[-1] > 4 * m.opens[0]).all()  # active users open far more
    assert (m.extra[-1] < 2 * m.extra[0]).all()  # but the extra visits are nowhere near as far apart


def test_risk_grows_and_pull_fades_with_recent_pings():
    m = learned()
    assert (np.diff(m.off, axis=1) >= 0).all() and (np.diff(m.lift, axis=1) <= 0).all()


def test_plan_sends_only_when_worth_it():
    p = make_plan(learned(), DAYS)
    sends = p.choice[DAYS] != NONE
    assert ((p.worth[DAYS].max(2) > 0) == sends).all() and 0 < sends.sum() < sends.size


def test_plan_goes_quiet_for_tired_people():
    p = make_plan(learned(), DAYS)
    assert (p.choice[DAYS][:, 0] != NONE).all() and (p.choice[DAYS][:, MOST] == NONE).all()


def test_more_harm_means_fewer_pings():
    m = learned()
    calm = (make_plan(m, DAYS).choice[DAYS] != NONE).sum()
    m2 = replace(m, off=np.minimum(m.off * 3, 1))
    assert (make_plan(m2, DAYS).choice[DAYS] != NONE).sum() < calm


def test_useless_pings_are_never_sent():
    m = learned()
    zero = replace(m, lift=m.lift * 0)
    assert (make_plan(zero, DAYS).choice[DAYS] == NONE).all()


def test_every_rule_returns_known_kinds():
    s = State(0, np.arange(15), np.arange(15) % 8, np.ones(15, bool))
    for rule in policies(learned(), DAYS).values():
        assert set(rule(s, np.random.default_rng(0))) <= {NONE, *range(len(KINDS))}


def test_loses_fewer_people_than_a_cap_of_three():
    rules = policies(learned(), DAYS)
    ours, cap = play(rules["PingWorth"], 90, 8000), play(rules["Up to 3 a week"], 90, 8000)
    assert ours["reachable"] > cap["reachable"] and ours["sent"] < cap["sent"]
