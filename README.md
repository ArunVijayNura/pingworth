# 🔔 PingWorth

**Is this notification worth sending?** PingWorth weighs the visit you gain today against the chance of losing the user for good.

**[▶ Try it live](https://pingworth.streamlit.app/)** · [![CI](https://github.com/ArunVijayNura/pingworth/actions/workflows/ci.yml/badge.svg)](https://github.com/ArunVijayNura/pingworth/actions/workflows/ci.yml)

![Deciding on one ping](docs/img/demo.png)

> The users are made up, so the true effect of every ping is known. No real product data is used.

## What I found

**One ping a day brought fewer visits than sending nothing.** After 90 days, more than half of the users could no longer be reached, and 13.5% had deleted the app.

20,000 made-up users, 90 days, average of ten runs:

| Rule | Extra visits per user | Pings per user | Still reachable | Deleted the app |
|---|--:|--:|--:|--:|
| No pings at all | 0 | 0 | 100% | 0% |
| One a day | **-0.84** | 62 | 46% | 13.5% |
| Only people who open a lot | +0.41 | 17 | 95% | 1.4% |
| Up to 1 a week | +0.57 | 12 | 98% | 0.6% |
| Up to 3 a week | **+0.83** | 33 | 89% | 2.7% |
| **PingWorth** | **+0.81** | **22** | **95%** | **1.3%** |

1. **A simple cap does most of the work.** Three a week brings as many visits as PingWorth. PingWorth needs a third fewer pings and loses half as many users.
2. **Open rate points at the wrong people.** The most active users opened 23% of pings, and the least active 4%. The extra visits were about the same, near 2%. Active users were coming anyway.
3. **The kind of ping matters.** Reminders paid off. Offers got opened, but cost more visits than they brought.

## When this does not hold

| If the users were different | Up to 3 a week | PingWorth |
|---|--:|--:|
| Pings work twice as well | **+1.95** | +1.85 |
| Pings work half as well | +0.25 | **+0.31** |
| Users are twice as easy to annoy | +0.54 | **+0.63** |
| Users are half as easy to annoy | **+0.99** | +0.95 |

**If people love your notifications, use a cap and stop there.** PingWorth earns its place when pings are weak or users are easily annoyed.

## How it works

1. **Run a small random pilot.** For three weeks, half of the days have no ping. This shows which visits would have happened anyway.
2. **Learn three things** for each activity level: extra visits, switch-offs, and how fast people get tired.
3. **Price the risk.** A switch-off costs all the visits that later pings would have brought. A deleted app costs every visit.
4. **Send only if the gain is bigger than the price,** looking 90 days ahead.

## Try it

```bash
git clone https://github.com/ArunVijayNura/pingworth && cd pingworth
pip install -e ".[app,dev]"
streamlit run app/app.py
pytest                          # 13 tests
python -m pingworth.compare     # rebuild the results
```

## Product docs

- [PRD](docs/PRD.md): users, requirements, metrics, launch plan
- [Decisions and limits](docs/DECISIONS.md): choices, and what this does not prove

Related: [TrialBridge](https://github.com/ArunVijayNura/trialbridge) (one tailored nudge a day in a free trial) and [LiftLab](https://github.com/ArunVijayNura/liftlab) (did the ads cause those sales?).

MIT licence.
