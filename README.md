# ABTIxMBTI-Analyzer

*Writes what your Claude Code sessions say about how you actually work — optionally cross-referenced with a ~78-item self-assessment.*

![Combined character study header](preview/screenshots/hybrid/01-hero.png)

If you use Claude Code a lot, your sessions contain a record of how you actually think — what you scope, how you push back, what you ask twice, how your messages change under pressure. This tool reads that record and writes it back as a full character study.

If you've also taken the self-assessment that ships with this repo, the tool stacks the behavioural record alongside your self-report and writes the cross-frame read: what the two instruments agree on, where they diverge, and what the gap means.

The output is a single self-contained HTML file — roughly 8,000 words for a logs-only profile, closer to 14,000 for hybrid. Radar chart of six dimensions, cognitive stack, direct verbatim quotes pulled from your own sessions, case studies, an activity fingerprint, plus the self-report's 14-thread portrait and cross-frame synthesis when hybrid. No remote service. No account required. The analysis runs inside Claude Code via the `/abti-profile` skill, and everything stays on your machine.

---

## What the output actually is

The character study is split across three switchable views when you run the hybrid path:

- **Base Analysis** — what the session logs say. Six behavioural dimensions (Ambition, Directness, Delegation, Visual Acuity, Self-Awareness, Patience) on a radar, a four-tier drive architecture, strengths and blind spots pulled from specific message patterns, an AI Usability IQ score with eight sub-dimensions, and a corpus-derived emotional register read. Below those, a punch-list of edits to your CLAUDE.md files and a Claude Code environment audit covering skills, hooks, MCP servers, and subagent definitions — each item backed by a behavioural pattern in the logs and a verbatim quote, with a significance rating on every recommendation.
- **Self-Assessment** — what the quiz says. A 14-thread portrait (each thread a human-legible theme — finishing drive, pattern vision, emotional steadiness, social presence, etc.) with bipolar pole descriptors and inner/outer context splits on the 8 situational threads. An ECR-R-18 attachment read with quadrant stability. Ten inferred patterns rendered equally (from ADHD-pattern through avoidant coping to dark-triad features). Developmental origins, event-layer backstory guesses, recurrent weather states, a bold-speculation **Conjecture** zone, a full root-cause synthesis, and an approximate MBTI "translation caption" derived from four threads for legibility.
- **Combined** — the two frames read together through the Phase AA epistemic frame: **self-report is the interpretive lens for corpus behavior, not a hypothesis corpus is asked to correct**. Divergences are called out as simultaneously-true readings of different facets. A high delivery rate meeting a near-floor felt-sense-of-finishing score is a signature, not a contradiction — the profile names the architecture that makes both true. The Combined view also produces a curated "priority interventions" capstone and a cross-frame **composite conjecture** section with falsifier-backed bold claims neither frame alone would sustain.

![Cognitive stacks — MBTI Jungian + ABTI behavioural drives, side by side](preview/screenshots/hybrid/04-cognitive-stacks.png)

Below the tab bar, shared sections render the work that applies across both frames: signature moments (verbatim quotes with context), case studies (three specific incidents examined across hook/pattern/contradiction/evidence/cost/signal), the activity fingerprint (24-hour message histogram, length distribution, per-platform splits if you run Claude Code on more than one machine), and a closing that synthesises both instruments.

The CLAUDE.md recommendations section ships with a "View full drafts" button. Click it and you get the entire post-rewrite CLAUDE.md — global and project versions — with all the proposed edits already applied. Copy to clipboard or download as `.md` directly. The recommendation cards show *what* changes; the modal shows the actual file you'd paste.

![Rewrites modal — full post-rewrite CLAUDE.md drafts with copy and download](preview/screenshots/hybrid/06-rewrites-modal.png)

A [rendered hybrid example lives at `preview/examples/profile-hybrid.html`](preview/examples/profile-hybrid.html). A logs-only DEEP example sits at `preview/examples/profile-deep.html`.

---

## Three paths

| Path | Input | Best when |
|------|-------|-----------|
| **Logs only** | `~/.claude/projects/` | You want the behavioural read, straight from the record |
| **Quiz only** | `quiz-results.json` | No session data yet; want the 14-thread self-portrait + attachment + inferred patterns + derived MBTI caption |
| **Hybrid** | Both | Richest — divergence between self-report and behaviour becomes its own finding, plus cross-frame synthesis and composite conjecture |

The hybrid path uses self-report as the interpretive frame for corpus behavior (see **§Host dispatch flow** in `src/skill.md`). A ≥22-percentile-point gap between a thread's self-reported read and its corpus proxy fires a `corpus_anchor_flag` — a cross-frame finding that carries forward into the Combined tab's divergences.

![Cross-frame divergences](preview/screenshots/hybrid/03-divergences.png)

---

## Quickstart

