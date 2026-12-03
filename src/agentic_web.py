#!/usr/bin/env python3
"""Generate the Open Agentic Web Challenge adaptation of Bounty Radar.

Reads data/opportunities.json and emits a self-contained static site in
agentic-web/ that satisfies the challenge's minimum profile:

  - network.json : publicly accessible conforming network definition
                   (agents, capabilities with JSON Schema, endpoints)
  - runtime.js   : browser runtime that loads network.json, instantiates
                   the agents and runs the whole pipeline in the browser
                   (no server, no API keys, no paid model)
  - index.html   : interface for users (and other agents) to interact
                   with the network

Usage: python3 src/agentic_web.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DATA = HERE / "data" / "opportunities.json"
OUT = HERE / "agentic-web"
OUT.mkdir(exist_ok=True)

opps = json.loads(DATA.read_text(encoding="utf-8"))
if isinstance(opps, dict):
    opps = opps.get("opportunities", [])

# Compact the records for the browser (keep only display fields).
def compact(o):
    s = o.get("score", {}) or {}
    total = sum(s.get(k, 0) for k in ("proximity", "amount", "autonomy", "zero_cost"))
    return {
        "name": o.get("name", "?"),
        "prize": o.get("prize", "?"),
        "deadline": o.get("deadline", "?"),
        "status": o.get("status", "?"),
        "url": o.get("url", ""),
        "score": total,
        "axes": s,
        "next_action": o.get("next_action", ""),
    }

rows = [compact(o) for o in opps]
rows.sort(key=lambda r: (-r["score"], r["name"]))
# Only ship active/GO-relevant rows to keep the file small; keep all GO + top 40.
go = [r for r in rows if r["status"] in ("active", "GO")]
rest = [r for r in rows if r["status"] not in ("active", "GO")]
shipped = (go + rest)[:60]

NETWORK = {
    "$schema": "https://bounty-radar.example/schema/network-v1.json",
    "network": "bounty-radar",
    "version": "1.0.0",
    "description": (
        "Bounty Radar is an open agentic website: a small network of browser "
        "agents that ranks public bounties, hackathons and film contests by "
        "distance-to-money x prize size x autonomy x zero-upfront-cost, so a "
        "solo builder can see what to do next without paying anything."
    ),
    "entrypoint": "./index.html",
    "runtime": "./runtime.js",
    "agents": [
        {
            "id": "scout",
            "role": "Collects and normalises public opportunity records",
            "capabilities": [
                {
                    "name": "list_opportunities",
                    "description": "Return all shipped opportunity records, optionally filtered by status.",
                    "input": {
                        "type": "object",
                        "properties": {
                            "status": {"type": "string", "description": "active, blocked, closed, GO, candidate"}
                        },
                    },
                    "output": {"type": "array", "items": {"type": "object"}},
                    "endpoint": "./data.json",
                }
            ],
        },
        {
            "id": "scorer",
            "role": "Scores each opportunity on four axes and ranks them",
            "capabilities": [
                {
                    "name": "score",
                    "description": "Score one opportunity: proximity(0-5) x amount(0-5) x autonomy(0-5) x zero_cost(0-5), total out of 20.",
                    "input": {
                        "type": "object",
                        "properties": {
                            "opportunity": {"type": "object"},
                            "axes": {
                                "type": "object",
                                "properties": {
                                    "proximity": {"type": "integer", "minimum": 0, "maximum": 5},
                                    "amount": {"type": "integer", "minimum": 0, "maximum": 5},
                                    "autonomy": {"type": "integer", "minimum": 0, "maximum": 5},
                                    "zero_cost": {"type": "integer", "minimum": 0, "maximum": 5},
                                },
                                "required": ["proximity", "amount", "autonomy", "zero_cost"],
                            },
                        },
                        "required": ["opportunity", "axes"],
                    },
                    "output": {
                        "type": "object",
                        "properties": {
                            "total": {"type": "integer", "minimum": 0, "maximum": 20},
                            "verdict": {"type": "string", "enum": ["GO", "candidate", "skip", "blocked", "closed"]},
                        },
                    },
                    "endpoint": "runtime://scorer/score",
                },
                {
                    "name": "rank",
                    "description": "Rank all opportunities by total score, highest first.",
                    "input": {"type": "object", "properties": {}},
                    "output": {"type": "array", "items": {"type": "object"}},
                    "endpoint": "runtime://scorer/rank",
                },
            ],
        },
        {
            "id": "reporter",
            "role": "Turns the ranking into a plain-language next step",
            "capabilities": [
                {
                    "name": "next_step",
                    "description": "Return the single highest-ranked actionable opportunity and its next step.",
                    "input": {"type": "object", "properties": {}},
                    "output": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "score": {"type": "integer"},
                            "next_action": {"type": "string"},
                            "url": {"type": "string"},
                        },
                    },
                    "endpoint": "runtime://reporter/next_step",
                }
            ],
        },
    ],
    "discovery": {
        "how": "Fetch ./network.json from this site. Any agent can read the "
               "network definition, call scout.list_opportunities via ./data.json, "
               "and run scorer/reporter in the browser runtime (runtime.js).",
        "cors": "Same-origin static files; no credentials, no keys.",
    },
    "license": "MIT",
    "source": "https://github.com/hengliu63-stack/bounty-radar (pending public repo)",
}

(OUT / "network.json").write_text(json.dumps(NETWORK, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "data.json").write_text(json.dumps(shipped, ensure_ascii=False, indent=1), encoding="utf-8")

RUNTIME = r"""/* Bounty Radar browser runtime (Open Agentic Web Challenge).
 * Loads ./network.json, runs the scout/scorer/reporter agents entirely in
 * the browser: no server, no API key, no paid model. Exposes the network on
 * window.AgenticRadar so other agents can call it too. */
