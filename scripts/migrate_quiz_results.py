#!/usr/bin/env python3
"""migrate_quiz_results.py — upgrade old-schema quiz-results.json to the triple-read schema.

Old schema (pre-Phase-Z2): each thread carried flat `score`, `confidence`, `contexts: {inner,outer}`,
`situational_spread`; PSS was one block with `score`, `mean_abs_dev`, `per_thread`.

New schema (Phase Z2): each thread carries `reads: {inner, outer, combined}` (each with score +
confidence + confidence_pct), `signature_shape` (one of center|consistent|split|asymmetric|null),
and `spread`; PSS has three parallel blocks (inner, outer, combined).

Approximation strategy: the old computed `contexts.{inner,outer}` already hold the inner/outer
pole readings; the old `score` is a blended read close to the new `combined.score`. We reuse
those values directly (the minor math delta from shared-likert-backbone rescoring is smaller
than the quiz re-test reliability). Confidence values are triplicated from the old pooled value.
PSS is fully recomputed from the new thread reads using the new math.

Usage:
    python src/migrate_quiz_results.py OLD.json [--output NEW.json]

Defaults --output to OLD-stem + `.migrated.json`. Idempotent: if any thread already has `reads`,
exits with a notice and does not overwrite.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

THREAD_SITUATIONAL = {
    "trust_gradient", "direct_speech", "fair_play", "patience",
    "forgiveness_depth", "social_presence", "vulnerability_visibility",
    "identity_coherence",
}


# ── Scoring math (mirrors app/quiz.html exactly) ────────────────────────────

def _normal_cdf_scalar(z: float) -> float:
    """Abramowitz-Stegun approximation — same coefficients as quiz.html _normalCDF."""
    p = 0.2316419
    b1, b2, b3 = 0.319381530, -0.356563782, 1.781477937
    b4, b5 = -1.821255978, 1.330274429
    abs_z = abs(z)
    t = 1 / (1 + p * abs_z)
    pdf = math.exp(-0.5 * abs_z * abs_z) / math.sqrt(2 * math.pi)
    cdf_pos = 1 - pdf * (b1 * t + b2 * t * t + b3 * t * t * t + b4 * t * t * t * t + b5 * t * t * t * t * t)
    return cdf_pos if z >= 0 else 1 - cdf_pos


def _mean_to_percentile(mean: float | None) -> int:
    if mean is None:
        return 50
    z = (mean - 3.0) / 1.15
    return max(1, min(99, round(_normal_cdf_scalar(z) * 100)))


def _compute_confidence(values_01: list[float]) -> tuple[int, str]:
    """Confidence from stdev of 0-1-scaled values. 0.5 sd = max disagreement → conf 0."""
    if not values_01 or len(values_01) < 2:
        return (55, "moderate")
    mean = sum(values_01) / len(values_01)
    variance = sum((v - mean) ** 2 for v in values_01) / len(values_01)
    sd = math.sqrt(variance)
    norm = min(1.0, sd / 0.5)
    pct = round((1 - norm) * 100)
    clamped = max(0, min(100, pct))
    if clamped >= 70:
        band = "high"
    elif clamped >= 40:
        band = "moderate"
    else:
        band = "low"
    return (clamped, band)


def _read_from_pool(likert_items: list[dict], slider_vals_01: list[float]) -> dict:
    """Replicates app/quiz.html's _computeReadFromPool.

    likert_items: list of {raw (1-5 int), weight (signed float)} for the thread's
                  cross-loading items. Direction-aligned via weight sign.
    slider_vals_01: raw 0-1 slider values that feed this read.

    Returns {score (1-99 int), confidence (str), confidence_pct (int)}.
    """
    # Direction-align likert to 0-1
    likert_aligned_01 = []
    for it in likert_items:
        v = (it["raw"] - 1) / 4
        if it["weight"] < 0:
            v = 1 - v
        likert_aligned_01.append(v)

    # Pool with weights: likert items use |weight|, sliders weight 1 each
    weighted_sum = 0.0
    total_weight = 0.0
    all_vals = []
    for v01, it in zip(likert_aligned_01, likert_items):
        w = abs(it["weight"])
        weighted_sum += v01 * w
        total_weight += w
        all_vals.append(v01)
    for v in slider_vals_01:
        weighted_sum += v * 1.0
        total_weight += 1.0
        all_vals.append(v)

    if not all_vals:
        return {"score": 50, "confidence": "low", "confidence_pct": 55}

    mean01 = weighted_sum / total_weight if total_weight > 0 else 0.5
    likert_mean = mean01 * 4 + 1
    score = _mean_to_percentile(likert_mean)
    conf_pct, conf_band = _compute_confidence(all_vals)
    return {"score": int(score), "confidence": conf_band, "confidence_pct": int(conf_pct)}


def _gather_thread_inputs_from_raw(raw_responses: list[dict]) -> dict:
    """Walk raw_responses and group by thread.

    Returns {thread_key: {'likert': [{raw, weight}], 'inner_sliders': [0-100], 'outer_sliders': [0-100]}}.
    """
    by_thread: dict = {}
    for r in raw_responses or []:
        if not isinstance(r, dict):
            continue
        rtype = r.get("type")
        if rtype == "likert":
            value = r.get("value")
            loads = r.get("loads") or []
            if value is None or not loads:
                continue
            # Apply item-level direction reversal first — this matches _rawForLikert in quiz.html.
            # Reverse-worded items store `reversed: true`; a raw 5 there means "strong disagree"
            # which translates to thread-low, so we flip to 6-value before pooling.
            reversed_ = bool(r.get("reversed"))
            raw = (6 - value) if reversed_ else value
            for ld in loads:
                if not isinstance(ld, dict):
                    continue
                t = ld.get("thread")
                w = ld.get("weight")
                if not t or w is None:
                    continue
                by_thread.setdefault(t, {"likert": [], "inner_sliders": [], "outer_sliders": []})
                by_thread[t]["likert"].append({"raw": raw, "weight": float(w)})
        elif rtype == "contrast":
            t = r.get("thread")
            if not t:
                continue
            left = r.get("left_value")
            right = r.get("right_value")
            by_thread.setdefault(t, {"likert": [], "inner_sliders": [], "outer_sliders": []})
            # Match quiz.html _collectContrastLoads: inner = left, outer = 100 - right
            if left is not None:
                by_thread[t]["inner_sliders"].append(float(left))
            if right is not None:
                by_thread[t]["outer_sliders"].append(100 - float(right))
    return by_thread


def classify_signature_shape(inner: float, outer: float) -> str:
    """Qualitative shape classifier for (inner, outer).

    Order matters — asymmetric checked BEFORE split so one-midline-one-extreme
    patterns (e.g. inner=50, outer=80) get the more accurate label. A genuine
    split requires both sides to be non-midline.
    """
    d2 = math.sqrt((inner - 50) ** 2 + (outer - 50) ** 2) / math.sqrt(2)
    if d2 < 15:
        return "center"
    inner_mid = 45 <= inner <= 55
    outer_mid = 45 <= outer <= 55
    inner_ext = inner >= 65 or inner <= 35
    outer_ext = outer >= 65 or outer <= 35
    if (inner_mid and outer_ext) or (outer_mid and inner_ext):
        return "asymmetric"
    if abs(inner - outer) >= 30:
        return "split"
    if (inner >= 65 and outer >= 65) or (inner <= 35 and outer <= 35):
        return "consistent"
    return "center"


def _normal_cdf(z: float) -> float:
    """Standard normal CDF — same math as quiz.html's _normalCDF."""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _pss_map_score(dev_mean: float) -> int:
    return max(40, min(200, round(100 + (dev_mean - 20) * 3)))


