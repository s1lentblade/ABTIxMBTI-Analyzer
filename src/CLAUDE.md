# ABTI-Local

ABTI pipeline: behavioral profiling tool that generates `profile.html` from session logs (ABTI + AIQ + EI Signals) and/or a custom 14-thread self-assessment quiz (Foundation + Threads + ECR-R-18 + Inferred Patterns + Origins + Weather).

## Project structure

- `src/skill.md` — master prompt spec (schema, field definitions, host dispatch flow, render rules)
- `src/preprocess.py` — parses raw session logs into `RAWEVERYTHING/processed/corpus.txt`
- `src/render.py` — renders `profile.html` from `generated/profile.json` (inline CSS/JS)
- `src/merge.py` — deterministic hybrid merge: `abti-profile.json + self-report-profile.json + hybrid-prose.json → profile.json`
- `src/validate.py` — schema validator; enforces field names, thread keys, inferred-pattern keys, remediation length, etc.
- `run.py` (at root) — data-prep CLI: session sync, preprocess, quiz server. Does NOT run the analysis.
- `app/quiz.html` — Self-assessment: §Foundation (14) + §Core Traits (30 cross-loading Likert) + §Situational Contrast (16 single-slider) + §Relational ECR-R-18 (adaptive framing) = ~78 items. Produces 14-thread scores + attachment + MBTI translation caption.
- `scripts/` — tools around the pipeline: `hybrid_synthesis.py` (host cross-frame prose for Path 3), `preview_quiz.py`, `recompute.py`, `rescore.py`, `migrate_quiz_results.py`, `check_docs_sync.py`.
- `legacy/` — archival bucket (gitignored). Contains: defunct one-shot scripts, old quiz-results snapshots, pre-Path-Z generated outputs, stale rendered artifacts, and historical design docs. Nothing in `legacy/` is loaded by the runtime. Current schema + writing spec lives in `src/skill.md`.

## Pipeline flow

```
run.py (data prep)
      ↓
corpus.txt + quiz-results.json
      ↓
abti-profile skill (invoked in Claude Code)
      ↓
[host dispatches abti-analyst + self-report-analyst in parallel via Agent tool]
      ↓                              ↓
abti-profile.json          self-report-profile.json
                    ↓              ↓
         host synthesizes cross-frame prose → hybrid-prose.json
                    ↓
         src/merge.py → generated/profile.json
                    ↓
         src/render.py → profile.html
```

For logs-only or quiz-only paths, one subagent writes `profile.json` directly (no merge step).

## Notes

- `RAWEVERYTHING/` contains raw session logs — large, gitignored
- Output profile goes to `profile.html` in project root
- Python 3.14+ recommended; no third-party dependencies
- The old subprocess-based orchestration (`claude -p` spawned from `run.py`) was removed after consistent hangs on the hybrid merge. Subagents via the Agent tool replaced it.
