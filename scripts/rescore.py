#!/usr/bin/env python3
"""rescore.py — full re-scoring of quiz-results.json from its own raw_responses.

Unlike `recompute.py` which only re-derives MBTI/PSS/ERI from already-computed
thread scores, this recomputes threads + attachment themselves from raw_responses.
Use after manually patching a raw_response value (e.g., correcting an item answer).

Reads raw_responses' embedded `loads` (per-item thread+weight tuples), reverses
dir-coded values, computes weighted-mean raws per thread, converts via the same
normal-CDF (mean 3.0, SD 1.15) pseudo-percentile as the quiz, blends likert
percentiles with contrast-slider inner/outer means for situational threads,
recomputes situational contexts + spreads, computes per-thread confidence from
item-agreement SD, and then piggybacks on `recompute.recompute()` for
MBTI + PSS + ERI.

Usage:
    python rescore.py [path/to/quiz-results.json]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from collections import defaultdict

# Reuse the MBTI/PSS/ERI recompute logic
sys.path.insert(0, str(Path(__file__).parent))
import recompute as _recompute_module

# ── Constants (must match quiz.html) ──────────────────────

THREAD_KEYS = (
    "finishing_drive", "pattern_vision", "risk_stance",
    "emotional_steadiness", "emotional_reach", "self_treatment",
    "trust_gradient", "direct_speech", "fair_play", "patience",
    "forgiveness_depth", "social_presence",
    "vulnerability_visibility", "identity_coherence",
)
THREAD_SITUATIONAL = {
    "trust_gradient", "direct_speech", "fair_play", "patience",
    "forgiveness_depth", "social_presence",
    "vulnerability_visibility", "identity_coherence",
}
THREAD_NAMES = {
    "finishing_drive":          "Finishing drive",
    "pattern_vision":           "Pattern vision",
    "risk_stance":              "Risk stance",
    "emotional_steadiness":     "Emotional steadiness",
    "emotional_reach":          "Emotional reach",
    "self_treatment":           "Self-treatment",
    "trust_gradient":           "Trust gradient",
    "direct_speech":            "Direct speech",
    "fair_play":                "Fair play",
    "patience":                 "Patience with others",
    "forgiveness_depth":        "Forgiveness depth",
    "social_presence":          "Social presence",
    "vulnerability_visibility": "Vulnerability visibility",
    "identity_coherence":       "Identity coherence",
}

POP_MEAN = 3.0
SD = 1.15


# ── Abramowitz & Stegun normal CDF, matches quiz.html ────

def _cdf(z: float) -> float:
    p = 0.2316419
    b1, b2, b3 = 0.319381530, -0.356563782, 1.781477937
    b4, b5 = -1.821255978, 1.330274429
    az = abs(z)
    t = 1.0 / (1.0 + p * az)
    pdf = math.exp(-0.5 * az * az) / math.sqrt(2.0 * math.pi)
    cdf_pos = 1.0 - pdf * (b1 * t + b2 * t**2 + b3 * t**3 + b4 * t**4 + b5 * t**5)
    return cdf_pos if z >= 0 else 1.0 - cdf_pos


def _mean_to_percentile(mean: float) -> int:
    z = (mean - POP_MEAN) / SD
    return max(1, min(99, round(_cdf(z) * 100)))


def _raw_for_likert(value: int, reversed_: bool) -> int:
    return (6 - value) if reversed_ else value


# ── Confidence from item-agreement SD ────────────────────

def _confidence_from_values(values, scale_max=1.0):
    """Input: values on [0, scale_max]. SD on normalized [0,1]: max SD = 0.5
    for perfect disagreement. confidence_pct = 100 × (1 - sd/0.5)."""
    if not values or len(values) < 2:
        return {"confidence": "moderate", "confidence_pct": 55}
    normed = [v / scale_max for v in values]
    mean = sum(normed) / len(normed)
    variance = sum((v - mean) ** 2 for v in normed) / len(normed)
    sd = math.sqrt(variance)
    norm = min(1.0, sd / 0.5)
    pct = max(0, min(100, round((1 - norm) * 100)))
    if pct >= 70:
        band = "high"
    elif pct >= 40:
        band = "moderate"
    else:
        band = "low"
    return {"confidence": band, "confidence_pct": pct}


# ── Thread scoring ───────────────────────────────────────

def compute_thread_scores(raw_responses: list) -> list:
    """Rebuild the 14-thread list from raw_responses (likert + contrast)."""
    # Collect likert contributions per thread: [(raw, weight, itemId)]
    likert_by_thread = defaultdict(list)
    # Collect contrast contributions: {thread: {inner: [values], outer: [values], itemIds: [...]}}
    contrast_by_thread = defaultdict(lambda: {"inner": [], "outer": [], "itemIds": []})

    for r in raw_responses:
        rtype = r.get("type")
        if rtype == "likert":
            value = r.get("value")
            if value is None:
                continue
            reversed_ = bool(r.get("reversed"))
            raw = _raw_for_likert(value, reversed_)
            loads = r.get("loads") or []
            for load in loads:
                th = load.get("thread")
                w = load.get("weight", 1.0)
                if th:
                    likert_by_thread[th].append((raw, w, r.get("item_id")))
        elif rtype == "contrast":
            # CONVENTION (all 16 contrast items): left pole = high-thread in
            # inner context, right pole = low-thread in outer context.
            # So inner_score = left_value, outer_score = 100 - right_value.
            # See quiz.html _collectContrastLoads for the full rationale.
            th = r.get("thread")
            if not th:
                continue
            lv = r.get("left_value")
            rv = r.get("right_value")
            if lv is not None:
                contrast_by_thread[th]["inner"].append(lv)
            if rv is not None:
                contrast_by_thread[th]["outer"].append(100 - rv)  # INVERT
            contrast_by_thread[th]["itemIds"].append(r.get("item_id"))

    threads_out = []
    for key in THREAD_KEYS:
        name = THREAD_NAMES[key]
        is_situational = key in THREAD_SITUATIONAL

        # 1. Likert weighted mean → pseudo-percentile
        likert_items = likert_by_thread.get(key, [])
        likert_pct = None
        if likert_items:
            total_w = sum(w for _, w, _ in likert_items)
            weighted_sum = sum(r * w for r, w, _ in likert_items)
            if total_w > 0:
                likert_mean = weighted_sum / total_w
                likert_pct = _mean_to_percentile(likert_mean)

        # 2. Contrast contributions (situational threads only)
        contrast = contrast_by_thread.get(key, {"inner": [], "outer": [], "itemIds": []})
        inner_vals = contrast["inner"]
        outer_vals = contrast["outer"]
        inner_pct = round(sum(inner_vals) / len(inner_vals)) if inner_vals else None
        outer_pct = round(sum(outer_vals) / len(outer_vals)) if outer_vals else None

        # Aggregate score
        if is_situational and inner_pct is not None and outer_pct is not None:
            ctx_mean = (inner_pct + outer_pct) / 2
            if likert_pct is not None:
                score = round((likert_pct + ctx_mean) / 2)
            else:
                score = round(ctx_mean)
        elif likert_pct is not None:
            score = likert_pct
        else:
            score = 50  # no data fallback

        # Contexts + spread for situational threads
        contexts = None
        spread = None
        if is_situational and inner_pct is not None and outer_pct is not None:
            contexts = {"inner": max(1, min(99, inner_pct)), "outer": max(1, min(99, outer_pct))}
            spread = abs(contexts["inner"] - contexts["outer"])

        # Confidence: per-modality, weighted-averaged by item count.
        # - Likert: direction-align each item by its load weight (negative-weight
        #   cross-loaders point the OTHER way on this thread; flipping avoids
        #   treating internally-consistent answers as disagreement).
        # - Contrast inner / outer: kept as separate pools so that legitimate
        #   situational spread doesn't inflate SD and collapse confidence.
        likert_aligned = []
        for raw, w, _ in likert_items:
            v = (raw - 1) / 4.0
            likert_aligned.append(v if w >= 0 else (1.0 - v))
        inner01 = [v / 100.0 for v in inner_vals]
        outer01 = [v / 100.0 for v in outer_vals]
        pools = [p for p in (likert_aligned, inner01, outer01) if len(p) >= 2]
        if not pools:
            conf_pct = 55
        else:
            total_w = 0
            weighted = 0.0
            for p in pools:
                c = _confidence_from_values(p, scale_max=1.0)["confidence_pct"]
                weighted += c * len(p)
                total_w += len(p)
            conf_pct = round(weighted / total_w)
        if conf_pct >= 70:
            conf_band = "high"
        elif conf_pct >= 40:
            conf_band = "moderate"
        else:
            conf_band = "low"
        conf = {"confidence": conf_band, "confidence_pct": conf_pct}

        # Collect loads for traceability
        item_ids = [iid for _, _, iid in likert_items] + contrast["itemIds"]

        threads_out.append({
            "key":                key,
            "name":               name,
            "score":              max(1, min(99, int(score))),
            "confidence":         conf["confidence"],
            "confidence_pct":     conf["confidence_pct"],
            "situational":        is_situational,
            "contexts":           contexts,
            "situational_spread": spread,
            "loads":              item_ids,
        })
    return threads_out


# ── Attachment re-scoring ────────────────────────────────

def compute_attachment(attachment_raw: list, framing: str = None) -> dict:
    anxiety_raws = []
    avoidance_raws = []
    for r in attachment_raw:
        v = r.get("value")
        if v is None:
            continue
        raw = (6 - v) if r.get("reversed") else v
        sub = r.get("subscale")
        if sub == "anxiety":
            anxiety_raws.append(raw)
        elif sub == "avoidance":
            avoidance_raws.append(raw)
    anxiety = _mean_to_percentile(sum(anxiety_raws) / len(anxiety_raws)) if anxiety_raws else 50
    avoidance = _mean_to_percentile(sum(avoidance_raws) / len(avoidance_raws)) if avoidance_raws else 50
    if anxiety >= 50 and avoidance < 50: style = "preoccupied-anxious"
    elif anxiety < 50 and avoidance >= 50: style = "dismissive-avoidant"
    elif anxiety >= 50 and avoidance >= 50: style = "fearful"
    else: style = "secure"
    d_anx = abs(anxiety - 50) / 50.0
    d_avd = abs(avoidance - 50) / 50.0
    style_confidence = round(min(d_anx, d_avd) * 100) / 100

    # Per-subscale internal consistency: direction-aligned raws (1-5 → 0-1)
    # already handled by `reversed` flag flipping value on load, so raw ∈ [1,5]
    # all point "high subscale = high raw". Compute SD-based confidence directly.
    def _subscale_conf(raws):
        if len(raws) < 2:
            return {"confidence": "moderate", "confidence_pct": 55}
        vals01 = [(r - 1) / 4.0 for r in raws]
        return _confidence_from_values(vals01, scale_max=1.0)
    anx_conf = _subscale_conf(anxiety_raws)
    avd_conf = _subscale_conf(avoidance_raws)

    out = {
        "anxiety":              anxiety,
        "avoidance":            avoidance,
        "style":                style,
        "style_confidence":     style_confidence,
        "anxiety_confidence":       anx_conf["confidence"],
        "anxiety_confidence_pct":   anx_conf["confidence_pct"],
        "avoidance_confidence":     avd_conf["confidence"],
        "avoidance_confidence_pct": avd_conf["confidence_pct"],
        "raw_responses":        attachment_raw,
    }
    if framing:
        out["framing"] = framing
    return out


# ── Main ─────────────────────────────────────────────────

def rescore(doc: dict) -> dict:
    traits = doc.get("traits") or {}
    raw = traits.get("raw_responses") or []
    new_threads = compute_thread_scores(raw)
    traits["threads"] = new_threads
    doc["traits"] = traits

    # Attachment
    att = doc.get("attachment") or {}
    att_raw = att.get("raw_responses") or []
    if att_raw:
        doc["attachment"] = compute_attachment(att_raw, att.get("framing"))

    # Then piggyback on existing recompute for MBTI / PSS / ERI
    doc = _recompute_module.recompute(doc)
    return doc


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path("quiz-results.json")
    if not path.exists():
        print(f"rescore: {path} not found", file=sys.stderr)
        return 2
    doc = json.loads(path.read_text(encoding="utf-8"))
    before_threads = {t["key"]: t["score"] for t in (doc.get("traits") or {}).get("threads", [])}
    doc = rescore(doc)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")

    after_threads = {t["key"]: t["score"] for t in doc["traits"]["threads"]}
    print(f"wrote {path}")
    print("  thread scores (before → after):")
    for k in THREAD_KEYS:
        b = before_threads.get(k, "?")
        a = after_threads.get(k, "?")
        delta = ""
        if isinstance(b, int) and isinstance(a, int):
            d = a - b
            if d != 0:
                delta = f"  ({'+' if d > 0 else ''}{d})"
        print(f"    {THREAD_NAMES[k]:<28} {b:>3} \u2192 {a:>3}{delta}")

    mt = doc.get("mbti_translation") or {}
    pss = doc.get("pss") or {}
    eri = doc.get("eri") or {}
    print()
    print(f"  MBTI:  {mt.get('code','?')} \u00b7 {mt.get('name','')} \u00b7 {mt.get('confidence','?')}/{mt.get('confidence_pct','?')}")
    if mt.get("contexts"):
        i = mt["contexts"]["inner"]; o = mt["contexts"]["outer"]
        print(f"         inner {i['code']} / outer {o['code']}")
    print(f"  PSS:   {pss.get('score','?')} ({pss.get('band','?')}) pct {pss.get('percentile','?')}")
    print(f"  ERI:   {eri.get('score','?')} pct {eri.get('percentile','?')} \u00b7 conf {eri.get('confidence','?')}/{eri.get('confidence_pct','?')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
