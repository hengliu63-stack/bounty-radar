#!/usr/bin/env python3
"""Bounty Radar — rank public bounties / hackathons / gigs by how close they are
to real, verifiable cash for a solo operator.

Scoring (each axis 0-5, total 0-20):
  proximity  — how close to payout (deadline near, verdict date known, no waitlist)
  amount     — prize / payout size
  autonomy   — can one person deliver it alone with skills on hand
  zero_cost  — zero upfront money, no wallet top-up, no purchase, no private key

Usage:
  python3 src/radar.py                 # rank everything in data/opportunities.json
  python3 src/radar.py --min 12         # only show score >= 12
  python3 src/radar.py --add ...        # (see --help) add one opportunity
  python3 src/radar.py --json           # machine-readable output
"""
import argparse
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DATA = HERE / "data" / "opportunities.json"

WEIGHTS = {"proximity": 1.0, "amount": 1.0, "autonomy": 1.0, "zero_cost": 1.0}


def load():
    if not DATA.exists():
        return []
    return json.loads(DATA.read_text(encoding="utf-8"))


def score(o):
    s = o.get("score", {})
    total = sum(WEIGHTS[k] * float(s.get(k, 0)) for k in WEIGHTS)
    return round(total, 1)


def verdict(total, status=""):
    if status in ("blocked", "closed"):
        return status.upper()
    if total >= 14:
        return "GO"
    if total >= 10:
        return "MAYBE"
    return "SKIP"


def rank(opps):
    ranked = sorted(opps, key=score, reverse=True)
    for o in ranked:
        o["_total"] = score(o)
        o["_verdict"] = verdict(o["_total"], o.get("status", ""))
    return ranked


def render(opps, min_score=0):
    rows = [o for o in rank(opps) if o["_total"] >= min_score]
    print(f"{'SCORE':>5}  {'VERDICT':<6}  {'PRIZE':>10}  {'DEADLINE':<12}  NAME")
    print("-" * 100)
    for o in rows:
        s = o.get("score", {})
        detail = f"p{s.get('proximity')}/a{s.get('amount')}/au{s.get('autonomy')}/z{s.get('zero_cost')}"
        print(
            f"{o['_total']:>5}  {o['_verdict']:<6}  {o.get('prize','?'):>10}  "
            f"{o.get('deadline','?'):<12}  {o.get('name','?')}  [{detail}]"
        )
        if o.get("next_action"):
            print(f"{'':>5}  -> next: {o['next_action']}")
        if o.get("blocker"):
            print(f"{'':>5}  !! blocker: {o['blocker']}")
    print(f"\n{len(rows)} opportunities ranked, {sum(1 for o in rows if o['_verdict']=='GO')} GO.")
    return rows


def render_html(opps, out_path):
    """Zero-dependency static dashboard generated from the same JSON."""
    rows = rank(opps)
    esc = html.escape
    parts = [
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"> ",
        "<title>Bounty Radar</title>",
        "<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:2em auto;"
        "padding:0 1em;color:#111}table{border-collapse:collapse;width:100%}"
        "th,td{border:1px solid #ccc;padding:.4em .6em;text-align:left;vertical-align:top}"
        "th{background:#eee}.blocked{background:#fde8e8}.closed{background:#eee;color:#666}"
        ".go{background:#e6f4ea}.note{color:#555;font-size:.9em}</style></head><body>",
        "<h1>Bounty Radar</h1>",
        "<p class=\"note\">Counting rule: only verified received money counts toward the "
        "$10,000,000 goal. Pipeline amounts below are not earnings.</p>",
        "<table><tr><th>Score</th><th>Verdict</th><th>Prize</th><th>Deadline</th>"
        "<th>Opportunity</th><th>Blocker / next action</th></tr>",
    ]
    for o in rows:
        cls = o["_verdict"].lower()
        nxt = esc(o.get("next_action", ""))
        blk = esc(o.get("blocker", ""))
        url = esc(o.get("url", ""))
        name = esc(o.get("name", "?"))
        if url:
            name = f"<a href=\"{url}\">{name}</a>"
        parts.append(
            f"<tr class=\"{cls}\"><td>{o['_total']}</td><td>{o['_verdict']}</td>"
            f"<td>{esc(str(o.get('prize', '?')))}</td>"
            f"<td>{esc(str(o.get('deadline', '?')))}</td>"
            f"<td>{name}</td><td>{blk}<br>{nxt}</td></tr>"
        )
    parts.append("</table>")
    parts.append(
        f"<p class=\"note\">{len(rows)} opportunities ranked, "
        f"{sum(1 for o in rows if o['_verdict'] == 'GO')} GO. "
        "Data: data/opportunities.json (hand-audited).</p></body></html>"
    )
    out_path.write_text("\n".join(parts), encoding="utf-8")
    print(f"Wrote {out_path} ({len(rows)} rows).")


def render_app(opps, out_path):
    """Interactive single-file web app: same JSON, filterable cards, no deps."""
    rows = rank(opps)
    data = json.dumps(rows, ensure_ascii=False)
    page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bounty Radar — find the money first</title>