def _pss_band(s: int) -> str:
    if s >= 145:
        return "very-strong"
    if s >= 125:
        return "strong"
    if s >= 105:
        return "defined"
    if s >= 85:
        return "average"
    return "center-clustered"


def _pss_percentile(s: int) -> float:
    # Keep 4dp tail precision so a 99.54%ile composite displays as "99.5", not "99.0".
    raw = _normal_cdf((s - 100) / 15) * 100
    return max(0.0001, min(99.9999, round(raw * 10000) / 10000))


def migrate_thread(t: dict, thread_inputs: dict | None = None) -> dict:
    """Convert one old-schema thread dict into a new-schema thread dict.

    If `thread_inputs` is provided (from `_gather_thread_inputs_from_raw`), recompute the three
    reads from raw item-level data for proper per-read confidences. Otherwise fall back to the
    approximation from old computed fields (triplicated confidence — lossy but handles files
    that lack raw_responses).
    """
    key = t.get("key")
    name = t.get("name")
    situational = t.get("situational", key in THREAD_SITUATIONAL)
    loads = t.get("loads", [])
    body = t.get("body")

    if thread_inputs is not None:
        # Full rescoring path — proper per-read confidences
        ti = thread_inputs.get(key) or {"likert": [], "inner_sliders": [], "outer_sliders": []}
        likert = ti["likert"]
        inner_sliders_01 = [s / 100 for s in ti["inner_sliders"]]
        outer_sliders_01 = [s / 100 for s in ti["outer_sliders"]]

        if situational:
            inner_read = _read_from_pool(likert, inner_sliders_01)
            outer_read = _read_from_pool(likert, outer_sliders_01)
            combined_read = _read_from_pool(likert, inner_sliders_01 + outer_sliders_01)
        else:
            # Non-situational — all three reads identical, from likert only
            r = _read_from_pool(likert, [])
            inner_read = dict(r)
            outer_read = dict(r)
            combined_read = dict(r)

        inner_score = inner_read["score"]
        outer_score = outer_read["score"]
    else:
        # Approximation fallback from old computed fields
        old_score = t.get("score") or 50
        old_conf = t.get("confidence") or "moderate"
        old_conf_pct = t.get("confidence_pct") or 55
        contexts = t.get("contexts") or {}
        inner_score = contexts.get("inner") if situational else old_score
        outer_score = contexts.get("outer") if situational else old_score
        if inner_score is None:
            inner_score = old_score
        if outer_score is None:
            outer_score = old_score
        inner_read    = {"score": int(inner_score), "confidence": old_conf, "confidence_pct": int(old_conf_pct)}
        outer_read    = {"score": int(outer_score), "confidence": old_conf, "confidence_pct": int(old_conf_pct)}
        combined_read = {"score": int(old_score),   "confidence": old_conf, "confidence_pct": int(old_conf_pct)}

    signature_shape = None
    spread = None
    if situational:
        signature_shape = classify_signature_shape(inner_score, outer_score)
        spread = int(abs(inner_score - outer_score))

    out = {
        "key": key,
        "name": name,
        "situational": bool(situational),
        "loads": loads,
        "signature_shape": signature_shape,
        "spread": spread,
        "reads": {
            "inner": inner_read,
            "outer": outer_read,
            "combined": combined_read,
        },
    }
    if body is not None:
        out["body"] = body
    return out


