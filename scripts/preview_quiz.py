#!/usr/bin/env python3
"""preview_quiz.py — render a standalone HTML preview of quiz-results.json.

Uses render.py helpers for visual consistency with the full profile. Shows
only the quiz-computed parts (threads grid, PSS, ERI, MBTI, attachment,
foundation). Agent-written prose is absent because the subagent hasn't run
yet — this is a data-only preview before the full pipeline fires.

Usage:
    python preview_quiz.py [quiz-results.json] [output.html]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from render import (
    esc, threads_html, pss_section_html, eri_section_html,
    attachment_quadrant_svg,
)


_FOUNDATION_LABELS = {
    "age_band":            {"18-24":"18-24", "25-34":"25-34", "35-44":"35-44", "45-54":"45-54", "55-64":"55-64", "65+":"65+", "prefer_not_to_say":"—"},
    "relationship_status": {"single":"single","dating":"dating","committed_partnership":"committed partnership","married":"married","separated":"separated","divorced":"divorced","widowed":"widowed","complicated":"complicated","prefer_not_to_say":"—"},
    "relationship_history":{"none":"none","short_casual":"short casual","long_casual":"long casual","one_long_bond":"one long bond","multiple_long_bonds":"multiple long bonds","prefer_not_to_say":"—"},
    "primary_domain":      {"technical_creative":"technical-creative","creative_arts":"creative-arts","analytic":"analytic","interpersonal_service":"interpersonal service","manual_trade":"manual trade","mixed":"mixed","other":"other","prefer_not_to_say":"—"},
    "close_friend_count":  {"0":"0","1-2":"1-2","3-5":"3-5","6-10":"6-10","10+":"10+","prefer_not_to_say":"—"},
}


def _foundation_table(f: dict) -> str:
    intro = f.get("introversion_self_estimate") or {}
    phil  = f.get("philosophical_orientation") or {}
    rows = [
        ("Age",                   _FOUNDATION_LABELS["age_band"].get(f.get("age_band"), f.get("age_band") or "—")),
        ("Relationship",          _FOUNDATION_LABELS["relationship_status"].get(f.get("relationship_status"), f.get("relationship_status") or "—")),
        ("History",               _FOUNDATION_LABELS["relationship_history"].get(f.get("relationship_history"), f.get("relationship_history") or "—")),
        ("Primary domain",        _FOUNDATION_LABELS["primary_domain"].get(f.get("primary_domain"), f.get("primary_domain") or "—")),
        ("Close friends",         _FOUNDATION_LABELS["close_friend_count"].get(f.get("close_friend_count"), f.get("close_friend_count") or "—")),
        ("Introversion w/ strangers", f"{intro.get('with_strangers','—')}/100"),
        ("Introversion w/ close",     f"{intro.get('with_close','—')}/100"),
        ("Religious / spiritual",     f"{phil.get('religious_spiritual','—')}/100"),
        ("Purpose-driven",            f"{phil.get('purpose_driven','—')}/100"),
        ("Life satisfaction",         f"{f.get('life_satisfaction','—')}/100"),
    ]
    cells = "".join(
        f'<dl class="fcell"><dt>{esc(k)}</dt><dd>{esc(str(v))}</dd></dl>'
        for k, v in rows
    )
    return f'<div class="foundation-grid">{cells}</div>'


def _attachment_card(att: dict) -> str:
    style = att.get("style", "—")
    label = {"secure":"Secure","preoccupied-anxious":"Preoccupied-Anxious","dismissive-avoidant":"Dismissive-Avoidant","fearful":"Fearful-Avoidant"}.get(style, style)
    quadrant = attachment_quadrant_svg(att.get("anxiety", 50), att.get("avoidance", 50), style)
    framing = att.get("framing", "")
    framing_copy = {
        "current_partner":"Answered with current partner in mind",
        "past_partners":  "Answered reflecting on past long-term bonds",
        "imagined":       "Answered about an imagined close-other / closest friend",
        "careful":        "Answered about past close relationships",
    }.get(framing, "")
    return f'''
<div class="att-wrap">
  <div>{quadrant}</div>
  <div class="att-side">
    <div class="att-style">{esc(label)}</div>
    <div class="att-scores">
      <div><span>Anxiety</span><strong>{att.get("anxiety","—")}</strong>/100</div>
      <div><span>Avoidance</span><strong>{att.get("avoidance","—")}</strong>/100</div>
      <div><span>Style confidence</span><strong>{att.get("style_confidence","—")}</strong></div>
    </div>
    <div class="att-framing">{esc(framing_copy)}</div>
  </div>
</div>'''


def _mbti_card(mt: dict) -> str:
    if not mt: return ""
    ctx = mt.get("contexts") or None
    ctx_html = ""
    if ctx:
        i = ctx.get("inner") or {}
        o = ctx.get("outer") or {}
        ctx_html = f'''
<div class="mbti-contexts">
  <div class="mbti-ctx"><div class="mbti-ctx-label">Inner · close circle</div>
    <div class="mbti-ctx-code"><strong>{esc(i.get("code","—"))}</strong> <span>{esc(i.get("name",""))}</span></div>
    <div class="mbti-ctx-conf">confidence: {esc(i.get("confidence","—"))} · {i.get("confidence_pct","—")}/100</div></div>
  <div class="mbti-ctx"><div class="mbti-ctx-label">Outer · strangers</div>
    <div class="mbti-ctx-code"><strong>{esc(o.get("code","—"))}</strong> <span>{esc(o.get("name",""))}</span></div>
    <div class="mbti-ctx-conf">confidence: {esc(o.get("confidence","—"))} · {o.get("confidence_pct","—")}/100</div></div>
</div>'''
    deriv = mt.get("derivation") or {}
    deriv_html = "".join(
        f'<div class="d-row"><dt>{esc(axis)}</dt><dd>{esc(deriv.get(axis,""))}</dd></div>'
        for axis in ("E/I", "S/N", "T/F", "J/P")
    )
    caveats = mt.get("caveats", "")
    return f'''
<div class="mbti-card">
  <div class="mbti-head">
    <div class="mbti-main">
      <div class="mbti-code"><strong>{esc(mt.get("code","—"))}</strong> <span class="mbti-name">{esc(mt.get("name",""))}</span></div>
      <div class="mbti-conf">confidence: {esc(mt.get("confidence","—"))} · {mt.get("confidence_pct","—")}/100</div>
    </div>
  </div>
  {ctx_html}
  <div class="mbti-deriv"><dl>{deriv_html}</dl></div>
  <p class="mbti-caveats"><strong>Caveats:</strong> {esc(caveats)}</p>
</div>'''


CSS = """
* { box-sizing: border-box; }
:root {
  --paper: #0d0d12; --paper-2: #15151c; --ink: #e6e6eb; --ink-soft: #9095a3; --ink-faint: #5a5f6e;
  --border: #26262e; --border-soft: #1c1c22; --rule-faint: rgba(255,255,255,0.05); --accent: #8b9cff; --accent-soft: rgba(139,156,255,0.12); --accent-soft2: rgba(139,156,255,0.04); --radius: 8px;
}
body { font-family: 'Plus Jakarta Sans', -apple-system, sans-serif; background: var(--paper); color: var(--ink); margin:0; padding:32px 24px 64px; max-width: 1000px; margin-left:auto; margin-right:auto; line-height:1.5; }
h1 { font-family:'Newsreader', Georgia, serif; font-weight:400; font-size: 34px; margin:0 0 8px; }
.subtitle { color: var(--ink-faint); font-size: 13.5px; margin: 0 0 40px; }
.section { margin: 44px 0; }
.section-cap { font-family:'JetBrains Mono',monospace; font-size: 10.5px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 10px; }
h2 { font-family:'Newsreader', Georgia, serif; font-weight:400; font-size: 22px; margin: 0 0 20px; }
.foundation-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; }
.fcell { padding: 12px 14px; border: 1px solid var(--border-soft); border-radius: var(--radius); background: var(--paper-2); margin:0; }
.fcell dt { font-family:'JetBrains Mono',monospace; font-size: 9.5px; letter-spacing: 0.14em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 4px; }
.fcell dd { margin:0; font-size: 14px; color: var(--ink); }
.att-wrap { display: grid; grid-template-columns: auto 1fr; gap: 32px; align-items: start; }
.att-side { padding-top: 10px; }
.att-style { font-size: 24px; font-family:'Newsreader', Georgia, serif; margin-bottom: 14px; }
.att-scores { display: grid; gap: 10px; margin-bottom: 16px; }
.att-scores div { display: flex; justify-content: space-between; padding: 8px 12px; background: var(--paper-2); border: 1px solid var(--border-soft); border-radius: var(--radius); }
.att-scores span { color: var(--ink-faint); font-size: 12px; }
.att-scores strong { font-family:'JetBrains Mono',monospace; font-size: 14px; }
.att-framing { font-size: 12px; color: var(--ink-faint); font-style: italic; }
.mbti-card { padding: 20px 24px; border: 1px solid var(--border-soft); border-radius: var(--radius); background: var(--paper-2); }
.mbti-main { display: flex; justify-content: space-between; align-items: baseline; }
.mbti-code { font-family:'Newsreader', Georgia, serif; font-size: 28px; }
.mbti-code strong { color: var(--accent); letter-spacing: 0.04em; margin-right: 10px; }
.mbti-name { color: var(--ink-soft); font-size: 18px; font-style: italic; }
.mbti-conf { font-family:'JetBrains Mono',monospace; font-size: 10.5px; color: var(--ink-faint); }
.mbti-contexts { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 20px 0; }
.mbti-ctx { padding: 14px; border: 1px solid var(--rule-faint); border-radius: 6px; background: rgba(255,255,255,0.02); }
.mbti-ctx-label { font-family:'JetBrains Mono',monospace; font-size: 9.5px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 8px; }
.mbti-ctx-code { font-family:'Newsreader', Georgia, serif; font-size: 22px; margin-bottom: 4px; }
.mbti-ctx-code strong { color: var(--accent); margin-right: 8px; }
.mbti-ctx-code span { color: var(--ink-soft); font-size: 14px; font-style: italic; }
.mbti-ctx-conf { font-family:'JetBrains Mono',monospace; font-size: 10px; color: var(--ink-faint); }
.mbti-deriv dl { margin: 0; border-top: 1px solid var(--rule-faint); padding-top: 14px; }
.mbti-deriv .d-row { display: grid; grid-template-columns: 50px 1fr; gap: 12px; padding: 6px 0; font-size: 12.5px; border-bottom: 1px solid var(--rule-faint); }
.mbti-deriv .d-row:last-child { border-bottom: none; }
.mbti-deriv dt { font-family:'JetBrains Mono',monospace; color: var(--accent); font-size: 11.5px; letter-spacing: 0.1em; }
.mbti-deriv dd { margin: 0; color: var(--ink-soft); }
.mbti-caveats { margin-top: 16px; padding: 12px 14px; border-left: 2px solid var(--accent); background: var(--accent-soft); border-radius: 0 4px 4px 0; font-size: 13px; color: var(--ink-soft); }
.mbti-caveats strong { color: var(--accent); }