(function () {
  'use strict';
  var logEl = null;
  function log(msg) {
    var line = new Date().toISOString().slice(11, 19) + ' ' + msg;
    if (logEl) { var d = document.createElement('div'); d.textContent = line; logEl.appendChild(d); }
    if (window.console) console.log('[radar]', msg);
  }
  function scoreOf(axes) {
    return (axes.proximity || 0) + (axes.amount || 0) + (axes.autonomy || 0) + (axes.zero_cost || 0);
  }
  function verdictOf(total, status) {
    if (status === 'blocked') return 'blocked';
    if (status === 'closed') return 'closed';
    if (total >= 15) return 'GO';
    if (total >= 12) return 'candidate';
    return 'skip';
  }
  var agents = {
    scout: {
      list_opportunities: function (args) {
        return fetch('./data.json').then(function (r) { return r.json(); })
          .then(function (rows) {
            if (args && args.status) rows = rows.filter(function (o) { return o.status === args.status; });
            log('scout: listed ' + rows.length + ' opportunities');
            return rows;
          });
      }
    },
    scorer: {
      score: function (args) {
        var total = scoreOf(args.axes || {});
        var v = verdictOf(total, (args.opportunity || {}).status);
        log('scorer: "' + (args.opportunity || {}).name + '" -> ' + total + '/20 (' + v + ')');
        return Promise.resolve({ total: total, verdict: v });
      },
      rank: function () {
        return agents.scout.list_opportunities({}).then(function (rows) {
          rows.forEach(function (o) { o.score = scoreOf(o.axes || {}); o.verdict = verdictOf(o.score, o.status); });
          rows.sort(function (a, b) { return b.score - a.score || (a.name < b.name ? -1 : 1); });
          log('scorer: ranked ' + rows.length + ' opportunities');
          return rows;
        });
      }
    },
    reporter: {
      next_step: function () {
        return agents.scorer.rank().then(function (rows) {
          var top = rows.filter(function (o) { return o.status === 'active' && o.verdict === 'GO'; })[0] || rows[0];
          var out = { name: top.name, score: top.score, next_action: top.next_action, url: top.url };
          log('reporter: next step -> ' + out.name + ' (' + out.score + '/20)');
          return out;
        });
      }
    }
  };
  function call(agentId, capability, args) {
    var agent = agents[agentId];
    if (!agent || !agent[capability]) return Promise.reject(new Error('unknown capability ' + agentId + '.' + capability));
    return Promise.resolve(agent[capability](args || {}));
  }
  window.AgenticRadar = {
    call: call,
    loadNetwork: function () { return fetch('./network.json').then(function (r) { return r.json(); }); },
    version: '1.0.0'
  };
  document.addEventListener('DOMContentLoaded', function () {
    logEl = document.getElementById('agent-log');
    window.AgenticRadar.loadNetwork().then(function (net) {
      log('runtime: network "' + net.network + '" v' + net.version + ' loaded, ' + net.agents.length + ' agents');
      return agents.scorer.rank();
    }).then(function (rows) {
      if (window.renderRanking) window.renderRanking(rows);
      return agents.reporter.next_step();
    }).then(function (next) {
      if (window.renderNextStep) window.renderNextStep(next);
    }).catch(function (e) { log('runtime error: ' + e.message); });
  });
  // Other agents can also drive this network with postMessage:
  // {type:'agentic-radar-call', agent:'scorer', capability:'rank', args:{}, id:123}
  window.addEventListener('message', function (ev) {
    var m = ev.data || {};
    if (m.type !== 'agentic-radar-call') return;
    call(m.agent, m.capability, m.args).then(function (result) {
      ev.source.postMessage({ type: 'agentic-radar-result', id: m.id, result: result }, '*');
    }).catch(function (e) {
      ev.source.postMessage({ type: 'agentic-radar-result', id: m.id, error: e.message }, '*');
    });
  });
})();
"""

(OUT / "runtime.js").write_text(RUNTIME, encoding="utf-8")

HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bounty Radar — an open agentic website</title>
<style>
body{font-family:system-ui,sans-serif;max-width:960px;margin:0 auto;padding:1.5em 1em;color:#111;background:#fafafa}
h1{margin:.2em 0}.sub{color:#555;margin:.2em 0 1em}
#next{border:2px solid #111;border-radius:12px;padding:1em;background:#fff;margin:1em 0}
#next b{font-size:1.1em}
#cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1em}
.card{background:#fff;border:1px solid #ddd;border-radius:12px;padding:1em}
.card h3{margin:.1em 0 .3em;font-size:1.05em}.card h3 a{color:#111}
.meta{font-size:.9em;color:#555}.score{font-size:1.6em;font-weight:700}
.pill{display:inline-block;padding:.1em .6em;border-radius:999px;font-size:.8em;font-weight:700}
.go{background:#e6f4ea}.candidate{background:#fef7e0}.skip{background:#eee}.blocked{background:#fde8e8}.closed{background:#eee;color:#666}
.meter{height:8px;background:#eee;border-radius:4px;overflow:hidden;margin:.4em 0}.meter i{display:block;height:100%;background:#111}
#agent-log{background:#111;color:#0f0;font-family:monospace;font-size:.85em;padding:1em;border-radius:12px;max-height:220px;overflow:auto;white-space:pre-wrap}
.note{color:#555;font-size:.9em;margin-top:1.5em}
.bar{display:flex;gap:.5em;flex-wrap:wrap;margin:1em 0}
.bar button{padding:.5em 1em;border:1px solid #999;background:#fff;border-radius:999px;cursor:pointer}
.bar button.on{background:#111;color:#fff;border-color:#111}
.bar input{padding:.5em 1em;border:1px solid #999;border-radius:999px;min-width:220px}
</style></head><body>
<h1>Bounty Radar</h1>
<p class="sub">An open agentic website: three browser agents (scout, scorer, reporter) rank public bounties, hackathons and film contests by distance-to-money &times; prize &times; autonomy &times; zero upfront cost. No server, no API key, no paid model. Network definition: <a href="./network.json">network.json</a> &middot; Runtime: <a href="./runtime.js">runtime.js</a></p>
<div id="next"><b>Next step:</b> <span id="next-text">agents are running&hellip;</span></div>
<div class="bar" id="filters">
<button data-f="all" class="on">All</button>
<button data-f="GO">GO</button>
<button data-f="candidate">Candidate</button>
<button data-f="blocked">Blocked</button>
<button data-f="closed">Closed</button>
<input id="q" type="search" placeholder="Search name or prize&hellip;">
</div>
<div id="cards"></div>
<h2>Agent log</h2>
<div id="agent-log"></div>
<p class="note">Data is hand-audited. Other agents can call this network in the browser via <code>window.AgenticRadar.call(agent, capability, args)</code> or <code>postMessage({type:'agentic-radar-call', ...})</code>. Built for the Open Agentic Web Challenge (Cognizant, deadline 2027-01-11).</p>
<script src="./runtime.js"></script>
<script>
var rows = [];
function pill(v){ return '<span class="pill ' + v + '">' + v.toUpperCase() + '</span>'; }
function card(o){
  return '<div class="card"><div class="score">' + o.score + '<span style="font-size:.6em;color:#555">/20</span></div>'
    + '<h3><a href="' + o.url + '" target="_blank" rel="noopener">' + esc(o.name) + '</a></h3>'
    + '<div class="meta">' + esc(o.prize) + ' &middot; deadline ' + esc(o.deadline) + ' &middot; ' + esc(o.status) + '</div>'
    + '<div class="meter"><i style="width:' + (o.score * 5) + '%"></i></div>'
    + '<div class="meta">proximity ' + (o.axes.proximity||0) + ' &middot; amount ' + (o.axes.amount||0) + ' &middot; autonomy ' + (o.axes.autonomy||0) + ' &middot; zero-cost ' + (o.axes.zero_cost||0) + '</div>'
    + '<div style="margin-top:.4em">' + pill(o.verdict) + '</div>'
    + (o.next_action ? '<div class="meta" style="margin-top:.4em">' + esc(o.next_action) + '</div>' : '')
    + '</div>';
}
function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
var curFilter = 'all';
function render(){
  var q = (document.getElementById('q').value || '').toLowerCase();
  var list = rows.filter(function(o){
    if (curFilter !== 'all' && o.verdict !== curFilter) return false;
    if (q && (o.name + ' ' + o.prize).toLowerCase().indexOf(q) < 0) return false;
    return true;
  });
  document.getElementById('cards').innerHTML = list.map(card).join('') || '<p>No matches.</p>';
}
window.renderRanking = function (r) { rows = r; render(); };
window.renderNextStep = function (n) {
  document.getElementById('next-text').innerHTML =
    '<b>' + esc(n.name) + '</b> (' + n.score + '/20) — ' + esc(n.next_action) + ' <a href="' + n.url + '" target="_blank" rel="noopener">open &rarr;</a>';
};
document.getElementById('filters').addEventListener('click', function (e) {
  var b = e.target.closest('button'); if (!b) return;
  curFilter = b.dataset.f;
  document.querySelectorAll('#filters button').forEach(function (x) { x.classList.toggle('on', x === b); });
  render();
});
document.getElementById('q').addEventListener('input', render);
</script>
</body></html>
"""
(OUT / "index.html").write_text(HTML, encoding="utf-8")
print(f"agentic-web/ generated: network.json, data.json ({len(shipped)} rows), runtime.js, index.html")