THREAD_PRIORS = {
    "emotional_steadiness":     {"mean": 58, "sd": 22, "high_weight": 1.5, "low_weight": 0.6},
    "patience":                 {"mean": 62, "sd": 22, "high_weight": 1.3, "low_weight": 0.7},
    "fair_play":                {"mean": 70, "sd": 20, "high_weight": 0.7, "low_weight": 2.0},
    "trust_gradient":           {"mean": 52, "sd": 24, "high_weight": 0.9, "low_weight": 1.3},
    "direct_speech":            {"mean": 48, "sd": 24, "high_weight": 1.4, "low_weight": 0.9},
    "vulnerability_visibility": {"mean": 48, "sd": 22, "high_weight": 1.5, "low_weight": 0.9},
    "pattern_vision":           {"mean": 58, "sd": 22, "high_weight": 1.4, "low_weight": 0.8},
    "finishing_drive":          {"mean": 53, "sd": 22, "high_weight": 1.3, "low_weight": 1.0},
    "forgiveness_depth":        {"mean": 58, "sd": 22, "high_weight": 1.3, "low_weight": 1.1},
    "emotional_reach":          {"mean": 52, "sd": 22, "high_weight": 1.2, "low_weight": 1.0},
    "self_treatment":           {"mean": 57, "sd": 22, "high_weight": 1.2, "low_weight": 1.2},
    "social_presence":          {"mean": 58, "sd": 24, "high_weight": 1.1, "low_weight": 1.1},
    "identity_coherence":       {"mean": 62, "sd": 20, "high_weight": 1.0, "low_weight": 1.4},
    "risk_stance":              {"mean": 52, "sd": 24, "high_weight": 1.2, "low_weight": 1.2},
}
_DEFAULT_PRIOR = {"mean": 52, "sd": 22, "high_weight": 1.0, "low_weight": 1.0}


