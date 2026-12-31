# PRD: PingWorth

## Problem

Every team wants to send a notification, and each one looks good alone: it gets opens. The cost shows up later and belongs to nobody. People turn notifications off or delete the app, and then no team can reach them.

## Users

| User | What they need |
|---|---|
| **Lifecycle manager** | A yes or no for each person and message, with the reason |
| **Product manager** | One shared limit, so teams stop competing for the same user |
| **App user** | Fewer messages, and only useful ones |

*These are starting assumptions. The first step for a real version is a small random pilot.*

## Requirements

| # | Requirement | Priority |
|---|---|---|
| 1 | Count only visits that would not have happened anyway | Must |
| 2 | Put a price on losing a user, and show it | Must |
| 3 | Decide for each activity level, kind of ping and recent pings | Must |
| 4 | Say "send nothing" when nothing is worth it | Must |
| 5 | Never block messages people asked for, such as order updates and security codes | Must |
| 6 | Keep a small group on random pings, so the numbers stay true | Must |
| 7 | Choose the time of day | Next |
| 8 | Include email and in-app messages in the same limit | Later |

**Not in scope:** writing the message. A better message beats a better rule.

## Metrics

- **North star:** visits per user in 90 days, against a group that gets no pings.
- **Input:** share of users who can still be reached.
- **Guardrails:** deleted apps; notifications turned off; complaints.
- **Do not use:** open rate as a goal. It rewards pinging people who were coming anyway.

## Launch plan

1. **Pilot.** Three weeks of random pings for a small share of users.
2. **Start with a cap.** Launch "up to 3 a week" for everyone. It is one line of code and brings most of the gain.
3. **Test PingWorth against the cap** for 90 days. Keep it only if it loses fewer users at the same number of visits.
4. **Stop rule:** if visits fall more than 1% below the cap group, go back to the cap.
