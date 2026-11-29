# Bounty Radar

Rank public bounties, hackathons and gigs by how close they are to **real,
verifiable cash** for a solo operator — no hype, no "pipeline" money.

## The problem

Bounty boards are full of big prize pools with hidden costs: submission
credits that run out, residency rules that disqualify you, wallet top-ups,
deadlines that pass before you can even submit. Bounty Radar scores every
opportunity on the four things that actually decide whether it pays:

| Axis | What it measures |
|---|---|
| proximity | how close to payout (deadline near, verdict date known) |
| amount | prize / payout size |
| autonomy | can one person deliver it alone with skills on hand |
| zero_cost | zero upfront money, no wallet top-up, no purchase, no private key |

Each axis 0–5, total 0–20. ≥14 = GO, 10–13 = MAYBE, below 10 = SKIP.
A `blocked` or `closed` status overrides the score — a great prize you
cannot legally submit is worth zero.

## Run it

```bash
python3 src/radar.py            # rank everything
python3 src/radar.py --min 12   # only score >= 12
python3 src/radar.py --json     # machine-readable output
python3 src/radar.py --html     # write dashboard.html (zero-dependency static page)
```

No dependencies, Python 3.8+ stdlib only.

## Kiro specs

`.kiro/steering/product.md` states the product and scoring rules;
`.kiro/specs/bounty-radar-web/requirements.md` specifies the dashboard.
The project is built with Kiro's spec-driven workflow and is also the
submission for [Kiroween 2026](https://kiroween.devpost.com/) (Frankenstein
category, $100,000 prize pool, deadline 2026-12-04 14:00 PT).

## Data

`data/opportunities.json` is a curated, hand-verified list. Every entry
carries its source URL, deadline, verdict date, next action and blocker.
Entries are verified against the source before they are added — no scraped
guesses, no invented prizes.

## Status

Built for [SLAY HACKS 2026](https://slay-hacks-2026.devpost.com/) (Devpost,
AI theme, $5,000 prize pool, deadline 2026-12-07). This tool is itself the
submission: it is the system its author uses to decide what to work on next.