def _thread_prior(key: str) -> dict:
    return THREAD_PRIORS.get(key, _DEFAULT_PRIOR)


def _z_from_score(score: float, key: str) -> float:
    p = _thread_prior(key)
    return (score - p["mean"]) / p["sd"]


def _percentile_pos_from_score(score: float, key: str) -> float:
    return max(0.0, min(100.0, _normal_cdf_scalar(_z_from_score(score, key)) * 100))


def _extremity_from_score(score: float, key: str) -> float:
    p = _percentile_pos_from_score(score, key)
    return max(0.0, min(100.0, 100 - 2 * min(p, 100 - p)))


def _direction_weight(score: float, key: str) -> float:
    p = _thread_prior(key)
    return p["high_weight"] if score >= p["mean"] else p["low_weight"]


def _position_band(z: float) -> str:
    if z >=  1.5: return "very-high"
    if z >=  0.5: return "high"
    if z >  -0.5: return "moderate"
    if z >  -1.5: return "low"
    return "very-low"


def _extremity_from_gap(gap: float) -> float:
    p = _normal_cdf_scalar((gap - 15) / 12) * 100
    return max(0.0, min(100.0, (p - 50) * 2))


def _extremity_to_iq(ext: float) -> int:
    # Anchors: ext=25 (avg subject) → 100, ext=100 (theoretical max) → 200. Slope ≈ 1.33.
    return max(40, min(200, round(100 + (ext - 25) * (4 / 3))))


def _build_row(key: str, name: str, score: float) -> dict:
    z = _z_from_score(score, key)
    return {
        "key": key, "name": name, "score": score,
        "z_score":          round(z * 100) / 100,
        "extremity":        round(_extremity_from_score(score, key) * 10) / 10,
        "percentile_pos":   round(_percentile_pos_from_score(score, key) * 10) / 10,
        "position_band":    _position_band(z),
        "direction_weight": _direction_weight(score, key),
    }


def _weighted_mean(rows: list[dict]) -> float:
    num = sum(r["extremity"] * r["direction_weight"] for r in rows)
    den = sum(r["direction_weight"] for r in rows)
    return (num / den) if den > 0 else 0.0