/* Threads grid (reuse render.py CSS) */
.threads-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.thread-card { padding: 14px 16px; border: 1px solid var(--border-soft); border-radius: var(--radius); background: var(--paper-2); }
.thread-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 10px; }
.thread-name { font-family:'JetBrains Mono',monospace; font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-soft); }
.thread-score-wrap { display: flex; gap: 8px; align-items: baseline; }
.thread-score-label { font-family:'JetBrains Mono',monospace; font-size: 18px; font-weight: 600; color: var(--accent); }
.thread-score-bar { height: 6px; background: var(--rule-faint); border-radius: 3px; overflow: hidden; margin-bottom: 10px; }
.thread-score-fill { display:block; height:100%; background: var(--accent); opacity: 0.82; border-radius: 3px; }
.thread-confidence, .origin-conf { display:inline-flex; font-family:'JetBrains Mono',monospace; font-size: 9.5px; letter-spacing: 0.16em; text-transform: uppercase; padding: 3px 8px; border-radius: 10px; white-space: nowrap; }
.origin-conf-high { background: var(--accent-soft); color: var(--accent); border:1px solid var(--accent); }
.origin-conf-moderate { background: rgba(255,255,255,0.04); color: var(--ink-soft); border:1px solid var(--rule-faint); }
.origin-conf-low { background: transparent; color: var(--ink-faint); border:1px dashed var(--rule-faint); }
.origin-conf-pct { font-family:'JetBrains Mono',monospace; font-weight:500; opacity:0.8; margin-left:1px; }
.thread-situational { margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--rule-faint); font-size: 11.5px; }
.thread-ctx-row { display: grid; grid-template-columns: 56px 1fr 80px; gap: 8px; align-items: center; padding: 3px 0; }
.thread-ctx-tag { font-family:'JetBrains Mono',monospace; font-size: 10px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-faint); }
.thread-spread-tag { margin-top: 6px; display: inline-block; padding: 2px 6px; background: var(--accent-soft); color: var(--accent); font-family:'JetBrains Mono',monospace; font-size: 9.5px; letter-spacing: 0.12em; border-radius: 2px; }
.thread-details summary { font-family:'JetBrains Mono',monospace; font-size: 9.5px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-faint); cursor: pointer; margin-top: 8px; }
.thread-body { margin-top: 8px; font-size: 13px; color: var(--ink-soft); font-style: italic; }