**Prerequisites:** Python 3.10+, [Claude Code](https://claude.ai/code) CLI (`claude` on your PATH), sessions at `~/.claude/projects/`.

```bash
git clone https://github.com/s1lentblade/ABTIxMBTI-Analyzer.git
cd ABTIxMBTI-Analyzer
python run.py
```

`run.py` is data-prep only. It syncs your sessions into the repo, preprocesses them into a clean corpus (filtering observer/plugin sessions so their system-generated text doesn't contaminate the behavioural read), and opens the quiz in your browser. When it finishes, you'll have `RAWEVERYTHING/processed/corpus.txt` and (if you completed the quiz) `quiz-results.json`.

Then, from inside the repo:

```bash
claude
> /abti-profile
```

The skill detects which inputs exist and dispatches the right analysis path. Output lands at `generated/profile.json` and `profile.html` in the project root. Open the HTML in any browser.

![Quiz landing page — ~78 items across Foundation, Core Traits, Situational Contrast, and ECR-R attachment, fully offline](preview/screenshots/hybrid/05-quiz-landing.png)

To skip the quiz: `python run.py --no-quiz`. To just take the quiz without syncing sessions: `python run.py --quiz-only`.

---

## How it actually works

Four stages, each independently runnable.

**Preprocess** (`src/preprocess.py`): reads every JSONL file in your session directory, strips tool-call noise and system injections, filters observer/plugin-driven sessions (whose user turns are system-generated rather than typed by you), groups messages into exchange pairs, and pre-computes the activity fingerprint stats. Output is a single `corpus.txt`.

**Analysis** (`src/skill.md`, dispatched via `/abti-profile`): the skill runs inside Claude Code and orchestrates subagents. For hybrid runs it dispatches two in parallel — `abti-analyst` reads the corpus and writes `generated/abti-profile.json`; `self-report-analyst` reads the quiz JSON and writes `generated/self-report-profile.json`. Both subagents are pinned to the 1M-context variant of Opus 4.6 (via `.claude/agents/*.md` definitions) because session corpora routinely exceed 200K tokens. The two subagents are strictly siloed: corpus-side never sees the quiz, quiz-side never sees the corpus.

**Validation** (`src/validate.py`): before merging, the validator checks both subagent outputs against the render contract. If a field drifted (wrong shape, renamed key, missing required element, confidence out of range, or any of the Phase-AA schema additions like `conjecture` items and per-dim `significance`/`improvement` fields), it fails with the specific path and the correction needed. No silent breakage at render time.

**Host synthesis + merge + render** (`src/merge.py`, `src/render.py`): for hybrid mode the host Claude session generates cross-frame prose directly to `generated/hybrid-prose.json` — tagline, introduction, conclusion, divergences, composite architecture/character/axioms, priority interventions, composite conjecture — following the schema in `src/skill.md` §"Host dispatch flow". `merge.py` stitches everything into `profile.json` deterministically. `render.py` produces a single inline-everything HTML file with SVG radar, SVG activity strip, center-pivot percentile bars, and a 30-theme palette picker.

![Two instruments — ABTI behavioural archaeology vs the 14-thread self-report](preview/screenshots/hybrid/02-axes.png)

---

## File structure

```
ABTIxMBTI-Analyzer/
├── src/
│   ├── skill.md                  analysis protocol, JSON schema, writing guidelines
│   ├── preprocess.py             JSONL → corpus.txt
│   ├── merge.py                  abti + self-report + hybrid-prose → profile.json
│   ├── render.py                 profile.json → profile.html (single file, inline assets)
│   ├── validate.py               schema validator, catches subagent field-name drift
│   └── CLAUDE.md                 project-scope instructions for Claude Code sessions
├── app/
│   └── quiz.html                 ~78-item self-assessment (Foundation + Core Traits + Situational Contrast + ECR-R), offline-capable
├── .claude/agents/
│   ├── abti-analyst.md           corpus subagent, pinned to opus[1m]
│   └── self-report-analyst.md    quiz subagent, pinned to opus[1m]
├── scripts/
│   ├── preview_quiz.py           quick preview from quiz-results.json
│   ├── recompute.py              re-derive MBTI / PSS / ERI from existing thread scores
│   ├── rescore.py                full re-scoring from raw_responses
│   ├── migrate_quiz_results.py   schema migrator for older quiz JSONs
│   └── check_docs_sync.py        verify skill.md and render.py agree on documented contracts
├── preview/examples/             rendered example profiles (DEEP logs-only + hybrid)
└── run.py                        data-prep entry point (sync + preprocess + quiz server)
```

Gitignored: `generated/`, `profile.html`, `RAWEVERYTHING/`, `quiz-results.json`, `legacy/`, `preview/examples/*.html`, `preview/screenshots/`, `__pycache__/`, `.claude/worktrees/`, `.mcp.json` (personal paths), and debug PNGs. Anything with your actual session content or rendered profile stays local.

---

## Privacy

Everything runs on your machine. The preprocessor reads `~/.claude/projects/` directly. The quiz is pure client-side HTML with no network calls — its local callback server on port 7891 exists only to hand the results JSON back to `run.py`. The only Anthropic service involved is Claude Code itself, which you're already using to run the analysis. No external API keys, no telemetry, no cloud uploads.

---

## License

MIT.