def recompute_pss(threads: list[dict]) -> dict:
    """Recompute PSS from the new-schema threads using per-thread priors,
    asymmetric directional weights, and bell-curve extremity."""
    inner_rows, outer_rows, comb_rows = [], [], []
    gap_ext_sum = 0.0
    gap_ext_count = 0

    for t in threads:
        inner = t["reads"]["inner"]["score"]
        outer = t["reads"]["outer"]["score"]
        comb  = t["reads"]["combined"]["score"]

        inner_rows.append(_build_row(t["key"], t["name"], inner))
        outer_rows.append(_build_row(t["key"], t["name"], outer))

        gap = None
        gap_ext = None
        if t.get("situational"):
            gap = abs(inner - outer)
            gap_ext = _extremity_from_gap(gap)
            gap_ext_sum += gap_ext
            gap_ext_count += 1

        comb_row = _build_row(t["key"], t["name"], comb)
        comb_row["gap"] = round(gap) if gap is not None else None
        comb_row["gap_extremity"] = round(gap_ext * 10) / 10 if gap_ext is not None else None
        comb_row["signature_shape"] = t.get("signature_shape") if t.get("situational") else None
        comb_rows.append(comb_row)

    inner_ext_mean = _weighted_mean(inner_rows)
    outer_ext_mean = _weighted_mean(outer_rows)
    comb_ext_mean  = _weighted_mean(comb_rows)
    gap_ext_mean   = (gap_ext_sum / gap_ext_count) if gap_ext_count else 0.0

    combined_composite = min(100.0, comb_ext_mean + 0.4 * gap_ext_mean)

    inner_score = _extremity_to_iq(inner_ext_mean)
    outer_score = _extremity_to_iq(outer_ext_mean)
    comb_score  = _extremity_to_iq(combined_composite)

    return {
        "inner": {
            "score": inner_score,
            "percentile": _pss_percentile(inner_score),
            "band": _pss_band(inner_score),
            "mean_extremity": round(inner_ext_mean * 10) / 10,
            "per_thread": inner_rows,
        },
        "outer": {
            "score": outer_score,
            "percentile": _pss_percentile(outer_score),
            "band": _pss_band(outer_score),
            "mean_extremity": round(outer_ext_mean * 10) / 10,
            "per_thread": outer_rows,
        },
        "combined": {
            "score": comb_score,
            "percentile": _pss_percentile(comb_score),
            "band": _pss_band(comb_score),
            "mean_extremity":      round(comb_ext_mean * 10) / 10,
            "gap_extremity_mean":  round(gap_ext_mean * 10) / 10,
            "composite_extremity": round(combined_composite * 10) / 10,
            "per_thread": comb_rows,
        },
        "baseline_definition": (
            "Per-thread extremity is calibrated against that thread's own bell curve "
            "(THREAD_PRIORS — different mean / SD per thread, e.g. patience: μ=60, σ=16). "
            "Composite is a weighted mean: each thread carries asymmetric high_weight / "
            "low_weight multipliers — high-direction-rare threads (e.g. very high steadiness) "
            "weigh heavier than low-direction-common ones. Combined adds a gap-rarity boost "
            "(×0.4) over the situational gap distribution N(15, 12). Final composite is mapped "
            "to the IQ-style 40-200 scale via 100 + (ext - 25) × 1.33."
        ),
    }


def is_already_migrated(data: dict) -> bool:
    threads = (data.get("traits") or {}).get("threads") or []
    return any(isinstance(t, dict) and "reads" in t for t in threads)


def migrate(data: dict) -> dict:
    traits_old = data.get("traits") or {}
    threads_old = traits_old.get("threads") or []
    raw_responses = traits_old.get("raw_responses") or []

    thread_inputs = _gather_thread_inputs_from_raw(raw_responses) if raw_responses else None
    threads_new = [migrate_thread(t, thread_inputs) for t in threads_old if isinstance(t, dict)]

    out = dict(data)
    out["traits"] = dict(traits_old)
    out["traits"]["threads"] = threads_new

    if threads_new:
        out["pss"] = recompute_pss(threads_new)

    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="old-schema quiz-results.json")
    ap.add_argument("--output", type=Path, default=None, help="output path (default: <input>.migrated.json)")
    args = ap.parse_args(argv)

    if not args.input.exists():
        print(f"migrate: input file not found: {args.input}", file=sys.stderr)
        return 1

    data = json.loads(args.input.read_text(encoding="utf-8"))

    if is_already_migrated(data):
        print(f"migrate: {args.input} already has the new schema (reads.* detected). Nothing to do.")
        return 0

    migrated = migrate(data)

    out_path = args.output or args.input.with_suffix(".migrated.json")
    out_path.write_text(json.dumps(migrated, indent=2, ensure_ascii=False), encoding="utf-8")

    n_threads = len(((migrated.get("traits") or {}).get("threads")) or [])
    print(f"migrate: wrote {out_path} ({n_threads} threads migrated)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
