# Bounty Radar — Product Steering

## What it is
A zero-cost, zero-dependency tool that scores public bounties, hackathons and gigs on the four axes that decide whether money actually arrives, and ranks them so the operator works the highest-scoring one first.

## Scoring (each axis 1–5)
- **Proximity to payout**: how soon and how certainly a verdict/payment lands.
- **Amount**: prize / contract size.
- **Autonomy**: can it be delivered end-to-end without anyone else's hands (no client calls, no identity steps, no third-party approval)?
- **Zero cost**: no upfront money, no wallet, no paid credits, no purchase.

## Statuses (kill dead lines before work starts)
- ACTIVE — worth working now.
- IN_FLIGHT — submitted, waiting on a verdict; check on the verdict date.
- BLOCKED — a named blocker stops it (credits exhausted, login needed, residency rule). Do not chase.
- CLOSED — verified ineligible or over. Archived, never re-opened without new evidence.

## Non-goals
- No scraping behind logins, no fake accounts, no invented prices or credentials.
- No paid APIs, no wallet connections, no private keys.
- Data is a hand-audited JSON file: every entry carries source URL, deadline and verdict date.