/* AIQ-style wrap for PSS + ERI */
.aiq-wrap { padding: 24px 28px; border: 1px solid var(--border-soft); border-radius: var(--radius); background: var(--paper-2); }
.aiq-head { display: grid; grid-template-columns: auto 1fr; gap: 40px; align-items: end; padding: 16px 0 12px; border-top: 1px solid var(--ink); border-bottom: 1px solid var(--rule-faint); margin-bottom: 20px; }
.aiq-head-score { }
.aiq-score-num { font-size: 84px; line-height: 1; font-family:'Newsreader',serif; color: var(--accent); }
.aiq-score-label { font-family:'JetBrains Mono',monospace; font-size: 10.5px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); margin-top: 8px; }
.aiq-head-pct { text-align: right; align-self: end; }
.aiq-pct-num { font-size: 42px; font-family:'Newsreader',serif; line-height:1; }
.aiq-pct-suffix { font-size: 18px; color: var(--ink-faint); margin-left: 2px; }
.aiq-pct-label { font-family:'JetBrains Mono',monospace; font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase; color: var(--ink-faint); margin-top: 4px; }
.aiq-bell svg { max-width: 100%; height: auto; display: block; margin: 0 auto 20px; }
.aiq-narrative { font-family:'Newsreader',serif; font-size: 16px; line-height: 1.6; color: var(--ink); max-width: 64ch; margin: 20px 0 8px; }
.aiq-baseline { font-family:'JetBrains Mono',monospace; font-size: 11px; color: var(--ink-faint); padding: 10px 14px; background: rgba(0,0,0,0.2); border-left: 2px solid var(--border); border-radius: 0 4px 4px 0; margin: 12px 0; line-height: 1.55; }
.aiq-baseline-tag { color: var(--accent); font-weight: 600; margin-right: 6px; letter-spacing: 0.08em; text-transform: uppercase; }