<style>
body{font-family:system-ui,sans-serif;max-width:960px;margin:0 auto;padding:1.5em 1em;color:#111;background:#fafafa}
h1{margin:.2em 0}.sub{color:#555;margin:.2em 0 1em}
.bar{display:flex;gap:.5em;flex-wrap:wrap;margin:1em 0}
.bar button{padding:.5em 1em;border:1px solid #999;background:#fff;border-radius:999px;cursor:pointer;font-size:.95em}
.bar button.on{background:#111;color:#fff;border-color:#111}
.bar input{padding:.5em 1em;border:1px solid #999;border-radius:999px;font-size:.95em;min-width:220px}
#cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1em}
.card{background:#fff;border:1px solid #ddd;border-radius:12px;padding:1em}
.card h3{margin:.1em 0 .3em;font-size:1.05em}
.card h3 a{color:#111}
.meta{font-size:.9em;color:#555}
.score{font-size:1.6em;font-weight:700}
.pill{display:inline-block;padding:.1em .6em;border-radius:999px;font-size:.8em;font-weight:700}
.go{background:#e6f4ea}.maybe{background:#fef7e0}.skip{background:#eee}
.blocked{background:#fde8e8}.closed{background:#eee;color:#666}
.meter{height:8px;background:#eee;border-radius:4px;overflow:hidden;margin:.4em 0}
.meter i{display:block;height:100%;background:#111}
.axes{font-size:.85em;color:#555}
.next{font-size:.9em;margin-top:.5em}
.note{color:#555;font-size:.9em;margin-top:1.5em}
</style></head><body>
<h1>Bounty Radar</h1>
<p class="sub">Rank public bounties, hackathons and gigs by how close they are to real, verifiable cash. Scoring: proximity &times; amount &times; autonomy &times; zero upfront cost (each 0&ndash;5, total /20). Only money actually received counts as earned.</p>
<div class="bar" id="filters">
<button data-f="all" class="on">All</button>
<button data-f="GO">GO</button>
<button data-f="MAYBE">MAYBE</button>
<button data-f="in_flight">In flight</button>
<button data-f="blocked">Blocked</button>
<button data-f="closed">Closed</button>
<input id="q" type="search" placeholder="Search name, source, prize&hellip;">
</div>
<div id="cards"></div>
<p class="note" id="count"></p>
<p class="note">Data is hand-audited and stored in <code>data/opportunities.json</code>; regenerate with <code>python3 src/radar.py --html --app</code>.</p>
<script>
const DATA = __DATA__;
let filter = "all";
function pill(v){const c=v.toLowerCase();return `<span class="pill ${c}">${v}</span>`;}
function render(){
  const q = document.getElementById("q").value.toLowerCase();
  const list = DATA.filter(o=>{
    if(filter!=="all"){
      if(filter==="GO"||filter==="MAYBE"){ if(o._verdict!==filter) return false; }
      else if((o.status||"")!==filter) return false;
    }
    if(q && !(o.name+" "+(o.source||"")+" "+(o.prize||"")).toLowerCase().includes(q)) return false;
    return true;
  });
  document.getElementById("cards").innerHTML = list.map(o=>{
    const s=o.score||{}; const pct=Math.round(o._total/20*100);
    const name=o.url?`<a href="${o.url}" target="_blank" rel="noopener">${o.name}</a>`:o.name;
    return `<div class="card"><div style="display:flex;justify-content:space-between;align-items:baseline">
      <span class="score">${o._total}<span style="font-size:.55em;color:#555">/20</span></span>${pill(o._verdict)}</div>
      <div class="meter"><i style="width:${pct}%"></i></div>
      <h3>${name}</h3>
      <div class="meta">${o.prize||"?"} &middot; deadline ${o.deadline||"?"} &middot; verdict ${o.verdict_date||"?"}</div>
      <div class="axes">proximity ${s.proximity??"-"} &middot; amount ${s.amount??"-"} &middot; autonomy ${s.autonomy??"-"} &middot; zero-cost ${s.zero_cost??"-"}</div>
      ${o.blocker?`<div class="next"><b>Blocker:</b> ${o.blocker}</div>`:""}
      ${o.next_action?`<div class="next"><b>Next:</b> ${o.next_action}</div>`:""}
    </div>`;
  }).join("") || "<p>No matches.</p>";
  document.getElementById("count").textContent = list.length + " shown, " + DATA.filter(o=>o._verdict==="GO").length + " GO.";
}
document.getElementById("filters").addEventListener("click",e=>{
  if(e.target.tagName!=="BUTTON")return;
  filter=e.target.dataset.f;
  document.querySelectorAll("#filters button").forEach(b=>b.classList.toggle("on",b===e.target));
  render();
});
document.getElementById("q").addEventListener("input",render);
render();
</script></body></html>"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page.replace("__DATA__", data), encoding="utf-8")
    print(f"Wrote {out_path} ({len(rows)} rows).")


def main():
    ap = argparse.ArgumentParser(description="Bounty Radar")
    ap.add_argument("--min", type=float, default=0, help="minimum score to show")
    ap.add_argument("--json", action="store_true", help="JSON output")
    ap.add_argument("--html", action="store_true", help="write dashboard.html")
    ap.add_argument("--app", action="store_true", help="write app/index.html")
    args = ap.parse_args()
    opps = load()
    if args.html:
        render_html(opps, HERE / "dashboard.html")
    if args.app:
        render_app(opps, HERE / "app" / "index.html")
    if args.html or args.app:
        return 0
    if args.json:
        print(json.dumps(rank(opps), indent=2, ensure_ascii=False))
        return 0
    render(opps, args.min)
    return 0


if __name__ == "__main__":
    sys.exit(main())
