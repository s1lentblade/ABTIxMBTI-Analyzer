#!/usr/bin/env python3
"""merge.py — Hybrid merge: ABTI + Self-Report + synthesized prose → profile.json.

Deterministic assembly. The host Claude session dispatches abti-analyst and
self-report-analyst subagents (each writes its respective *-profile.json),
then synthesizes the cross-frame prose (tagline, introduction, conclusion,
divergences, instruments, corpus_anchor_flags) into a small prose.json. This
script stitches everything into the final profile.json without requiring
Claude to emit a large JSON blob.

Usage:
    python src/merge.py generated/abti-profile.json \\
                        generated/self-report-profile.json \\
                        generated/hybrid-prose.json \\
                        generated/profile.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def merge(abti: dict, self_report_file: dict, prose: dict) -> dict:
    sr = dict(self_report_file["self_report"])
    # Host-supplied cross-frame fields get stitched into the self_report block
    if prose.get("divergences") is not None:
        sr["divergences"] = prose["divergences"]
    if prose.get("corpus_anchor_flags") is not None:
        sr["corpus_anchor_flags"] = prose["corpus_anchor_flags"]
    elif self_report_file["self_report"].get("corpus_anchor_flags") is not None:
        sr["corpus_anchor_flags"] = self_report_file["self_report"]["corpus_anchor_flags"]

    mt = sr.get("mbti_translation") or {}

    subject = {
        "name":                             abti["subject"]["name"],
        "pronouns":                         abti["subject"]["pronouns"],
        "type_code":                        abti["subject"]["type_code"],
        "type_name":                        abti["subject"]["type_name"],
        "mbti_translation_code":            mt.get("code"),
        "mbti_translation_name":            mt.get("name"),
        "mbti_translation_confidence":      mt.get("confidence"),           # categorical low/moderate/high
        "mbti_translation_confidence_pct":  mt.get("confidence_pct"),       # numeric 0-100
        "combined_code":                    abti["subject"]["type_code"],   # ABTI primary; self-report shows as caption
        "tagline":                          prose["tagline"],
        "region":                           abti["subject"].get("region"),
        "sessions_analyzed":                abti["subject"]["sessions_analyzed"],
        "messages_analyzed":                abti["subject"]["messages_analyzed"],
        "observation_span_days":            abti["subject"]["observation_span_days"],
        "active_projects":                  abti["subject"]["active_projects"],
        "observation_period":               abti["subject"]["observation_period"],
        "data_source":                      "hybrid",
    }

    view_log = {
        "type_code":       abti["subject"]["type_code"],
        "type_name":       abti["subject"]["type_name"],
        "tagline":         abti["subject"]["tagline"],
        "dimensions":      abti["dimensions"],
        "introduction":    abti["introduction"],
        "cognitive_stack": abti["cognitive_stack"],
        "strengths":       abti["strengths"],
        "blind_spots":     abti["blind_spots"],
    }
    if abti.get("aiq") is not None:
        view_log["aiq"] = abti["aiq"]
    if abti.get("ei_signals") is not None:
        view_log["ei_signals"] = abti["ei_signals"]

    view_self_report = {
        "tagline":               sr.get("tagline"),
        "foundation":            sr.get("foundation"),
        "traits":                sr.get("traits"),
        "inferred_patterns":     sr.get("inferred_patterns"),
        "origins":               sr.get("origins"),
        "childhood_events":      sr.get("childhood_events"),
        "conjecture":            sr.get("conjecture"),
        "weather":               sr.get("weather"),
        "life_context":          sr.get("life_context"),
        "attachment":            sr.get("attachment"),
        "mbti_translation":      mt,
        "portrait":              sr.get("portrait"),
        "at_work":               sr.get("at_work"),
        "contexts":              sr.get("contexts"),
        "synthesis":             sr.get("synthesis"),
        "conclusion":            sr.get("conclusion"),
        "pss":                   sr.get("pss"),
        "eri":                   sr.get("eri"),
    }
    # NOTE: origins + weather are Reflected-Self ONLY by design — developmental
    # speculation / recurrent state readings that must not contaminate the
    # Combined divergence reading. They live here and in self_report, but not
    # in view_log. inferred_patterns lives in both view_self_report and as a
    # top-level field so Combined can render selected patterns.

    return {
        "subject":                     subject,
        "introduction":                prose["introduction"],
        "cognitive_stack":             abti["cognitive_stack"],
        "dimensions":                  abti["dimensions"],
        "strengths":                   abti["strengths"],
        "blind_spots":                 abti["blind_spots"],
        "under_stress":                abti["under_stress"],
        "at_work":                     abti["at_work"],
        "in_relationships":            abti["in_relationships"],
        "core_beliefs":                abti["core_beliefs"],
        "signature_moments":           abti["signature_moments"],
        "case_studies":                abti["case_studies"],
        "growth_pathway":              abti["growth_pathway"],
        "claude_md_recommendations":   abti.get("claude_md_recommendations"),
        "environment_recommendations": abti.get("environment_recommendations"),
        "activity_fingerprint":        abti["activity_fingerprint"],
        "aiq":                         abti.get("aiq"),
        "ei_signals":                  abti.get("ei_signals"),
        "inferred_patterns":           sr.get("inferred_patterns"),  # top-level for Combined tab access
        "conclusion":                  prose["conclusion"],
        "self_report":                 sr,
        "view_log":                    view_log,
        "view_self_report":            view_self_report,
        "instruments":                 prose["instruments"],
        "priority_interventions":      prose.get("priority_interventions"),
        "composite_architecture":      prose.get("composite_architecture"),
        "composite_character":         prose.get("composite_character"),
        "composite_axioms":            prose.get("composite_axioms"),
        "composite_conjecture":        prose.get("composite_conjecture"),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    abti_path, sr_path, prose_path, out_path = map(Path, argv[1:])
    profile = merge(_load(abti_path), _load(sr_path), _load(prose_path))
    out_path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out_path} — {out_path.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
