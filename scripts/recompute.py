#!/usr/bin/env python3
"""recompute.py — post-submission upgrade for Phase-Z self-report features.

Reads `quiz-results.json` and, from the thread scores already computed by the
quiz, (re)derives:
  - `mbti_translation` — new T/F-blended mapping + contexts block when
    social_presence or direct_speech shows a situational spread ≥22pt
  - `pss` — Personality Signature Strength composite on a 40-200 IQ-style scale
  - `eri` — Emotional-Relational Index (self-reported) composite + 4 sub-factors
    on the same 40-200 scale

Does NOT touch thread scores themselves, foundation, attachment, or raw_responses.
Only re-derives the composite blocks. Safe to re-run; idempotent.

Usage:
    python recompute.py [path/to/quiz-results.json]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

# ── MBTI tables ──────────────────────────────────────────

MBTI_TYPES = {
    "INTJ": "The Architect",     "INTP": "The Logician",
    "ENTJ": "The Commander",     "ENTP": "The Debater",
    "INFJ": "The Advocate",      "INFP": "The Mediator",
    "ENFJ": "The Protagonist",   "ENFP": "The Campaigner",
    "ISTJ": "The Logistician",   "ISFJ": "The Defender",
    "ESTJ": "The Executive",     "ESFJ": "The Consul",
    "ISTP": "The Virtuoso",      "ISFP": "The Adventurer",
    "ESTP": "The Entrepreneur",  "ESFP": "The Entertainer",
}
MBTI_CONTEXT_SPLIT_THRESHOLD = 22


def _lean_strength(score: float) -> str:
    d = abs(score - 50)
    if d < 5:  return "near-midpoint (noisy)"
    if d < 10: return "mild"
    if d < 20: return "clear"
    if d < 30: return "strong"
    return "very strong"


def _tf_score(emotional_reach: float, direct_speech_score: float) -> float:
    return 0.5 * emotional_reach + 0.5 * (100 - direct_speech_score)


def _lean_code(sp: float, pv: float, tf: float, fd: float) -> str:
    return (
        ("E" if sp >= 50 else "I")
        + ("N" if pv >= 50 else "S")
        + ("F" if tf >= 50 else "T")
        + ("J" if fd >= 50 else "P")
    )


def _confidence_from_axes(axes: list[float]) -> dict:
    distances = [abs(s - 50) for s in axes]
    min_dist = min(distances)
    if all(d >= 25 for d in distances):
        band = "high"
    elif all(d >= 15 for d in distances):
        band = "moderate"
    else:
        band = "low"
    pct = max(0, min(100, round(min_dist * 2)))
    return {"confidence": band, "confidence_pct": pct, "min_dist": min_dist, "distances": distances}


# ── Normal CDF (Abramowitz & Stegun), matches quiz.html ──────────

def _cdf(z: float) -> float:
    p = 0.2316419
    b1, b2, b3 = 0.319381530, -0.356563782, 1.781477937
    b4, b5 = -1.821255978, 1.330274429
    az = abs(z)
    t = 1.0 / (1.0 + p * az)
    pdf = math.exp(-0.5 * az * az) / math.sqrt(2.0 * math.pi)
    cdf_pos = 1.0 - pdf * (b1 * t + b2 * t**2 + b3 * t**3 + b4 * t**4 + b5 * t**5)
    return cdf_pos if z >= 0 else 1.0 - cdf_pos


def _iq_percentile(score: int) -> int:
    """Normal CDF percentile for an IQ-style score (mean=100, SD=15)."""
    z = (score - 100) / 15.0
    return max(1, min(99, round(_cdf(z) * 100)))


# ── MBTI translation recompute ───────────────────────────

def recompute_mbti(traits: dict) -> dict:
    threads = traits.get("threads") or []
    by_key = {t["key"]: t for t in threads if isinstance(t, dict) and "key" in t}

    def score(key, default=50):
        t = by_key.get(key)
        return t["score"] if (t and t.get("score") is not None) else default
    def ctx(key):
        t = by_key.get(key)
        return (t or {}).get("contexts") or None
    def spread(key):
        t = by_key.get(key)
        return (t or {}).get("situational_spread") or 0

    pv = score("pattern_vision")
    er = score("emotional_reach")
    fd = score("finishing_drive")

    # For situational axes, aggregate uses OUTER (stranger-facing) context —
    # the public MBTI read most people mean — not an average of inner+outer.
    sp_ctx = ctx("social_presence"); ds_ctx = ctx("direct_speech")
    sp = (sp_ctx or {}).get("outer", score("social_presence"))
    ds = (ds_ctx or {}).get("outer", score("direct_speech"))
    tf_agg = _tf_score(er, ds)

    code = _lean_code(sp, pv, tf_agg, fd)
    name = MBTI_TYPES.get(code, "")
    conf = _confidence_from_axes([sp, pv, tf_agg, fd])
    sp_lbl = "outer " if sp_ctx else ""
    ds_lbl = "outer " if ds_ctx else ""
    derivation = {
        "E/I": f"Social presence {sp_lbl}{round(sp)} \u2192 {'E' if sp >= 50 else 'I'} ({_lean_strength(sp)})",
        "S/N": f"Pattern vision at {round(pv)} \u2192 {'N' if pv >= 50 else 'S'} ({_lean_strength(pv)})",
        "T/F": f"Emotional reach {round(er)} + direct speech {ds_lbl}{round(ds)} \u2192 T/F {round(tf_agg)} \u2192 {'F' if tf_agg >= 50 else 'T'} ({_lean_strength(tf_agg)})",
        "J/P": f"Finishing drive at {round(fd)} \u2192 {'J' if fd >= 50 else 'P'} ({_lean_strength(fd)})",
    }

    sp_spread = spread("social_presence"); ds_spread = spread("direct_speech")
    contexts = None
    if (sp_spread >= MBTI_CONTEXT_SPLIT_THRESHOLD and sp_ctx) or \
       (ds_spread >= MBTI_CONTEXT_SPLIT_THRESHOLD and ds_ctx):
        sp_in, sp_out = (sp_ctx or {}).get("inner", sp), (sp_ctx or {}).get("outer", sp)
        ds_in, ds_out = (ds_ctx or {}).get("inner", ds), (ds_ctx or {}).get("outer", ds)
        tf_in, tf_out = _tf_score(er, ds_in), _tf_score(er, ds_out)
        code_in,  code_out  = _lean_code(sp_in,  pv, tf_in,  fd), _lean_code(sp_out, pv, tf_out, fd)
        conf_in,  conf_out  = _confidence_from_axes([sp_in, pv, tf_in, fd]), _confidence_from_axes([sp_out, pv, tf_out, fd])
        contexts = {
            "inner": {
                "code":           code_in,
                "name":           MBTI_TYPES.get(code_in, ""),
                "confidence":     conf_in["confidence"],
                "confidence_pct": conf_in["confidence_pct"],
                "derivation": {
                    "E/I": f"Social presence inner {round(sp_in)} \u2192 {'E' if sp_in >= 50 else 'I'} ({_lean_strength(sp_in)})",
                    "S/N": f"Pattern vision {round(pv)} \u2192 {'N' if pv >= 50 else 'S'} ({_lean_strength(pv)})",
                    "T/F": f"Emotional reach {round(er)} + direct speech inner {round(ds_in)} \u2192 T/F {round(tf_in)} \u2192 {'F' if tf_in >= 50 else 'T'} ({_lean_strength(tf_in)})",
                    "J/P": f"Finishing drive {round(fd)} \u2192 {'J' if fd >= 50 else 'P'} ({_lean_strength(fd)})",
                },
            },
            "outer": {
                "code":           code_out,
                "name":           MBTI_TYPES.get(code_out, ""),
                "confidence":     conf_out["confidence"],
                "confidence_pct": conf_out["confidence_pct"],
                "derivation": {
                    "E/I": f"Social presence outer {round(sp_out)} \u2192 {'E' if sp_out >= 50 else 'I'} ({_lean_strength(sp_out)})",
                    "S/N": f"Pattern vision {round(pv)} \u2192 {'N' if pv >= 50 else 'S'} ({_lean_strength(pv)})",
                    "T/F": f"Emotional reach {round(er)} + direct speech outer {round(ds_out)} \u2192 T/F {round(tf_out)} \u2192 {'F' if tf_out >= 50 else 'T'} ({_lean_strength(tf_out)})",
                    "J/P": f"Finishing drive {round(fd)} \u2192 {'J' if fd >= 50 else 'P'} ({_lean_strength(fd)})",
                },
            },
        }

    # Caveats — ONLY flag things that affect the MBTI code itself:
    #   1. Context-letter flips on MBTI-derivation threads (E/I, T/F).
    #   2. An aggregate axis within 10 pts of the midpoint (noise call).
    # Non-MBTI thread splits are reported with thread shape, not under MBTI caveats.
    caveats = []
    if contexts and contexts["inner"]["code"] != contexts["outer"]["code"]:
        flips = [axis for axis, a_i, a_o in zip(("E/I","S/N","T/F","J/P"), contexts["inner"]["code"], contexts["outer"]["code"]) if a_i != a_o]
        verb = "flip" if len(flips) > 1 else "flips"
        caveats.append(f"The {' and '.join(flips)} letter{'s' if len(flips)>1 else ''} {verb} by context \u2014 inner reads {contexts['inner']['code']}, outer reads {contexts['outer']['code']}. The aggregate {code} reports the outer (stranger-facing) read \u2014 that's the public MBTI most people mean.")
    if conf["min_dist"] < 10:
        axis_labels = ["E/I", "S/N", "T/F", "J/P"]
        min_idx = conf["distances"].index(conf["min_dist"])
        caveats.append(f"The {axis_labels[min_idx]} aggregate call is near noise \u2014 the source thread sits within {round(conf['min_dist'])} points of the midpoint.")
    caveats_text = " ".join(caveats) if caveats else "Translation is clean on this profile \u2014 no context-flips on the MBTI axes and no aggregate axis near the midpoint."

    mt = {
        "code":           code,
        "name":           name,
        "confidence":     conf["confidence"],
        "confidence_pct": conf["confidence_pct"],
        "derivation":     derivation,
        "caveats":        caveats_text,
    }
    if contexts: mt["contexts"] = contexts
    return mt


# ── PSS ──────────────────────────────────────────────────

def compute_pss(threads: list) -> dict:
    scores = [t["score"] for t in threads if isinstance(t, dict) and isinstance(t.get("score"), (int, float))]
    if not scores:
        return None
    mad = sum(abs(s - 50) for s in scores) / len(scores)
    score = max(40, min(200, round(100 + (mad - 20) * 3)))
    percentile = _iq_percentile(score)
    if score >= 145:   band = "very-strong"
    elif score >= 125: band = "strong"
    elif score >= 105: band = "defined"
    elif score >= 85:  band = "average"
    else:              band = "center-clustered"
    per_thread = [
        {"key": t["key"], "name": t.get("name", ""),
         "deviation": round(abs((t.get("score") or 50) - 50))}
        for t in threads if isinstance(t, dict) and "key" in t
    ]
    return {
        "score": score,
        "percentile": percentile,
        "band": band,
        "mean_abs_dev": round(mad * 10) / 10,
        "per_thread": per_thread,
        "baseline_definition": "Mapped from mean absolute deviation of 14 thread scores from the midline (50) onto an IQ-style 40-200 scale. Mean 100, SD 15.",
    }


# ── ERI ──────────────────────────────────────────────────

ERI_SUBFACTORS = ("self_awareness", "emotional_attunement", "relational_navigation", "self_regulation")


def _eri_direct_from_raw(raw_responses: list) -> dict | None:
    """Aggregate E-prefixed items (§05 Emotional Capacity) by eri_subfactor.
    Returns None if no E-items present (legacy submissions)."""
    import math as _math
    by_sub = {sf: [] for sf in ERI_SUBFACTORS}
    any_found = False
    for r in raw_responses or []:
        sf = r.get("eri_subfactor")
        if not sf or sf not in by_sub:
            continue
        v = r.get("value")
        if v is None:
            continue
        raw = (6 - v) if r.get("reversed") else v
        by_sub[sf].append(raw)
        any_found = True
    if not any_found:
        return None
    sub_scores = {}
    all_vals = []
    for sf in ERI_SUBFACTORS:
        vals = by_sub[sf]
        if vals:
            mean = sum(vals) / len(vals)
            sub_scores[sf] = round((mean - 1) / 4 * 100)
            all_vals.extend(vals)
        else:
            sub_scores[sf] = None
    # Confidence from item-agreement SD (normalized 1-5 → 0-1)
    if len(all_vals) >= 2:
        normed = [(v - 1) / 4 for v in all_vals]
        cmean = sum(normed) / len(normed)
        variance = sum((v - cmean) ** 2 for v in normed) / len(normed)
        sd = _math.sqrt(variance)
        direct_conf_pct = max(0, min(100, round((1 - min(1.0, sd / 0.5)) * 100)))
    else:
        direct_conf_pct = 55
    return {"sub_scores": sub_scores, "direct_conf_pct": direct_conf_pct, "item_count": len(all_vals)}


def compute_eri(threads: list, raw_responses: list = None) -> dict:
    by_key = {t["key"]: t for t in threads if isinstance(t, dict) and "key" in t}
    def sc(k, d=50):    return (by_key.get(k) or {}).get("score") if isinstance((by_key.get(k) or {}).get("score"), (int, float)) else d
    def inner(k, d=50):
        t = by_key.get(k) or {}
        ctx = t.get("contexts") or {}
        return ctx.get("inner") if isinstance(ctx.get("inner"), (int, float)) else (t.get("score") if isinstance(t.get("score"), (int, float)) else d)
    def conf(k, d=50):  return (by_key.get(k) or {}).get("confidence_pct") if isinstance((by_key.get(k) or {}).get("confidence_pct"), (int, float)) else d

    derived = {
        "self_awareness":        sc("identity_coherence")       * 0.40 + sc("vulnerability_visibility") * 0.35 + sc("self_treatment") * 0.25,
        "emotional_attunement":  sc("emotional_reach")          * 0.60 + inner("trust_gradient")        * 0.40,
        "relational_navigation": sc("direct_speech")            * 0.30 + sc("patience")                 * 0.35 + sc("forgiveness_depth") * 0.35,
        "self_regulation":       sc("emotional_steadiness")     * 0.60 + sc("self_treatment")           * 0.40,
    }

    direct = _eri_direct_from_raw(raw_responses or [])
    W_DIRECT, W_DERIVED = 0.60, 0.40
    blended = {}
    for sf in ERI_SUBFACTORS:
        d = derived[sf]
        di = (direct or {}).get("sub_scores", {}).get(sf) if direct else None
        blended[sf] = (W_DIRECT * di + W_DERIVED * d) if di is not None else d

    subs_vals = [blended[sf] for sf in ERI_SUBFACTORS]
    sub_mean = sum(subs_vals) / len(subs_vals)
    score = max(40, min(200, round(100 + (sub_mean - 50) * 1.6)))
    percentile = _iq_percentile(score)

    thread_conf_pcts = [
        conf("identity_coherence"), conf("vulnerability_visibility"), conf("self_treatment"),
        conf("emotional_reach"), conf("trust_gradient"),
        conf("direct_speech"), conf("patience"), conf("forgiveness_depth"),
        conf("emotional_steadiness"),
    ]
    thread_mean_conf = round(sum(thread_conf_pcts) / len(thread_conf_pcts))
    if direct:
        mean_conf = round(W_DIRECT * direct["direct_conf_pct"] + W_DERIVED * thread_mean_conf)
    else:
        mean_conf = thread_mean_conf
    confidence = "high" if mean_conf >= 70 else ("moderate" if mean_conf >= 40 else "low")

    sub_factors = {}
    for sf in ERI_SUBFACTORS:
        sub_factors[sf] = {
            "score":         round(blended[sf]),
            "direct_score":  (direct or {}).get("sub_scores", {}).get(sf) if direct else None,
            "derived_score": round(derived[sf]),
        }

    baseline = (
        f"Four sub-factors \u2014 each a 60/40 blend of direct \u00a705 items and thread-derived signal. "
        f"Composite mapped onto an IQ-style 40-200 scale. Mean 100, SD 15. Direct item count: {direct['item_count']}."
        if direct else
        "Four sub-factors aggregated from 14 threads (no direct items in this submission). "
        "Composite mapped onto an IQ-style 40-200 scale. Mean 100, SD 15."
    )

    return {
        "score": score,
        "percentile": percentile,
        "confidence": confidence,
        "confidence_pct": mean_conf,
        "sub_factors": sub_factors,
        "caveats": "Self-reported \u2014 self-assessed emotional-relational capacity diverges from measured capacity (Dunning-Kruger effect is well documented in EI literature). Read this as calibrated self-perception, not validated ability. In hybrid mode, compare against the corpus EI Signals for a calibration check.",
        "baseline_definition": baseline,
    }


# ── Main ─────────────────────────────────────────────────

def recompute(doc: dict) -> dict:
    traits = doc.get("traits") or {}
    threads = traits.get("threads") or []
    raw_responses = traits.get("raw_responses") or []

    doc["mbti_translation"] = recompute_mbti(traits)
    pss = compute_pss(threads)
    if pss: doc["pss"] = pss
    eri = compute_eri(threads, raw_responses)
    if eri: doc["eri"] = eri
    return doc


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path("quiz-results.json")
    if not path.exists():
        print(f"recompute: {path} not found", file=sys.stderr)
        return 2
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc = recompute(doc)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")

    mt = doc.get("mbti_translation") or {}
    pss = doc.get("pss") or {}
    eri = doc.get("eri") or {}
    print(f"wrote {path}")
    print(f"  MBTI:  {mt.get('code','?')} ({mt.get('name','')}) \u00b7 conf {mt.get('confidence','?')} / {mt.get('confidence_pct','?')}")
    if mt.get("contexts"):
        i = mt["contexts"]["inner"]; o = mt["contexts"]["outer"]
        print(f"         inner {i['code']} / outer {o['code']}")
    print(f"  PSS:   {pss.get('score','?')} ({pss.get('band','?')}) \u00b7 pct {pss.get('percentile','?')}")
    print(f"  ERI:   {eri.get('score','?')} \u00b7 pct {eri.get('percentile','?')} \u00b7 conf {eri.get('confidence','?')}/{eri.get('confidence_pct','?')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