.pss-dev-caption { font-family:'JetBrains Mono',monospace; font-size: 10.5px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-faint); margin: 24px 0 10px; }
.pss-dev-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 32px; padding-top: 6px; }
.pss-row { display: grid; grid-template-columns: 160px 1fr 30px; align-items: center; gap: 12px; padding: 6px 0; }
.pss-row-name { font-family:'JetBrains Mono',monospace; font-size: 11px; color: var(--ink-soft); }
.pss-row-bar { height: 5px; background: var(--rule-faint); border-radius: 3px; overflow: hidden; }
.pss-row-fill { display: block; height: 100%; background: var(--accent); opacity: 0.72; border-radius: 3px; }
.pss-row-dev { font-family:'JetBrains Mono',monospace; font-size: 11px; font-weight: 600; text-align: right; }

.eri-self-tag { display: inline-block; margin-left: 10px; padding: 2px 7px; background: var(--rule-faint); color: var(--ink-faint); font-family:'JetBrains Mono',monospace; font-size: 9.5px; letter-spacing: 0.12em; text-transform: uppercase; border-radius: 2px; }
.eri-caveat { border-left-color: var(--accent) !important; }
.eri-sf-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 20px; padding-top: 20px; border-top: 1px solid var(--rule-faint); }
.eri-sf { padding: 14px 16px; border: 1px solid var(--rule-faint); border-radius: 6px; background: rgba(255,255,255,0.02); }
.eri-sf-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; }
.eri-sf-name { font-family:'Outfit','JetBrains Mono',sans-serif; font-size: 11px; letter-spacing: 0.15em; text-transform: uppercase; color: var(--ink-soft); }
.eri-sf-score { font-family:'JetBrains Mono',monospace; font-size: 18px; font-weight: 700; color: var(--accent); }
.eri-sf-bar { height: 6px; background: var(--rule-faint); border-radius: 3px; overflow: hidden; margin-bottom: 10px; }
.eri-sf-fill { display: block; height: 100%; background: var(--accent); opacity: 0.82; border-radius: 3px; }
.eri-sf-desc { font-size: 12.5px; line-height: 1.5; color: var(--ink-faint); margin: 0; font-family:'Newsreader',serif; font-style: italic; }

