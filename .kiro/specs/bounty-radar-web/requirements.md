# Bounty Radar Web Dashboard — Requirements

## Overview
Render the same audited `data/opportunities.json` the CLI scores as a single static HTML dashboard (`dashboard.html`), generated locally with zero dependencies and no network calls at view time.

## Requirements
1. The dashboard MUST show the same ranking the CLI prints (score, verdict, prize, deadline, name, blocker, next action).
2. Status MUST be visually distinct: ACTIVE / IN_FLIGHT / BLOCKED / CLOSED with the blocker text shown, not hidden.
3. Generation MUST be a one-command step: `python3 src/radar.py --html` writes `dashboard.html` next to the CLI output.
4. The page MUST have zero external dependencies (no CDN, no fonts, no JS libraries) so it renders offline and inside a repo preview.
5. Data MUST remain the single source of truth: the HTML is generated from `opportunities.json`; no duplicated numbers in hand-written HTML.
6. The page MUST state the counting rule in plain text: only verified received money counts toward the $10,000,000 goal; pipeline amounts are not earnings.

## Out of scope
- No backend, no login, no live fetching.
- No editing from the page; edits happen in the JSON file.
