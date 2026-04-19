#!/usr/bin/env python3
"""validate.py - Schema validator for subagent output JSONs.

Checks that `generated/abti-profile.json` and/or `generated/self-report-profile.json`
conform to the shape `render.py` expects. Runs before `merge.py` so drift
surfaces as a clear field-level error instead of a render-time crash.

Usage:
    python src/validate.py generated/abti-profile.json           # validate abti only
    python src/validate.py - generated/self-report-profile.json  # self-report only
    python src/validate.py generated/abti-profile.json generated/self-report-profile.json

Exit code 0 = valid, 1 = errors found. All errors are printed before exit.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


# ── Schema specifications ─────────────────────────────────────────────────
# Each required_fields tuple lists the exact keys render.py reads.
# Use these as the source of truth - if render.py changes, update here.

ABTI_SUBJECT_REQUIRED = (
    "name", "pronouns", "type_code", "type_name", "tagline",
    "sessions_analyzed", "messages_analyzed",
    "observation_span_days", "active_projects", "observation_period",
)

ABTI_TOP_REQUIRED = (
    "subject", "dimensions", "cognitive_stack", "strengths", "blind_spots",
    "under_stress", "at_work", "in_relationships", "core_beliefs",
    "signature_moments", "case_studies", "growth_pathway",
    "claude_md_recommendations", "environment_recommendations",
    "activity_fingerprint",
)

RECOMMENDATION_ITEM_KEYS = ("action", "reason", "evidence")
VALID_ACTIONS = ("add", "modify", "remove")
VALID_CLAUDE_MD_TARGETS = ("global", "project")
VALID_INTERVENTION_CATEGORIES = ("claude_md", "skill", "hook", "mcp_server", "subagent")
ENV_REC_CATEGORIES = ("skills", "hooks", "mcp_servers", "subagents")

COGNITIVE_STACK_POSITIONS = ("Dominant", "Auxiliary", "Tertiary", "Inferior")

UNDER_STRESS_KEYS = ("loop", "trigger", "expression")
AT_WORK_KEYS = ("strengths", "liabilities", "preferred_team", "decision_pattern")
IN_REL_KEYS = (
    "with_close_collaborators", "with_new_people", "conflict_style",
    "emotional_availability", "trust_acceleration",
)

CASE_STUDY_KEYS = (
    "title", "hook", "incident", "pattern",
    "contradiction", "evidence", "cost", "signal",
)

ACTIVITY_REQUIRED = (
    "peak_hours_utc", "hourly_activity", "message_length_distribution",
    "modal_length_chars", "median_length_chars", "mean_length_chars",
    "session_concentration_note",
)

AIQ_TOP_REQUIRED = ("score", "percentile", "baseline_definition", "dimensions", "narrative")
AIQ_DIMENSIONS = (
    "prompt_precision", "tool_leverage", "context_economy", "iteration_discipline",
    "meta_tooling", "pipeline_thinking", "failure_recovery", "stack_breadth",
)
AIQ_DIM_REQUIRED = ("score", "narrative", "evidence", "improvement")
AIQ_SCORE_MIN = 40
AIQ_SCORE_MAX = 200

EI_TOP_REQUIRED = ("baseline_definition", "dimensions", "narrative")
EI_DIMENSIONS = (
    "tone_regulation", "frustration_routing", "stress_markers",
    "credit_acknowledgment", "repair_behavior", "empathy_calibration",
)
EI_DIM_REQUIRED = ("score", "narrative", "evidence")
EI_SCORE_MIN = 0
EI_SCORE_MAX = 100


# ── Self-Report schema (Phase Z — threads replace HEXACO) ────────────────

SELF_REPORT_REQUIRED = (
    "tagline", "foundation", "traits", "attachment", "mbti_translation",
    "inferred_patterns", "origins", "weather", "pss", "eri",
    "portrait", "at_work", "contexts", "synthesis", "conclusion",
)
# Note: life_context and childhood_events are optional by design — the host
# layer treats empty lists as "nothing specific reads" rather than a failure.

ERI_SUBFACTORS = (
    "self_awareness", "emotional_attunement", "relational_navigation", "self_regulation",
)

# The 14 threads. Order matters — non-situational first, situational after.
THREAD_KEYS = (
    # Non-situational (6)
    "finishing_drive", "pattern_vision", "risk_stance",
    "emotional_steadiness", "emotional_reach", "self_treatment",
    # Situational (8)
    "trust_gradient", "direct_speech", "fair_play", "patience",
    "forgiveness_depth", "social_presence",
    "vulnerability_visibility", "identity_coherence",
)

THREAD_SITUATIONAL = (
    "trust_gradient", "direct_speech", "fair_play", "patience",
    "forgiveness_depth", "social_presence",
    "vulnerability_visibility", "identity_coherence",
)

# Human-readable names for each thread (render.py and agent output should match these)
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

CONFIDENCE_VALUES = ("low", "moderate", "high")

# Foundation enums (subset — prefer_not_to_say is accepted everywhere implicitly)
FOUNDATION_REQUIRED = (
    "age_band", "relationship_status", "relationship_history",
    "primary_domain", "close_friend_count", "introversion_self_estimate",
    "philosophical_orientation", "life_satisfaction",
)
FOUNDATION_AGE_BANDS = ("18-24", "25-34", "35-44", "45-54", "55-64", "65+", "prefer_not_to_say")
FOUNDATION_REL_STATUS = (
    "single", "dating", "committed_partnership", "married",
    "separated", "divorced", "widowed", "complicated", "prefer_not_to_say",
)
FOUNDATION_REL_HISTORY = (
    "none", "short_casual", "long_casual", "one_long_bond",
    "multiple_long_bonds", "prefer_not_to_say",
)
FOUNDATION_PRIMARY_DOMAIN = (
    "technical_creative", "creative_arts", "analytic",
    "interpersonal_service", "manual_trade", "mixed", "other", "prefer_not_to_say",
)
FOUNDATION_CLOSE_FRIENDS = ("0", "1-2", "3-5", "6-10", "10+", "prefer_not_to_say")
PHIL_ORIENTATION_KEYS = ("religious_spiritual", "purpose_driven")

# Formative context (F09–F14). Optional — submissions predating the schema
# extension may omit these; validator only enforces enum membership when the
# field IS present. `childhood_country` is free-text (any non-empty string).
FOUNDATION_BIRTH_ORDER = (
    "only", "oldest", "middle", "youngest", "twin", "blended", "prefer_not_to_say",
)
FOUNDATION_CULTURAL_BACKGROUND = (
    "east_asian", "south_asian", "se_asian", "middle_eastern", "african",
    "western_european", "eastern_european", "latin_american", "north_american",
    "caribbean", "pacific_islander", "indigenous", "mixed", "other",
    "prefer_not_to_say",
)
FOUNDATION_PARENTAL_PRESENCE = (
    "both_present", "one_present", "parents_working_helper",
    "intermittent", "absent", "parentified", "mixed", "prefer_not_to_say",
)
FOUNDATION_PARENTAL_STYLE = (
    "warm_authoritative", "strict_authoritarian", "permissive", "neglectful",
    "enmeshed", "volatile", "abusive", "mixed", "prefer_not_to_say",
)
FOUNDATION_CHILDHOOD_SES = (
    "poverty", "working_class", "lower_middle", "middle", "upper_middle",
    "wealthy", "fluctuating", "prefer_not_to_say",
)
INTROVERSION_KEYS = ("with_strangers", "with_close")

# Inferred patterns — 10 exact keys, order matters
INFERRED_PATTERN_KEYS = (
    "adhd_pattern", "autism_spectrum", "anxiety_pattern", "depressive_pattern",
    "narcissistic_pattern", "maladaptive_perfectionism", "rejection_sensitivity",
    "avoidant_coping", "machiavellian_pattern", "callousness_disinhibition",
)
INFERRED_PATTERN_NAMES = {
    "adhd_pattern":              "ADHD-pattern",
    "autism_spectrum":           "Autism-spectrum traits",
    "anxiety_pattern":           "Anxiety pattern",
    "depressive_pattern":        "Depressive pattern",
    "narcissistic_pattern":      "Narcissistic pattern",
    "maladaptive_perfectionism": "Maladaptive perfectionism",
    "rejection_sensitivity":     "Rejection sensitivity",
    "avoidant_coping":           "Avoidant coping pattern",
    "machiavellian_pattern":     "Machiavellian pattern",
    "callousness_disinhibition": "Callousness/disinhibition (Psychopathy)",
}
INFERRED_PATTERN_ITEM_REQUIRED = (
    "key", "name", "order", "score", "confidence", "confidence_pct",
    "signal_sources", "interpretation",
)

ATTACHMENT_STYLES = (
    "secure", "preoccupied-anxious", "dismissive-avoidant", "fearful",
)
ATTACHMENT_FRAMINGS = (
    "current_partner", "past_partners", "imagined", "careful",
)

MBTI_TRANSLATION_AXES = ("E/I", "S/N", "T/F", "J/P")


# ── Helpers ──────────────────────────────────────────────────────────────

class Errors:
    def __init__(self, source: str):
        self.source = source
        self.items: list[str] = []

    def add(self, path: str, msg: str) -> None:
        self.items.append(f"  {self.source}:{path} - {msg}")

    def __bool__(self) -> bool:
        return bool(self.items)


def _missing_keys(d: dict, required: tuple[str, ...]) -> list[str]:
    return [k for k in required if k not in d]


def _check_list_of_dicts(
    errs: Errors, items, path: str, required_keys: tuple[str, ...],
    min_len: int = 1, max_len: int | None = None,
) -> None:
    if not isinstance(items, list):
        errs.add(path, f"expected list, got {type(items).__name__}")
        return
    if len(items) < min_len:
        errs.add(path, f"expected at least {min_len} items, got {len(items)}")
    if max_len is not None and len(items) > max_len:
        errs.add(path, f"expected at most {max_len} items, got {len(items)}")
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errs.add(f"{path}[{i}]", f"expected dict, got {type(item).__name__}")
            continue
        missing = _missing_keys(item, required_keys)
        if missing:
            errs.add(f"{path}[{i}]", f"missing keys {missing}")


def _check_percentile(errs: Errors, value, path: str) -> None:
    if value is None:
        errs.add(path, "missing")
        return
    if not isinstance(value, (int, float)):
        errs.add(path, f"expected number, got {type(value).__name__}")
        return
    if not (0 <= value <= 100):
        errs.add(path, f"expected 0-100 percentile, got {value}")


def _check_enum(errs: Errors, value, enum: tuple[str, ...], path: str, required: bool = True) -> None:
    if value is None:
        if required:
            errs.add(path, "missing")
        return
    if value not in enum:
        errs.add(path, f"must be one of {list(enum)}, got {value!r}")


# ── ABTI validation ──────────────────────────────────────────────────────

def validate_abti(profile: dict, errs: Errors) -> None:
    # Top-level fields
    missing = _missing_keys(profile, ABTI_TOP_REQUIRED)
    for k in missing:
        errs.add(k, "missing (required top-level field)")

    # Subject block
    subject = profile.get("subject")
    if not isinstance(subject, dict):
        errs.add("subject", "missing or not a dict")
    else:
        for k in _missing_keys(subject, ABTI_SUBJECT_REQUIRED):
            errs.add(f"subject.{k}", "missing")
        # Reject common placeholder / default-username fallbacks. The subagent
        # should substitute the subject's actual first name, not a Unix user
        # directory name, the literal string "User", or an empty slot.
        name = subject.get("name") if isinstance(subject, dict) else None
        if name in ("", "User", None):
            errs.add("subject.name", "missing or placeholder — use the subject's first name")
        elif isinstance(name, str) and name.islower() and len(name) <= 12 and " " not in name:
            # Likely a handle/username (all-lowercase, short, no space). Warn but don't reject.
            errs.add("subject.name", f"'{name}' looks like a handle, not a person name — did you mean the user's first name?")

    # Dimensions - radar expects {name, value}
    dims = profile.get("dimensions")
    if isinstance(dims, list):
        if len(dims) != 6:
            errs.add("dimensions", f"expected exactly 6 items for radar, got {len(dims)}")
        for i, d in enumerate(dims):
            if not isinstance(d, dict):
                errs.add(f"dimensions[{i}]", f"expected dict, got {type(d).__name__}")
                continue
            if "name" not in d:
                errs.add(f"dimensions[{i}]", "missing 'name'")
            if "value" not in d:
                if "score" in d:
                    errs.add(f"dimensions[{i}]", "has 'score' but renderer expects 'value' - rename")
                else:
                    errs.add(f"dimensions[{i}]", "missing 'value' (0-100)")
    elif dims is not None:
        errs.add("dimensions", f"expected list, got {type(dims).__name__}")

    # Cognitive stack - {position, name, description}
    cs = profile.get("cognitive_stack")
    if isinstance(cs, list):
        if len(cs) != 4:
            errs.add("cognitive_stack", f"expected exactly 4 items, got {len(cs)}")
        seen_positions = []
        for i, c in enumerate(cs):
            if not isinstance(c, dict):
                errs.add(f"cognitive_stack[{i}]", f"expected dict, got {type(c).__name__}")
                continue
            for k in ("position", "name", "description"):
                if k not in c:
                    errs.add(f"cognitive_stack[{i}]", f"missing '{k}'")
            if "label" in c and "name" not in c:
                errs.add(f"cognitive_stack[{i}]", "has 'label' but renderer expects 'name'")
            if "one_liner" in c:
                errs.add(f"cognitive_stack[{i}]", "has 'one_liner' field - not read by renderer, remove or fold into description")
            if "position" in c:
                seen_positions.append(c["position"])
        if seen_positions and tuple(seen_positions) != COGNITIVE_STACK_POSITIONS:
            errs.add("cognitive_stack", f"positions should be {list(COGNITIVE_STACK_POSITIONS)}, got {seen_positions}")

    # Strengths / blind_spots - {title, body} (+ remediation on blind_spots)
    for fld, (lo, hi) in (("strengths", (6, 9)), ("blind_spots", (5, 8))):
        items = profile.get(fld)
        if isinstance(items, list):
            if not (lo <= len(items) <= hi):
                errs.add(fld, f"expected {lo}-{hi} items, got {len(items)}")
            for i, item in enumerate(items):
                if not isinstance(item, dict):
                    errs.add(f"{fld}[{i}]", f"expected dict, got {type(item).__name__}")
                    continue
                if "title" not in item:
                    errs.add(f"{fld}[{i}]", "missing 'title'")
                if "body" not in item:
                    if "detail" in item:
                        errs.add(f"{fld}[{i}]", "has 'detail' but renderer expects 'body' - rename")
                    else:
                        errs.add(f"{fld}[{i}]", "missing 'body'")
                # Remediation required on blind_spots only
                if fld == "blind_spots":
                    rem = item.get("remediation")
                    if rem is None:
                        errs.add(f"{fld}[{i}].remediation", "missing - every blind spot must carry a concrete behavioural intervention")
                    elif not isinstance(rem, str) or not rem.strip():
                        errs.add(f"{fld}[{i}].remediation", "expected non-empty string")
                    elif len(rem.split()) < 25:
                        errs.add(f"{fld}[{i}].remediation", f"too short ({len(rem.split())} words) - expected 60-120 words, a concrete behavioural move not a one-liner")
        elif items is not None:
            errs.add(fld, f"expected list, got {type(items).__name__}")

    # under_stress - {loop, trigger, expression}
    us = profile.get("under_stress")
    if not isinstance(us, dict):
        errs.add("under_stress", f"expected dict, got {type(us).__name__}")
    else:
        for k in _missing_keys(us, UNDER_STRESS_KEYS):
            errs.add(f"under_stress.{k}", "missing")

    # at_work - dict with 4 keys
    aw = profile.get("at_work")
    if not isinstance(aw, dict):
        errs.add("at_work", f"expected dict, got {type(aw).__name__} (ABTI behavioral version - see schema)")
    else:
        for k in _missing_keys(aw, AT_WORK_KEYS):
            errs.add(f"at_work.{k}", "missing")

    # in_relationships - dict with 5 keys
    ir = profile.get("in_relationships")
    if not isinstance(ir, dict):
        errs.add("in_relationships", f"expected dict, got {type(ir).__name__}")
    else:
        for k in _missing_keys(ir, IN_REL_KEYS):
            errs.add(f"in_relationships.{k}", "missing")

    # core_beliefs - [{principle, body}]
    cb = profile.get("core_beliefs")
    if isinstance(cb, list):
        if not (5 <= len(cb) <= 9):
            errs.add("core_beliefs", f"expected 5-9 items, got {len(cb)}")
        for i, item in enumerate(cb):
            if isinstance(item, str):
                errs.add(f"core_beliefs[{i}]", "is a string, renderer expects {principle, body} dict")
                continue
            if not isinstance(item, dict):
                errs.add(f"core_beliefs[{i}]", f"expected dict, got {type(item).__name__}")
                continue
            if "principle" not in item:
                errs.add(f"core_beliefs[{i}]", "missing 'principle'")
            if "body" not in item:
                errs.add(f"core_beliefs[{i}]", "missing 'body'")

    # signature_moments - [{quote, context}]
    sm = profile.get("signature_moments")
    if isinstance(sm, list):
        if not (5 <= len(sm) <= 10):
            errs.add("signature_moments", f"expected 5-10 items, got {len(sm)}")
        for i, item in enumerate(sm):
            if not isinstance(item, dict):
                errs.add(f"signature_moments[{i}]", f"expected dict, got {type(item).__name__}")
                continue
            if "quote" not in item:
                if "moment" in item:
                    errs.add(f"signature_moments[{i}]", "has 'moment' but renderer expects 'quote' - rename")
                else:
                    errs.add(f"signature_moments[{i}]", "missing 'quote'")
            if "context" not in item:
                if "why_it_matters" in item:
                    errs.add(f"signature_moments[{i}]", "has 'why_it_matters' but renderer expects 'context' - rename")
                else:
                    errs.add(f"signature_moments[{i}]", "missing 'context'")

    # case_studies - full structured shape
    cs_list = profile.get("case_studies")
    if isinstance(cs_list, list):
        if len(cs_list) != 3:
            errs.add("case_studies", f"expected exactly 3 items, got {len(cs_list)}")
        for i, item in enumerate(cs_list):
            if not isinstance(item, dict):
                errs.add(f"case_studies[{i}]", f"expected dict, got {type(item).__name__}")
                continue
            for k in _missing_keys(item, CASE_STUDY_KEYS):
                errs.add(f"case_studies[{i}].{k}", "missing")
            for legacy in ("context", "action", "obstacles", "outcome", "what_it_reveals", "verbatim_fragments"):
                if legacy in item:
                    errs.add(f"case_studies[{i}]", f"has legacy field '{legacy}' - see schema for current shape")

    # growth_pathway - [{title, body}]
    gp = profile.get("growth_pathway")
    if isinstance(gp, list):
        if len(gp) != 5:
            errs.add("growth_pathway", f"expected exactly 5 items, got {len(gp)}")
        for i, item in enumerate(gp):
            if not isinstance(item, dict):
                errs.add(f"growth_pathway[{i}]", f"expected dict, got {type(item).__name__}")
                continue
            if "title" not in item:
                if "area" in item:
                    errs.add(f"growth_pathway[{i}]", "has 'area' but renderer expects 'title' - rename")
                else:
                    errs.add(f"growth_pathway[{i}]", "missing 'title'")
            if "body" not in item:
                errs.add(f"growth_pathway[{i}]", "missing 'body'")

    # activity_fingerprint
    af = profile.get("activity_fingerprint")
    if not isinstance(af, dict):
        errs.add("activity_fingerprint", f"expected dict, got {type(af).__name__}")
    else:
        for k in _missing_keys(af, ACTIVITY_REQUIRED):
            if k == "hourly_activity" and "hourly_activity_utc" in af:
                errs.add("activity_fingerprint", "has 'hourly_activity_utc' but renderer expects 'hourly_activity' - rename")
            elif k == "peak_hours_utc":
                errs.add(f"activity_fingerprint.{k}", "missing (must be a human-readable string, not a list)")
            else:
                errs.add(f"activity_fingerprint.{k}", "missing")
        peak = af.get("peak_hours_utc")
        if isinstance(peak, list):
            errs.add("activity_fingerprint.peak_hours_utc", "is a list, renderer expects a string - join with commas")
        hr = af.get("hourly_activity")
        if hr is not None and not isinstance(hr, list):
            errs.add("activity_fingerprint.hourly_activity", f"expected list of 24 ints, got {type(hr).__name__}")
        elif isinstance(hr, list) and len(hr) != 24:
            errs.add("activity_fingerprint.hourly_activity", f"expected 24 ints, got {len(hr)}")
        mld = af.get("message_length_distribution")
        if mld is not None and not isinstance(mld, list):
            errs.add("activity_fingerprint.message_length_distribution", f"expected list of {{bucket, count, share}}, got {type(mld).__name__}")
        elif isinstance(mld, list):
            for i, item in enumerate(mld):
                if not isinstance(item, dict) or "bucket" not in item or "count" not in item:
                    errs.add(f"activity_fingerprint.message_length_distribution[{i}]", "expected {bucket, count, share}")
                    break
        if "platform_splits" in af and "platform_split" not in af:
            errs.add("activity_fingerprint", "has 'platform_splits' but renderer expects 'platform_split' (singular, nested shape)")

    # claude_md_recommendations
    cmr = profile.get("claude_md_recommendations")
    if cmr is not None:
        if not isinstance(cmr, dict):
            errs.add("claude_md_recommendations", f"expected dict, got {type(cmr).__name__}")
        else:
            if "summary" not in cmr:
                errs.add("claude_md_recommendations.summary", "missing")
            items = cmr.get("items")
            if not isinstance(items, list):
                errs.add("claude_md_recommendations.items", f"expected list, got {type(items).__name__}")
            else:
                if not (4 <= len(items) <= 12):
                    errs.add("claude_md_recommendations.items", f"expected 4-12 items, got {len(items)}")
                for i, item in enumerate(items):
                    if not isinstance(item, dict):
                        errs.add(f"claude_md_recommendations.items[{i}]", f"expected dict, got {type(item).__name__}")
                        continue
                    for k in ("action", "target", "current", "proposed", "reason", "evidence"):
                        if k not in item:
                            errs.add(f"claude_md_recommendations.items[{i}].{k}", "missing")
                    action = item.get("action")
                    if action and action not in VALID_ACTIONS:
                        errs.add(f"claude_md_recommendations.items[{i}].action", f"must be one of {VALID_ACTIONS}, got {action!r}")
                    target = item.get("target")
                    if target and target not in VALID_CLAUDE_MD_TARGETS:
                        errs.add(f"claude_md_recommendations.items[{i}].target", f"must be one of {VALID_CLAUDE_MD_TARGETS}, got {target!r}")
                    if action == "add" and item.get("current"):
                        errs.add(f"claude_md_recommendations.items[{i}].current", "action=add should have empty current (there's nothing to replace)")
                    if action == "remove" and item.get("proposed"):
                        errs.add(f"claude_md_recommendations.items[{i}].proposed", "action=remove should have empty proposed (you're deleting, not proposing new text)")
                    if action in ("add", "modify") and not item.get("proposed"):
                        errs.add(f"claude_md_recommendations.items[{i}].proposed", f"action={action} requires non-empty proposed text")
                    if action in ("modify", "remove") and not item.get("current"):
                        errs.add(f"claude_md_recommendations.items[{i}].current", f"action={action} requires the verbatim current text being modified/removed")
            rewrites = cmr.get("rewrites")
            if rewrites is not None:
                if not isinstance(rewrites, dict):
                    errs.add("claude_md_recommendations.rewrites", f"expected dict, got {type(rewrites).__name__}")
                else:
                    allowed = {"global", "project"}
                    for key in rewrites:
                        if key not in allowed:
                            errs.add(f"claude_md_recommendations.rewrites.{key}", f"unexpected key; allowed: {sorted(allowed)}")
                    for key in ("global", "project"):
                        if key in rewrites and not isinstance(rewrites[key], str):
                            errs.add(f"claude_md_recommendations.rewrites.{key}", f"expected string, got {type(rewrites[key]).__name__}")
                    if isinstance(items, list):
                        targets_seen = {it.get("target") for it in items if isinstance(it, dict)}
                        for key in ("global", "project"):
                            if key in targets_seen and key not in rewrites:
                                errs.add(f"claude_md_recommendations.rewrites.{key}", f"missing - items[] contains {key}-targeted edits but no {key} rewrite was produced")

    # environment_recommendations
    env = profile.get("environment_recommendations")
    if env is not None:
        if not isinstance(env, dict):
            errs.add("environment_recommendations", f"expected dict, got {type(env).__name__}")
        else:
            if "summary" not in env:
                errs.add("environment_recommendations.summary", "missing")
            for cat in ENV_REC_CATEGORIES:
                arr = env.get(cat)
                if arr is None:
                    errs.add(f"environment_recommendations.{cat}", "missing (use empty list [] if no recommendations for this category)")
                    continue
                if not isinstance(arr, list):
                    errs.add(f"environment_recommendations.{cat}", f"expected list, got {type(arr).__name__}")
                    continue
                for i, item in enumerate(arr):
                    if not isinstance(item, dict):
                        errs.add(f"environment_recommendations.{cat}[{i}]", f"expected dict, got {type(item).__name__}")
                        continue
                    for k in ("action", "name", "proposal", "reason", "evidence"):
                        if k not in item:
                            errs.add(f"environment_recommendations.{cat}[{i}].{k}", "missing")
                    action = item.get("action")
                    if action and action not in VALID_ACTIONS:
                        errs.add(f"environment_recommendations.{cat}[{i}].action", f"must be one of {VALID_ACTIONS}, got {action!r}")
                    # significance is optional (older profiles may lack it) but
                    # enforced on enum membership when present.
                    sig = item.get("significance")
                    if sig is not None:
                        if not isinstance(sig, str) or sig.lower() not in CONFIDENCE_VALUES:
                            errs.add(
                                f"environment_recommendations.{cat}[{i}].significance",
                                f"expected 'low' | 'moderate' | 'high', got {sig!r}",
                            )
                    sig_pct = item.get("significance_pct")
                    if sig_pct is not None:
                        if not isinstance(sig_pct, (int, float)):
                            errs.add(
                                f"environment_recommendations.{cat}[{i}].significance_pct",
                                f"expected number, got {type(sig_pct).__name__}",
                            )
                        elif not (0 <= sig_pct <= 100):
                            errs.add(
                                f"environment_recommendations.{cat}[{i}].significance_pct",
                                f"expected 0-100, got {sig_pct}",
                            )


def validate_aiq(profile: dict, errs: Errors) -> None:
    aiq = profile.get("aiq")
    if aiq is None:
        errs.add("aiq", "missing — required for logs and hybrid modes (see skill.md 'AI Usability IQ' section)")
        return
    if not isinstance(aiq, dict):
        errs.add("aiq", f"expected dict, got {type(aiq).__name__}")
        return

    for k in _missing_keys(aiq, AIQ_TOP_REQUIRED):
        errs.add(f"aiq.{k}", "missing")

    score = aiq.get("score")
    if score is not None:
        if not isinstance(score, (int, float)):
            errs.add("aiq.score", f"expected number, got {type(score).__name__}")
        elif not (AIQ_SCORE_MIN <= score <= AIQ_SCORE_MAX):
            errs.add("aiq.score", f"expected {AIQ_SCORE_MIN}-{AIQ_SCORE_MAX}, got {score}")

    pct = aiq.get("percentile")
    if pct is not None:
        if not isinstance(pct, (int, float)):
            errs.add("aiq.percentile", f"expected number, got {type(pct).__name__}")
        elif not (1 <= pct <= 99):
            errs.add("aiq.percentile", f"expected 1-99, got {pct}")

    baseline = aiq.get("baseline_definition")
    if baseline is not None and (not isinstance(baseline, str) or not baseline.strip()):
        errs.add("aiq.baseline_definition", "expected non-empty string")

    narrative = aiq.get("narrative")
    if narrative is not None and (not isinstance(narrative, str) or not narrative.strip()):
        errs.add("aiq.narrative", "expected non-empty string")

    dims = aiq.get("dimensions")
    if dims is None:
        return
    if not isinstance(dims, dict):
        errs.add("aiq.dimensions", f"expected dict, got {type(dims).__name__}")
        return

    missing_dims = [d for d in AIQ_DIMENSIONS if d not in dims]
    if missing_dims:
        errs.add("aiq.dimensions", f"missing dimensions {missing_dims}")
    extra_dims = [k for k in dims if k not in AIQ_DIMENSIONS]
    if extra_dims:
        errs.add("aiq.dimensions", f"unexpected dimension keys {extra_dims} — allowed: {list(AIQ_DIMENSIONS)}")

    for dim_key in AIQ_DIMENSIONS:
        dim = dims.get(dim_key)
        if dim is None:
            continue
        if not isinstance(dim, dict):
            errs.add(f"aiq.dimensions.{dim_key}", f"expected dict, got {type(dim).__name__}")
            continue
        for req in AIQ_DIM_REQUIRED:
            if req not in dim:
                errs.add(f"aiq.dimensions.{dim_key}.{req}", "missing")
        dim_score = dim.get("score")
        if dim_score is not None:
            if not isinstance(dim_score, (int, float)):
                errs.add(f"aiq.dimensions.{dim_key}.score", f"expected number, got {type(dim_score).__name__}")
            elif not (AIQ_SCORE_MIN <= dim_score <= AIQ_SCORE_MAX):
                errs.add(f"aiq.dimensions.{dim_key}.score", f"expected {AIQ_SCORE_MIN}-{AIQ_SCORE_MAX}, got {dim_score}")
        dim_narr = dim.get("narrative")
        if dim_narr is not None and (not isinstance(dim_narr, str) or not dim_narr.strip()):
            errs.add(f"aiq.dimensions.{dim_key}.narrative", "expected non-empty string")
        evidence = dim.get("evidence")
        if evidence is not None:
            if not isinstance(evidence, list):
                errs.add(f"aiq.dimensions.{dim_key}.evidence", f"expected list, got {type(evidence).__name__}")
            elif len(evidence) < 2:
                errs.add(f"aiq.dimensions.{dim_key}.evidence", f"expected at least 2 items, got {len(evidence)}")
            else:
                for i, ev in enumerate(evidence):
                    if not isinstance(ev, str) or not ev.strip():
                        errs.add(f"aiq.dimensions.{dim_key}.evidence[{i}]", "expected non-empty string")
        improvement = dim.get("improvement")
        if improvement is not None:
            if not isinstance(improvement, str) or not improvement.strip():
                errs.add(f"aiq.dimensions.{dim_key}.improvement", "expected non-empty string")
            elif len(improvement.split()) < 40:
                errs.add(
                    f"aiq.dimensions.{dim_key}.improvement",
                    f"too short ({len(improvement.split())} words) — expected 60-120 words naming the specific cap + a concrete behavioural move",
                )


def validate_ei_signals(profile: dict, errs: Errors) -> None:
    ei = profile.get("ei_signals")
    if ei is None:
        errs.add("ei_signals", "missing — required for logs and hybrid modes (see skill.md 'Corpus EI Signals' section)")
        return
    if not isinstance(ei, dict):
        errs.add("ei_signals", f"expected dict, got {type(ei).__name__}")
        return

    for k in _missing_keys(ei, EI_TOP_REQUIRED):
        errs.add(f"ei_signals.{k}", "missing")

    baseline = ei.get("baseline_definition")
    if baseline is not None and (not isinstance(baseline, str) or not baseline.strip()):
        errs.add("ei_signals.baseline_definition", "expected non-empty string")

    narrative = ei.get("narrative")
    if narrative is not None and (not isinstance(narrative, str) or not narrative.strip()):
        errs.add("ei_signals.narrative", "expected non-empty string")

    dims = ei.get("dimensions")
    if dims is None:
        return
    if not isinstance(dims, dict):
        errs.add("ei_signals.dimensions", f"expected dict, got {type(dims).__name__}")
        return

    missing_dims = [d for d in EI_DIMENSIONS if d not in dims]
    if missing_dims:
        errs.add("ei_signals.dimensions", f"missing dimensions {missing_dims}")
    extra_dims = [k for k in dims if k not in EI_DIMENSIONS]
    if extra_dims:
        errs.add("ei_signals.dimensions", f"unexpected dimension keys {extra_dims} — allowed: {list(EI_DIMENSIONS)}")

    for dim_key in EI_DIMENSIONS:
        dim = dims.get(dim_key)
        if dim is None:
            continue
        if not isinstance(dim, dict):
            errs.add(f"ei_signals.dimensions.{dim_key}", f"expected dict, got {type(dim).__name__}")
            continue
        for req in EI_DIM_REQUIRED:
            if req not in dim:
                errs.add(f"ei_signals.dimensions.{dim_key}.{req}", "missing")
        dim_score = dim.get("score")
        if dim_score is not None:
            if not isinstance(dim_score, (int, float)):
                errs.add(f"ei_signals.dimensions.{dim_key}.score", f"expected number, got {type(dim_score).__name__}")
            elif not (EI_SCORE_MIN <= dim_score <= EI_SCORE_MAX):
                errs.add(f"ei_signals.dimensions.{dim_key}.score", f"expected {EI_SCORE_MIN}-{EI_SCORE_MAX}, got {dim_score}")
        dim_narr = dim.get("narrative")
        if dim_narr is not None and (not isinstance(dim_narr, str) or not dim_narr.strip()):
            errs.add(f"ei_signals.dimensions.{dim_key}.narrative", "expected non-empty string")
        evidence = dim.get("evidence")
        if evidence is not None:
            if not isinstance(evidence, list):
                errs.add(f"ei_signals.dimensions.{dim_key}.evidence", f"expected list, got {type(evidence).__name__}")
            elif len(evidence) < 2:
                errs.add(f"ei_signals.dimensions.{dim_key}.evidence", f"expected at least 2 items, got {len(evidence)}")
            else:
                for i, ev in enumerate(evidence):
                    if not isinstance(ev, str) or not ev.strip():
                        errs.add(f"ei_signals.dimensions.{dim_key}.evidence[{i}]", "expected non-empty string")


def validate_priority_interventions(items, errs: Errors, path_prefix: str = "priority_interventions") -> None:
    if not isinstance(items, list):
        errs.add(path_prefix, f"expected list, got {type(items).__name__}")
        return
    if not (2 <= len(items) <= 7):
        errs.add(path_prefix, f"expected 2-7 items, got {len(items)}")
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errs.add(f"{path_prefix}[{i}]", f"expected dict, got {type(item).__name__}")
            continue
        for k in ("title", "what_to_change", "why_it_fits", "source_category", "projected_impact"):
            if k not in item:
                errs.add(f"{path_prefix}[{i}].{k}", "missing")
        cat = item.get("source_category")
        if cat and cat not in VALID_INTERVENTION_CATEGORIES:
            errs.add(f"{path_prefix}[{i}].source_category", f"must be one of {VALID_INTERVENTION_CATEGORIES}, got {cat!r}")


# ── Self-Report validation (threads + attachment + inferred_patterns + origins + weather) ──

def validate_foundation(foundation, errs: Errors) -> None:
    if foundation is None:
        errs.add("self_report.foundation", "missing")
        return
    if not isinstance(foundation, dict):
        errs.add("self_report.foundation", f"expected dict, got {type(foundation).__name__}")
        return
    for k in _missing_keys(foundation, FOUNDATION_REQUIRED):
        errs.add(f"self_report.foundation.{k}", "missing")

    _check_enum(errs, foundation.get("age_band"), FOUNDATION_AGE_BANDS, "self_report.foundation.age_band")
    _check_enum(errs, foundation.get("relationship_status"), FOUNDATION_REL_STATUS, "self_report.foundation.relationship_status")
    _check_enum(errs, foundation.get("relationship_history"), FOUNDATION_REL_HISTORY, "self_report.foundation.relationship_history")
    _check_enum(errs, foundation.get("primary_domain"), FOUNDATION_PRIMARY_DOMAIN, "self_report.foundation.primary_domain")
    _check_enum(errs, foundation.get("close_friend_count"), FOUNDATION_CLOSE_FRIENDS, "self_report.foundation.close_friend_count")

    intro = foundation.get("introversion_self_estimate")
    if intro is not None:
        if not isinstance(intro, dict):
            errs.add("self_report.foundation.introversion_self_estimate", f"expected dict, got {type(intro).__name__}")
        else:
            for k in INTROVERSION_KEYS:
                v = intro.get(k)
                if v is not None and (not isinstance(v, (int, float)) or not (0 <= v <= 100)):
                    errs.add(f"self_report.foundation.introversion_self_estimate.{k}", f"expected 0-100 number, got {v!r}")

    life_sat = foundation.get("life_satisfaction")
    if life_sat is not None:
        if not isinstance(life_sat, (int, float)) or not (0 <= life_sat <= 100):
            errs.add("self_report.foundation.life_satisfaction", f"expected 0-100 number, got {life_sat!r}")

    phil = foundation.get("philosophical_orientation")
    if phil is not None:
        if not isinstance(phil, dict):
            errs.add("self_report.foundation.philosophical_orientation", f"expected dict, got {type(phil).__name__}")
        else:
            for k in PHIL_ORIENTATION_KEYS:
                v = phil.get(k)
                if v is not None and (not isinstance(v, (int, float)) or not (0 <= v <= 100)):
                    errs.add(f"self_report.foundation.philosophical_orientation.{k}", f"expected 0-100 number, got {v!r}")

    # Formative context fields are optional (older submissions omit them).
    # Only enum-check when present.
    if "birth_order" in foundation and foundation["birth_order"] is not None:
        _check_enum(errs, foundation["birth_order"], FOUNDATION_BIRTH_ORDER, "self_report.foundation.birth_order")
    if "cultural_background" in foundation and foundation["cultural_background"] is not None:
        _check_enum(errs, foundation["cultural_background"], FOUNDATION_CULTURAL_BACKGROUND, "self_report.foundation.cultural_background")
    if "childhood_country" in foundation and foundation["childhood_country"] is not None:
        v = foundation["childhood_country"]
        if not isinstance(v, str) or not v.strip():
            errs.add("self_report.foundation.childhood_country", f"expected non-empty string, got {v!r}")
    if "parental_presence" in foundation and foundation["parental_presence"] is not None:
        _check_enum(errs, foundation["parental_presence"], FOUNDATION_PARENTAL_PRESENCE, "self_report.foundation.parental_presence")
    if "parental_style_quality" in foundation and foundation["parental_style_quality"] is not None:
        _check_enum(errs, foundation["parental_style_quality"], FOUNDATION_PARENTAL_STYLE, "self_report.foundation.parental_style_quality")
    if "childhood_ses" in foundation and foundation["childhood_ses"] is not None:
        _check_enum(errs, foundation["childhood_ses"], FOUNDATION_CHILDHOOD_SES, "self_report.foundation.childhood_ses")


SIGNATURE_SHAPE_VALUES = ("center", "consistent", "split", "asymmetric")


def _check_read(errs: Errors, read, path: str) -> None:
    """Validate one {score, confidence, confidence_pct} read object."""
    if read is None:
        errs.add(path, "missing")
        return
    if not isinstance(read, dict):
        errs.add(path, f"expected dict, got {type(read).__name__}")
        return
    for k in ("score", "confidence", "confidence_pct"):
        if k not in read:
            errs.add(f"{path}.{k}", "missing")
    _check_percentile(errs, read.get("score"), f"{path}.score")
    _check_enum(errs, read.get("confidence"), CONFIDENCE_VALUES, f"{path}.confidence")
    _check_percentile(errs, read.get("confidence_pct"), f"{path}.confidence_pct")


def validate_traits(traits, errs: Errors) -> None:
    if traits is None:
        errs.add("self_report.traits", "missing")
        return
    if not isinstance(traits, dict):
        errs.add("self_report.traits", f"expected dict, got {type(traits).__name__}")
        return

    threads = traits.get("threads")
    if threads is None:
        errs.add("self_report.traits.threads", "missing")
    elif not isinstance(threads, list):
        errs.add("self_report.traits.threads", f"expected list, got {type(threads).__name__}")
    else:
        if len(threads) != 14:
            errs.add("self_report.traits.threads", f"expected exactly 14 threads, got {len(threads)}")
        seen_keys = set()
        for i, t in enumerate(threads):
            if not isinstance(t, dict):
                errs.add(f"self_report.traits.threads[{i}]", f"expected dict, got {type(t).__name__}")
                continue
            for k in ("key", "name", "situational", "signature_shape", "spread", "reads", "body"):
                if k not in t:
                    errs.add(f"self_report.traits.threads[{i}].{k}", "missing")
            # Reject legacy top-level fields so drift surfaces
            for legacy in ("score", "confidence", "confidence_pct", "contexts", "situational_spread"):
                if legacy in t:
                    errs.add(
                        f"self_report.traits.threads[{i}].{legacy}",
                        f"legacy field — retired. Score/confidence moved to reads.{{inner,outer,combined}}; use `signature_shape` + `spread`.",
                    )
            key = t.get("key")
            if key:
                if key not in THREAD_KEYS:
                    errs.add(f"self_report.traits.threads[{i}].key", f"unknown thread key {key!r}; must be one of {list(THREAD_KEYS)}")
                else:
                    seen_keys.add(key)

            # Validate reads.{inner,outer,combined}
            reads = t.get("reads")
            if reads is None:
                errs.add(f"self_report.traits.threads[{i}].reads", "missing — threads now carry reads.{inner,outer,combined}")
            elif not isinstance(reads, dict):
                errs.add(f"self_report.traits.threads[{i}].reads", f"expected dict, got {type(reads).__name__}")
            else:
                for slot in ("inner", "outer", "combined"):
                    _check_read(errs, reads.get(slot), f"self_report.traits.threads[{i}].reads.{slot}")

            situational = t.get("situational")
            signature_shape = t.get("signature_shape")
            spread = t.get("spread")

            if situational is True:
                if key and key not in THREAD_SITUATIONAL:
                    errs.add(f"self_report.traits.threads[{i}].situational", f"thread {key} is non-situational but situational=true")
                if signature_shape is None:
                    errs.add(f"self_report.traits.threads[{i}].signature_shape", "missing — situational threads must have a signature_shape")
                else:
                    _check_enum(errs, signature_shape, SIGNATURE_SHAPE_VALUES, f"self_report.traits.threads[{i}].signature_shape")
                if spread is None:
                    errs.add(f"self_report.traits.threads[{i}].spread", "missing — situational threads must have spread")
                elif not isinstance(spread, (int, float)) or not (0 <= spread <= 100):
                    errs.add(f"self_report.traits.threads[{i}].spread", f"expected 0-100 number, got {spread!r}")
            elif situational is False:
                if key and key in THREAD_SITUATIONAL:
                    errs.add(f"self_report.traits.threads[{i}].situational", f"thread {key} is situational but situational=false")
                if signature_shape is not None:
                    errs.add(f"self_report.traits.threads[{i}].signature_shape", f"non-situational threads must have signature_shape: null, got {signature_shape!r}")
                if spread is not None:
                    errs.add(f"self_report.traits.threads[{i}].spread", f"non-situational threads must have spread: null, got {spread!r}")
                # Enforce triplication for non-situational threads (all three reads must match)
                if isinstance(reads, dict):
                    inner = reads.get("inner", {}).get("score") if isinstance(reads.get("inner"), dict) else None
                    outer = reads.get("outer", {}).get("score") if isinstance(reads.get("outer"), dict) else None
                    combined = reads.get("combined", {}).get("score") if isinstance(reads.get("combined"), dict) else None
                    if inner is not None and outer is not None and combined is not None:
                        if not (inner == outer == combined):
                            errs.add(
                                f"self_report.traits.threads[{i}].reads",
                                f"non-situational threads must have identical score in all three reads (got inner={inner}, outer={outer}, combined={combined})",
                            )

            body = t.get("body")
            if body is not None:
                if not isinstance(body, str) or not body.strip():
                    errs.add(f"self_report.traits.threads[{i}].body", "expected non-empty string")
                elif len(body.split()) < 25:
                    errs.add(f"self_report.traits.threads[{i}].body", f"too short ({len(body.split())} words) - expected 60-120 words")
        missing_keys = [k for k in THREAD_KEYS if k not in seen_keys]
        if missing_keys:
            errs.add("self_report.traits.threads", f"missing required thread keys: {missing_keys}")

    narr = traits.get("narrative")
    if isinstance(narr, list):
        if not (2 <= len(narr) <= 4):
            errs.add("self_report.traits.narrative", f"expected 2-4 paragraphs, got {len(narr)}")
    elif narr is not None:
        errs.add("self_report.traits.narrative", f"expected list, got {type(narr).__name__}")

    _check_list_of_dicts(errs, traits.get("strengths"), "self_report.traits.strengths", ("title", "body"), min_len=3, max_len=7)
    _check_list_of_dicts(
        errs, traits.get("shadows"), "self_report.traits.shadows",
        ("title", "body", "remediation"), min_len=2, max_len=6,
    )
    shadows = traits.get("shadows")
    if isinstance(shadows, list):
        for i, item in enumerate(shadows):
            if isinstance(item, dict):
                rem = item.get("remediation")
                if rem is not None and isinstance(rem, str):
                    wc = len(rem.split())
                    if rem.strip() and wc < 25:
                        errs.add(
                            f"self_report.traits.shadows[{i}].remediation",
                            f"too short ({wc} words) - expected 60-120 words",
                        )
    _check_list_of_dicts(errs, traits.get("quiz_signals"), "self_report.traits.quiz_signals", ("quote", "context"), min_len=3, max_len=6)


def validate_inferred_patterns(inferred, errs: Errors) -> None:
    if inferred is None:
        errs.add("self_report.inferred_patterns", "missing")
        return
    if not isinstance(inferred, dict):
        errs.add("self_report.inferred_patterns", f"expected dict, got {type(inferred).__name__}")
        return
    for k in ("summary", "baseline_note", "patterns"):
        if k not in inferred:
            errs.add(f"self_report.inferred_patterns.{k}", "missing")

    patterns = inferred.get("patterns")
    if patterns is None:
        return
    if not isinstance(patterns, list):
        errs.add("self_report.inferred_patterns.patterns", f"expected list, got {type(patterns).__name__}")
        return
    if len(patterns) != 10:
        errs.add("self_report.inferred_patterns.patterns", f"expected exactly 10 patterns, got {len(patterns)}")
    seen_keys = set()
    for i, p in enumerate(patterns):
        if not isinstance(p, dict):
            errs.add(f"self_report.inferred_patterns.patterns[{i}]", f"expected dict, got {type(p).__name__}")
            continue
        for k in INFERRED_PATTERN_ITEM_REQUIRED:
            if k not in p:
                errs.add(f"self_report.inferred_patterns.patterns[{i}].{k}", "missing")
        key = p.get("key")
        if key:
            if key not in INFERRED_PATTERN_KEYS:
                errs.add(f"self_report.inferred_patterns.patterns[{i}].key", f"unknown pattern key {key!r}; must be one of {list(INFERRED_PATTERN_KEYS)}")
            else:
                seen_keys.add(key)
        _check_percentile(errs, p.get("score"), f"self_report.inferred_patterns.patterns[{i}].score")
        _check_enum(errs, p.get("confidence"), CONFIDENCE_VALUES, f"self_report.inferred_patterns.patterns[{i}].confidence")
        _check_percentile(errs, p.get("confidence_pct"), f"self_report.inferred_patterns.patterns[{i}].confidence_pct")
        order = p.get("order")
        if order is not None and (not isinstance(order, int) or not (1 <= order <= 10)):
            errs.add(f"self_report.inferred_patterns.patterns[{i}].order", f"expected int 1-10, got {order!r}")
        sources = p.get("signal_sources")
        if sources is not None and not isinstance(sources, list):
            errs.add(f"self_report.inferred_patterns.patterns[{i}].signal_sources", f"expected list, got {type(sources).__name__}")
        interp = p.get("interpretation")
        if interp is not None:
            if not isinstance(interp, str) or not interp.strip():
                errs.add(f"self_report.inferred_patterns.patterns[{i}].interpretation", "expected non-empty string")
            elif len(interp.split()) < 50:
                errs.add(f"self_report.inferred_patterns.patterns[{i}].interpretation", f"too short ({len(interp.split())} words) - expected 120-180 words")
    missing_keys = [k for k in INFERRED_PATTERN_KEYS if k not in seen_keys]
    if missing_keys:
        errs.add("self_report.inferred_patterns.patterns", f"missing required pattern keys: {missing_keys}")


def validate_origins(origins, errs: Errors) -> None:
    if origins is None:
        return  # optional
    if not isinstance(origins, list):
        errs.add("self_report.origins", f"expected list, got {type(origins).__name__}")
        return
    if not (2 <= len(origins) <= 4):
        errs.add("self_report.origins", f"expected 2-4 items, got {len(origins)}")
    for i, item in enumerate(origins):
        if not isinstance(item, dict):
            errs.add(f"self_report.origins[{i}]", f"expected dict, got {type(item).__name__}")
            continue
        for k in ("pattern", "primary", "grounding"):
            if k not in item:
                errs.add(f"self_report.origins[{i}].{k}", "missing")

        primary = item.get("primary")
        if primary is not None:
            if not isinstance(primary, dict):
                errs.add(f"self_report.origins[{i}].primary", f"expected dict, got {type(primary).__name__}")
            else:
                hyp = primary.get("hypothesis")
                if hyp is None:
                    errs.add(f"self_report.origins[{i}].primary.hypothesis", "missing")
                elif not isinstance(hyp, str) or not hyp.strip():
                    errs.add(f"self_report.origins[{i}].primary.hypothesis", "expected non-empty string")
                elif len(hyp.split()) < 60:
                    errs.add(
                        f"self_report.origins[{i}].primary.hypothesis",
                        f"too short ({len(hyp.split())} words) - expected 120-180 words of developmental reading",
                    )
                _check_enum(errs, primary.get("confidence"), CONFIDENCE_VALUES, f"self_report.origins[{i}].primary.confidence")

        alts = item.get("alternatives", [])
        if alts is not None:
            if not isinstance(alts, list):
                errs.add(f"self_report.origins[{i}].alternatives", f"expected list, got {type(alts).__name__}")
            else:
                if len(alts) > 2:
                    errs.add(f"self_report.origins[{i}].alternatives", f"expected 0-2 items, got {len(alts)}")
                for j, alt in enumerate(alts):
                    if not isinstance(alt, dict):
                        errs.add(f"self_report.origins[{i}].alternatives[{j}]", f"expected dict, got {type(alt).__name__}")
                        continue
                    ahyp = alt.get("hypothesis")
                    if ahyp is None or not isinstance(ahyp, str) or not ahyp.strip():
                        errs.add(f"self_report.origins[{i}].alternatives[{j}].hypothesis", "missing or empty")
                    elif len(ahyp.split()) < 40:
                        errs.add(
                            f"self_report.origins[{i}].alternatives[{j}].hypothesis",
                            f"too short ({len(ahyp.split())} words) - expected 60-120 words",
                        )
                    _check_enum(errs, alt.get("confidence"), CONFIDENCE_VALUES, f"self_report.origins[{i}].alternatives[{j}].confidence")

        grounding = item.get("grounding")
        if grounding is not None and (not isinstance(grounding, str) or not grounding.strip()):
            errs.add(f"self_report.origins[{i}].grounding", "expected non-empty string")


def validate_weather(weather, errs: Errors) -> None:
    if weather is None:
        return  # optional
    if not isinstance(weather, list):
        errs.add("self_report.weather", f"expected list, got {type(weather).__name__}")
        return
    if not (2 <= len(weather) <= 4):
        errs.add("self_report.weather", f"expected 2-4 items, got {len(weather)}")
    for i, item in enumerate(weather):
        if not isinstance(item, dict):
            errs.add(f"self_report.weather[{i}]", f"expected dict, got {type(item).__name__}")
            continue
        for k in ("state", "description", "familiarity", "familiarity_pct"):
            if k not in item:
                errs.add(f"self_report.weather[{i}].{k}", "missing")
        state = item.get("state")
        if state is not None and (not isinstance(state, str) or not state.strip()):
            errs.add(f"self_report.weather[{i}].state", "expected non-empty string")
        desc = item.get("description")
        if desc is not None:
            if not isinstance(desc, str) or not desc.strip():
                errs.add(f"self_report.weather[{i}].description", "expected non-empty string")
            elif len(desc.split()) < 60:
                errs.add(f"self_report.weather[{i}].description", f"too short ({len(desc.split())} words) - expected 120-180 words")
        _check_enum(errs, item.get("familiarity"), CONFIDENCE_VALUES, f"self_report.weather[{i}].familiarity")
        _check_percentile(errs, item.get("familiarity_pct"), f"self_report.weather[{i}].familiarity_pct")


def validate_conjecture(items, errs: Errors, path_prefix: str = "self_report.conjecture") -> None:
    """Optional shape check for the §Conjecture bold-speculation zone.

    Deliberately loose: don't over-enforce, the section is bold by design. But do
    enforce the structural rules — 5 fields present, confidence capped at moderate
    (high is banned), confidence_pct in 15-55 range, reasoning >= 120 chars.
    """
    if items is None:
        return  # optional
    if not isinstance(items, list):
        errs.add(path_prefix, f"expected list, got {type(items).__name__}")
        return
    if not (3 <= len(items) <= 5):
        errs.add(path_prefix, f"expected 3-5 items, got {len(items)} — play-it-safe is the failure mode; populate at least 3")
    for i, item in enumerate(items):
        base = f"{path_prefix}[{i}]"
        if not isinstance(item, dict):
            errs.add(base, f"expected dict, got {type(item).__name__}")
            continue
        for k in ("claim", "reasoning", "confidence", "confidence_pct", "signal_sources", "falsifier"):
            if k not in item:
                errs.add(f"{base}.{k}", "missing")
        claim = item.get("claim")
        if claim is not None and (not isinstance(claim, str) or not claim.strip()):
            errs.add(f"{base}.claim", "expected non-empty string")
        reasoning = item.get("reasoning")
        if reasoning is not None:
            if not isinstance(reasoning, str) or not reasoning.strip():
                errs.add(f"{base}.reasoning", "expected non-empty string")
            elif len(reasoning) < 120:
                errs.add(f"{base}.reasoning", f"too short ({len(reasoning)} chars) — expected 150-250 words of interpretive prose")
        conf = item.get("confidence")
        if conf is not None:
            # HIGH is banned for Conjecture — this is the structural rule.
            if not isinstance(conf, str) or conf.lower() not in ("low", "moderate"):
                errs.add(f"{base}.confidence", f"expected 'low' or 'moderate' — 'high' is banned in Conjecture, got {conf!r}")
        conf_pct = item.get("confidence_pct")
        if conf_pct is not None:
            if not isinstance(conf_pct, (int, float)):
                errs.add(f"{base}.confidence_pct", f"expected number, got {type(conf_pct).__name__}")
            elif not (15 <= conf_pct <= 55):
                errs.add(f"{base}.confidence_pct", f"expected 15-55 (Conjecture caps below high-confidence territory), got {conf_pct}")
        falsifier = item.get("falsifier")
        if falsifier is not None and (not isinstance(falsifier, str) or not falsifier.strip()):
            errs.add(f"{base}.falsifier", "expected non-empty string — falsifier is mandatory discipline for this section")
        signals = item.get("signal_sources")
        if signals is not None and not isinstance(signals, list):
            errs.add(f"{base}.signal_sources", f"expected list, got {type(signals).__name__}")


def validate_attachment(att, errs: Errors) -> None:
    if att is None:
        return  # upstream missing-key error already surfaced
    if not isinstance(att, dict):
        errs.add("self_report.attachment", f"expected dict, got {type(att).__name__}")
        return

    for k in ("anxiety", "avoidance", "style", "framing", "narrative", "in_relationships"):
        if k not in att:
            errs.add(f"self_report.attachment.{k}", "missing")
    _check_percentile(errs, att.get("anxiety"), "self_report.attachment.anxiety")
    _check_percentile(errs, att.get("avoidance"), "self_report.attachment.avoidance")
    _check_enum(errs, att.get("style"), ATTACHMENT_STYLES, "self_report.attachment.style")
    _check_enum(errs, att.get("framing"), ATTACHMENT_FRAMINGS, "self_report.attachment.framing", required=False)
    sconf = att.get("style_confidence")
    if sconf is not None:
        if not isinstance(sconf, (int, float)):
            errs.add("self_report.attachment.style_confidence", f"expected number, got {type(sconf).__name__}")
        elif not (0 <= sconf <= 1):
            errs.add("self_report.attachment.style_confidence", f"expected 0-1, got {sconf}")
    # Per-subscale internal-consistency confidence (optional, quiz-auto-populated).
    for side in ("anxiety", "avoidance"):
        band = att.get(f"{side}_confidence")
        if band is not None:
            _check_enum(errs, band, CONFIDENCE_VALUES, f"self_report.attachment.{side}_confidence")
        pct = att.get(f"{side}_confidence_pct")
        if pct is not None:
            if not isinstance(pct, (int, float)):
                errs.add(f"self_report.attachment.{side}_confidence_pct", f"expected number, got {type(pct).__name__}")
            elif not (0 <= pct <= 100):
                errs.add(f"self_report.attachment.{side}_confidence_pct", f"expected 0-100, got {pct}")
    anarr = att.get("narrative")
    if isinstance(anarr, list):
        if not (1 <= len(anarr) <= 3):
            errs.add("self_report.attachment.narrative", f"expected 1-3 paragraphs, got {len(anarr)}")
    elif anarr is not None:
        errs.add("self_report.attachment.narrative", f"expected list, got {type(anarr).__name__}")
    ir = att.get("in_relationships")
    if ir is not None:
        if not isinstance(ir, dict):
            errs.add("self_report.attachment.in_relationships", f"expected dict, got {type(ir).__name__}")
        else:
            for k in _missing_keys(ir, IN_REL_KEYS):
                errs.add(f"self_report.attachment.in_relationships.{k}", "missing")


def validate_mbti_translation(mt, errs: Errors) -> None:
    if mt is None:
        return
    if not isinstance(mt, dict):
        errs.add("self_report.mbti_translation", f"expected dict, got {type(mt).__name__}")
        return

    for k in ("code", "name", "confidence", "confidence_pct", "derivation", "caveats"):
        if k not in mt:
            errs.add(f"self_report.mbti_translation.{k}", "missing")

    code = mt.get("code")
    if code is not None:
        if not isinstance(code, str) or len(code) != 4 or not code.isalpha() or not code.isupper():
            errs.add("self_report.mbti_translation.code", f"expected 4-letter uppercase code (e.g., INFP), got {code!r}")

    _check_enum(errs, mt.get("confidence"), CONFIDENCE_VALUES, "self_report.mbti_translation.confidence")
    _check_percentile(errs, mt.get("confidence_pct"), "self_report.mbti_translation.confidence_pct")

    deriv = mt.get("derivation")
    if deriv is not None:
        if not isinstance(deriv, dict):
            errs.add("self_report.mbti_translation.derivation", f"expected dict, got {type(deriv).__name__}")
        else:
            for axis in MBTI_TRANSLATION_AXES:
                if axis not in deriv:
                    errs.add(f"self_report.mbti_translation.derivation.{axis!r}", "missing")

    # Optional contexts block — present when social_presence or direct_speech has a
    # large situational spread, producing distinct inner / outer MBTI codes.
    contexts = mt.get("contexts")
    if contexts is not None:
        if not isinstance(contexts, dict):
            errs.add("self_report.mbti_translation.contexts", f"expected dict, got {type(contexts).__name__}")
        else:
            for side in ("inner", "outer"):
                ctx = contexts.get(side)
                if ctx is None:
                    errs.add(f"self_report.mbti_translation.contexts.{side}", "missing (contexts requires both inner and outer)")
                    continue
                if not isinstance(ctx, dict):
                    errs.add(f"self_report.mbti_translation.contexts.{side}", f"expected dict, got {type(ctx).__name__}")
                    continue
                for k in ("code", "name", "confidence", "confidence_pct", "derivation"):
                    if k not in ctx:
                        errs.add(f"self_report.mbti_translation.contexts.{side}.{k}", "missing")
                ctx_code = ctx.get("code")
                if ctx_code is not None:
                    if not isinstance(ctx_code, str) or len(ctx_code) != 4 or not ctx_code.isalpha() or not ctx_code.isupper():
                        errs.add(f"self_report.mbti_translation.contexts.{side}.code", f"expected 4-letter uppercase code, got {ctx_code!r}")
                _check_enum(errs, ctx.get("confidence"), CONFIDENCE_VALUES, f"self_report.mbti_translation.contexts.{side}.confidence")
                _check_percentile(errs, ctx.get("confidence_pct"), f"self_report.mbti_translation.contexts.{side}.confidence_pct")
                ctx_deriv = ctx.get("derivation")
                if ctx_deriv is not None:
                    if not isinstance(ctx_deriv, dict):
                        errs.add(f"self_report.mbti_translation.contexts.{side}.derivation", f"expected dict, got {type(ctx_deriv).__name__}")
                    else:
                        for axis in MBTI_TRANSLATION_AXES:
                            if axis not in ctx_deriv:
                                errs.add(f"self_report.mbti_translation.contexts.{side}.derivation.{axis!r}", "missing")


_PSS_VALID_BANDS = ("center-clustered", "average", "defined", "strong", "very-strong")


def _check_pss_block(errs: Errors, block, path: str, *, is_combined: bool) -> None:
    """Validate one of pss.{inner, outer, combined}.
    All three blocks now use bell-curve `mean_extremity`. Combined additionally carries
    `gap_extremity_mean` and `composite_extremity` from the gap-rarity boost transform.
    Per-thread rows carry `extremity` + `percentile_pos` + raw `score`."""
    if block is None:
        errs.add(path, "missing")
        return
    if not isinstance(block, dict):
        errs.add(path, f"expected dict, got {type(block).__name__}")
        return
    required = ["score", "percentile", "band", "mean_extremity", "per_thread"]
    if is_combined:
        required.extend(["gap_extremity_mean", "composite_extremity"])
    for k in required:
        if k not in block:
            errs.add(f"{path}.{k}", "missing")
    score = block.get("score")
    if score is not None:
        if not isinstance(score, (int, float)):
            errs.add(f"{path}.score", f"expected number, got {type(score).__name__}")
        elif not (40 <= score <= 200):
            errs.add(f"{path}.score", f"expected 40-200, got {score}")
    pct = block.get("percentile")
    if pct is not None and (not isinstance(pct, (int, float)) or not (0 < pct < 100)):
        errs.add(f"{path}.percentile", f"expected 0-100, got {pct!r}")
    band = block.get("band")
    if band is not None and band not in _PSS_VALID_BANDS:
        errs.add(f"{path}.band", f"must be one of {list(_PSS_VALID_BANDS)}, got {band!r}")
    mean_ext = block.get("mean_extremity")
    if mean_ext is not None and (not isinstance(mean_ext, (int, float)) or not (0 <= mean_ext <= 100)):
        errs.add(f"{path}.mean_extremity", f"expected 0-100, got {mean_ext!r}")
    per_thread = block.get("per_thread")
    if per_thread is not None:
        if not isinstance(per_thread, list):
            errs.add(f"{path}.per_thread", f"expected list, got {type(per_thread).__name__}")
        elif len(per_thread) != 14:
            errs.add(f"{path}.per_thread", f"expected 14 items (one per thread), got {len(per_thread)}")
        else:
            for j, row in enumerate(per_thread):
                if not isinstance(row, dict):
                    errs.add(f"{path}.per_thread[{j}]", f"expected dict, got {type(row).__name__}")
                    continue
                for k in ("key", "name", "score", "extremity", "percentile_pos",
                          "z_score", "position_band", "direction_weight"):
                    if k not in row:
                        errs.add(f"{path}.per_thread[{j}].{k}", "missing")


def validate_pss(pss, errs: Errors) -> None:
    """PSS — Personality Signature Strength. Three parallel bell-curve-extremity blocks."""
    if pss is None:
        return  # upstream missing-key error already surfaced
    if not isinstance(pss, dict):
        errs.add("self_report.pss", f"expected dict, got {type(pss).__name__}")
        return
    # Reject legacy flat fields + retired rareness-math fields
    for legacy in ("score", "percentile", "band", "mean_abs_dev", "per_thread", "mean_rareness"):
        if legacy in pss:
            errs.add(f"self_report.pss.{legacy}", f"legacy field — retired. Use pss.{{inner,outer,combined}}.mean_extremity instead.")
    for k in ("inner", "outer", "combined", "baseline_definition"):
        if k not in pss:
            errs.add(f"self_report.pss.{k}", "missing")
    _check_pss_block(errs, pss.get("inner"), "self_report.pss.inner", is_combined=False)
    _check_pss_block(errs, pss.get("outer"), "self_report.pss.outer", is_combined=False)
    _check_pss_block(errs, pss.get("combined"), "self_report.pss.combined", is_combined=True)


def validate_eri(eri, errs: Errors) -> None:
    """ERI — Emotional-Relational Index (self-reported). Composite + 4 sub-factors."""
    if eri is None:
        return  # upstream missing-key error already surfaced
    if not isinstance(eri, dict):
        errs.add("self_report.eri", f"expected dict, got {type(eri).__name__}")
        return
    for k in ("score", "percentile", "confidence", "confidence_pct", "sub_factors", "caveats", "baseline_definition"):
        if k not in eri:
            errs.add(f"self_report.eri.{k}", "missing")
    score = eri.get("score")
    if score is not None:
        if not isinstance(score, (int, float)):
            errs.add("self_report.eri.score", f"expected number, got {type(score).__name__}")
        elif not (40 <= score <= 200):
            errs.add("self_report.eri.score", f"expected 40-200, got {score}")
    pct = eri.get("percentile")
    if pct is not None:
        if not isinstance(pct, (int, float)) or not (1 <= pct <= 99):
            errs.add("self_report.eri.percentile", f"expected 1-99, got {pct!r}")
    _check_enum(errs, eri.get("confidence"), CONFIDENCE_VALUES, "self_report.eri.confidence")
    _check_percentile(errs, eri.get("confidence_pct"), "self_report.eri.confidence_pct")
    subs = eri.get("sub_factors")
    if subs is None:
        return
    if not isinstance(subs, dict):
        errs.add("self_report.eri.sub_factors", f"expected dict, got {type(subs).__name__}")
        return
    for sf in ERI_SUBFACTORS:
        v = subs.get(sf)
        if v is None:
            errs.add(f"self_report.eri.sub_factors.{sf}", "missing")
            continue
        if not isinstance(v, dict):
            errs.add(f"self_report.eri.sub_factors.{sf}", f"expected dict, got {type(v).__name__}")
            continue
        sf_score = v.get("score")
        if sf_score is None:
            errs.add(f"self_report.eri.sub_factors.{sf}.score", "missing")
        elif not isinstance(sf_score, (int, float)) or not (0 <= sf_score <= 100):
            errs.add(f"self_report.eri.sub_factors.{sf}.score", f"expected 0-100, got {sf_score!r}")
    extras = [k for k in subs if k not in ERI_SUBFACTORS]
    if extras:
        errs.add("self_report.eri.sub_factors", f"unexpected sub-factor keys {extras} — allowed: {list(ERI_SUBFACTORS)}")


# ── Prose hygiene ─────────────────────────────────────────────────────────
# Snake-case identifiers that must NEVER appear in prose fields — they are
# JSON field keys meant for code, not readable text. Every prose field gets
# scanned; any hit is a validator reject with the offending key named.
_PROSE_FORBIDDEN_KEYS = (
    # 14 thread keys (use display names: "Pattern vision", "Finishing drive", etc.)
    "finishing_drive", "pattern_vision", "risk_stance", "emotional_steadiness",
    "emotional_reach", "self_treatment", "trust_gradient", "direct_speech",
    "fair_play", "forgiveness_depth", "social_presence",
    "vulnerability_visibility", "identity_coherence",
    # 10 inferred-pattern keys (use natural phrasing: "narcissistic features", "the anxiety pattern")
    "adhd_pattern", "autism_spectrum", "anxiety_pattern", "depressive_pattern",
    "narcissistic_pattern", "maladaptive_perfectionism", "rejection_sensitivity",
    "avoidant_coping", "machiavellian_pattern", "callousness_disinhibition",
)
# "patience" is also a thread key but is a common English word, so it's skipped
# to avoid false positives. Display-name variant is still preferred in prose.

import re as _re

# Numeric-score citation patterns — percentile, score-of-N, confidence N, N/100.
# Prose belongs to the reader; digits belong to the render layer.
_PROSE_NUMERIC_PATTERNS = (
    _re.compile(r"\b\d{1,3}(?:st|nd|rd|th)\s+percentile\b", _re.I),
    _re.compile(r"\bscore(?:d|s)?\s+(?:of\s+|at\s+)?\d{1,3}\b", _re.I),
    _re.compile(r"\bconfidence\s+(?:of\s+|at\s+)?\d{1,3}\b", _re.I),
    _re.compile(r"\b\d{1,3}\s*/\s*100\b"),
    _re.compile(r"\bpercentile\s+(?:of\s+)?\d{1,3}\b", _re.I),
    # N-point gap / spread / swing / difference — spread citations
    _re.compile(r"\b\d{1,3}[-\s]point\s+(?:gap|spread|split|swing|difference|gap)\b", _re.I),
    # sits/reads/lands/runs/scores at N
    _re.compile(r"\b(?:sits?|reads?|lands?|runs?|scores?)\s+at\s+\d{1,3}\b", _re.I),
    # Foundation-slider + thread-descriptor numeric citations:
    # "purpose-driven at 12", "religious-spiritual at 87", "life-satisfaction 11",
    # "introversion at 80", "with-strangers at 80", "with-close at 10"
    _re.compile(
        r"\b(?:purpose[-\s]driven|religious[-\s]spiritual|life[-\s]satisfaction|"
        r"introversion|with[-\s]strangers|with[-\s]close)\s+"
        r"(?:at|reading|of|sitting|hitting|lands?|sits?)?\s*\d{1,3}\b",
        _re.I,
    ),
)


def _scan_prose(errs: "Errors", text, path: str) -> None:
    """Flag raw thread/pattern keys and numeric score citations in prose."""
    if not isinstance(text, str) or not text.strip():
        return
    lowered = text.lower()
    for key in _PROSE_FORBIDDEN_KEYS:
        if key in lowered:
            errs.add(path, f"prose hygiene: raw key `{key}` leaked into prose — use the display name instead")
    for pat in _PROSE_NUMERIC_PATTERNS:
        m = pat.search(text)
        if m:
            errs.add(path, f"prose hygiene: numeric score citation `{m.group(0)}` — numbers belong to the render layer, not prose")


def _scan_prose_list(errs: "Errors", items, path_prefix: str, body_keys: tuple[str, ...]) -> None:
    """Scan a list of dicts; for each, run _scan_prose on every listed body key."""
    if not isinstance(items, list):
        return
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        for bk in body_keys:
            _scan_prose(errs, it.get(bk), f"{path_prefix}[{i}].{bk}")


def _run_prose_hygiene_sweep(sr: dict, errs: "Errors") -> None:
    """Scan every prose field in self_report for raw keys + numeric citations."""
    _scan_prose(errs, sr.get("tagline"), "self_report.tagline")
    for i, p in enumerate(sr.get("portrait") or []):
        _scan_prose(errs, p, f"self_report.portrait[{i}]")
    for i, p in enumerate(sr.get("conclusion") or []):
        _scan_prose(errs, p, f"self_report.conclusion[{i}]")
    traits = sr.get("traits") or {}
    if isinstance(traits, dict):
        _scan_prose(errs, traits.get("narrative"), "self_report.traits.narrative")
        _scan_prose_list(errs, traits.get("strengths"), "self_report.traits.strengths", ("body",))
        _scan_prose_list(errs, traits.get("shadows"), "self_report.traits.shadows", ("body", "remediation"))
        _scan_prose_list(errs, traits.get("threads"), "self_report.traits.threads", ("body",))
    ip = sr.get("inferred_patterns") or {}
    if isinstance(ip, dict):
        _scan_prose(errs, ip.get("summary"), "self_report.inferred_patterns.summary")
        _scan_prose_list(errs, ip.get("patterns"), "self_report.inferred_patterns.patterns", ("interpretation",))
    for i, o in enumerate(sr.get("origins") or []):
        if isinstance(o, dict):
            prim = o.get("primary") or {}
            if isinstance(prim, dict):
                _scan_prose(errs, prim.get("hypothesis"), f"self_report.origins[{i}].primary.hypothesis")
            _scan_prose(errs, o.get("grounding"), f"self_report.origins[{i}].grounding")
    _scan_prose_list(errs, sr.get("weather"), "self_report.weather", ("description",))
    att = sr.get("attachment") or {}
    if isinstance(att, dict):
        _scan_prose(errs, att.get("narrative"), "self_report.attachment.narrative")
        _scan_prose(errs, att.get("in_relationships"), "self_report.attachment.in_relationships")
    mt = sr.get("mbti_translation") or {}
    if isinstance(mt, dict):
        _scan_prose(errs, mt.get("caveats"), "self_report.mbti_translation.caveats")
    aw = sr.get("at_work") or {}
    if isinstance(aw, dict):
        for k in ("strengths", "liabilities", "preferred_team", "decision_pattern"):
            _scan_prose(errs, aw.get(k), f"self_report.at_work.{k}")
    _scan_prose_list(errs, sr.get("contexts"), "self_report.contexts", ("body",))


def validate_self_report(profile: dict, errs: Errors) -> None:
    sr = profile.get("self_report")
    if not isinstance(sr, dict):
        errs.add("self_report", "missing or not a dict - expected top-level 'self_report' block")
        return

    for k in _missing_keys(sr, SELF_REPORT_REQUIRED):
        errs.add(f"self_report.{k}", "missing")

    # Reject legacy fields — HEXACO retired in Phase Z
    for legacy in ("hexaco", "mbti", "code", "name", "axes", "cognitive_stack", "function_analysis",
                   "axis_evidence", "axis_analysis", "adjacents", "shadow_loop"):
        if legacy in sr:
            errs.add(f"self_report.{legacy}", f"legacy field — retired in Phase Z. Use `traits` with thread schema instead.")

    tag = sr.get("tagline")
    if tag is not None and (not isinstance(tag, str) or not tag.strip()):
        errs.add("self_report.tagline", "expected non-empty string")

    validate_foundation(sr.get("foundation"), errs)
    validate_traits(sr.get("traits"), errs)
    validate_inferred_patterns(sr.get("inferred_patterns"), errs)
    validate_origins(sr.get("origins"), errs)
    validate_weather(sr.get("weather"), errs)
    validate_conjecture(sr.get("conjecture"), errs)
    validate_attachment(sr.get("attachment"), errs)
    validate_mbti_translation(sr.get("mbti_translation"), errs)
    validate_pss(sr.get("pss"), errs)
    validate_eri(sr.get("eri"), errs)

    portrait = sr.get("portrait")
    if isinstance(portrait, list):
        if not (2 <= len(portrait) <= 4):
            errs.add("self_report.portrait", f"expected 2-4 paragraphs, got {len(portrait)}")
    elif portrait is not None:
        errs.add("self_report.portrait", f"expected list, got {type(portrait).__name__}")

    aw = sr.get("at_work")
    if aw is not None:
        if not isinstance(aw, dict):
            errs.add("self_report.at_work", f"expected dict, got {type(aw).__name__}")
        else:
            for k in _missing_keys(aw, AT_WORK_KEYS):
                errs.add(f"self_report.at_work.{k}", "missing")

    _check_list_of_dicts(errs, sr.get("contexts"), "self_report.contexts", ("setting", "body"), min_len=3, max_len=5)

    conc = sr.get("conclusion")
    if isinstance(conc, list):
        if not (2 <= len(conc) <= 4):
            errs.add("self_report.conclusion", f"expected 2-4 paragraphs, got {len(conc)}")
    elif conc is not None:
        errs.add("self_report.conclusion", f"expected list, got {type(conc).__name__}")

    # Final pass: prose hygiene sweep — raw keys + numeric score citations
    _run_prose_hygiene_sweep(sr, errs)


# ── Main ──────────────────────────────────────────────────────────────────

def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    if len(argv) < 2 or len(argv) > 3:
        print(__doc__, file=sys.stderr)
        return 2

    abti_arg = argv[1]
    sr_arg = argv[2] if len(argv) == 3 else None

    all_errors: list[str] = []

    if abti_arg != "-":
        abti_path = Path(abti_arg)
        if not abti_path.exists():
            print(f"validate: {abti_path} not found", file=sys.stderr)
            return 2
        errs = Errors(abti_path.name)
        try:
            profile = _load(abti_path)
            validate_abti(profile, errs)
            validate_aiq(profile, errs)
            validate_ei_signals(profile, errs)
        except json.JSONDecodeError as e:
            print(f"validate: {abti_path} is not valid JSON - {e}", file=sys.stderr)
            return 1
        all_errors.extend(errs.items)

    if sr_arg and sr_arg != "-":
        sr_path = Path(sr_arg)
        if not sr_path.exists():
            print(f"validate: {sr_path} not found", file=sys.stderr)
            return 2
        errs = Errors(sr_path.name)
        try:
            validate_self_report(_load(sr_path), errs)
        except json.JSONDecodeError as e:
            print(f"validate: {sr_path} is not valid JSON - {e}", file=sys.stderr)
            return 1
        all_errors.extend(errs.items)

    if all_errors:
        print(f"validate: {len(all_errors)} schema issue(s):", file=sys.stderr)
        for e in all_errors:
            print(e, file=sys.stderr)
        print("", file=sys.stderr)
        print("Fix the subagent output before running merge.py.", file=sys.stderr)
        print("See src/skill.md §'JSON schema' for the exact shape each field expects.", file=sys.stderr)
        return 1

    print("validate: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