@media (max-width: 720px) {
  .att-wrap { grid-template-columns: 1fr; }
  .threads-grid, .pss-dev-grid, .eri-sf-grid, .mbti-contexts { grid-template-columns: 1fr; }
  .aiq-head { grid-template-columns: 1fr; gap: 16px; }
  .aiq-head-pct { text-align: left; }
}
"""


def main(argv: list[str]) -> int:
    src  = Path(argv[1]) if len(argv) > 1 else Path("quiz-results.json")
    dest = Path(argv[2]) if len(argv) > 2 else Path("quiz-preview.html")
    if not src.exists():
        print(f"preview_quiz: {src} not found", file=sys.stderr)
        return 2

    data = json.loads(src.read_text(encoding="utf-8"))
    f = data.get("foundation") or {}
    traits = data.get("traits") or {}
    att = data.get("attachment") or {}
    mt = data.get("mbti_translation") or {}
    pss = data.get("pss") or {}
    eri = data.get("eri") or {}

    threads_block = threads_html(traits)
    pss_block = pss_section_html(pss, traits.get("threads")) if pss else ""
    eri_block = eri_section_html(eri) if eri else ""
    att_block = _attachment_card(att)
    mbti_block = _mbti_card(mt)
    foundation_block = _foundation_table(f)

    html = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Quiz preview — pre-agent</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,wght@0,400;0,500;1,400&family=Plus+Jakarta+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600;700&family=Outfit:wght@500;600;700&display=swap">
<style>{CSS}</style></head>
<body>
<h1>Reflected-Self · quiz preview</h1>
<p class="subtitle">Data-only view of the quiz output before the subagent writes prose. Shows thread scores, attachment quadrant, MBTI translation (with inner/outer split if populated), PSS composite, ERI composite.</p>

<section class="section"><div class="section-cap">§1 · Foundation</div><h2>Context</h2>{foundation_block}</section>

<section class="section"><div class="section-cap">§2 · Profile Strength (PSS)</div><h2>How distinctive the signature is</h2>{pss_block}</section>

<section class="section"><div class="section-cap">§3 · 14 Threads</div><h2>Thread shape</h2>{threads_block}</section>

<section class="section"><div class="section-cap">§4 · Attachment (ECR-R-18)</div><h2>Attachment quadrant</h2>{att_block}</section>

<section class="section"><div class="section-cap">§5 · Emotional-Relational Index (ERI)</div><h2>Self-reported emotional-relational capacity</h2>{eri_block}</section>

<section class="section"><div class="section-cap">§6 · MBTI Translation</div><h2>Legibility caption — derived from threads</h2>{mbti_block}</section>

</body></html>'''
    dest.write_text(html, encoding="utf-8")
    print(f"wrote {dest} ({dest.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
