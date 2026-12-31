# Decisions and limits

## Decisions

**The goal is visits, not opens.** An open from someone who was coming anyway is worth nothing.

**The pilot is random.** Without random days with no ping, the extra visits cannot be known. That has a price: some pilot users are lost too.

**It always looks 90 days ahead.** My first version counted down to the end of the test. It then sent more pings near the end, because losing users no longer mattered. That raised its score, but it is not what a real app should do, so I removed it. The extra visits in the main test went from +0.88 to +0.81, and deleted apps halved, from 2.6% to 1.3%.

**A cap ships first.** The PRD launches the simple rule before this one, because the simple rule brings most of the gain.

**It works with activity levels, not a prediction for each person.** The whole plan fits in one small table that anyone can check.

## How it was tested

- Rules were scored on 20,000 new users who were not in the pilot, ten times, in five different worlds.
- The rules never see the hidden traits: how often a person would visit, what they like, and how easily they get annoyed.
- All results: [results.csv](../data/results.csv).

## What this does not prove

- **How people react is my assumption.** In the main test, one ping makes about 0.2% to 0.6% of average users turn notifications off, and a quarter of those delete the app. Your numbers may be very different.
- **The gap between opens and extra visits depends on those assumptions.** The direction should hold, because a person who was coming anyway cannot be brought back. The size may not.
- **PingWorth is slightly behind the cap on visits** in three of the five tests, including the main one. Its case is fewer lost users.
- Pings here do not build a habit. If yours do, sending more is worth more.
- People turn notifications off only after a ping. In real life some do it anyway.
- One visit counts the same as another. A purchase is worth more than a glance.
