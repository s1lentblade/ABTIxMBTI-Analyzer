---
name: abti-profile
description: Use when the user wants a full character-profile page generated from Claude Code session logs (ABTI behavioral read + AIQ), a self-assessment from quiz.html (14 threads + ECR-R attachment + Foundation + MBTI translation caption), or both crossed (ABTI × Self-Report). Produces a long-form editorial HTML profile via a hybrid skill + Python renderer split.
---

# ABTI × Self-Report Profile Generator

Generates a full editorial-style character profile from two distinct instrument families:

- **Base Analysis (corpus-derived)** — a behavioral read from Claude Code session logs. Produces the **ABTI** dimensional profile (ambition, directness, delegation, visual_acuity, self_awareness, patience) + the ABTI type code (HIRE, NERD, ASAP, etc.), **plus AIQ** (AI Usability IQ — 8-dimension behavioral capability read on an IQ-style distribution). All corpus-derived; never consults the quiz.
- **Reflected-Self (self-report)** — a dimensional self-assessment from `quiz.html`. Backbone is a **custom 14-thread instrument** (each thread a human theme, not a psychometric construct; 8 of the 14 are situational with inner/outer context splits) + **ECR-R-18** attachment (anxiety/avoidance → 4-style quadrant) + an **8-item Foundation** section for personalisation context (drives conditional framing but is never asked about darker territory directly). An approximate **MBTI type** is *derived* from four non-situational threads (social_presence / pattern_vision / emotional_reach / finishing_drive) — presented as a legibility caption with confidence + caveats, not as a primary measurement.

The two sides are strictly siloed: the base-analysis subagent never reads the quiz; the self-report subagent never reads the corpus. Cross-frame reconciliation (divergence detection, behavioral anchoring, composite indices) lives exclusively in the hybrid merge step. Both instrument families are dimensional — cross-frame comparison is structurally clean.

The skill (you, reading this) does the character analysis; `render.py` does the deterministic HTML rendering.

## When to use

- User asks to "generate / refresh / run my profile"
- User wants a character analysis page from their session data
- User points at a directory of `.jsonl` sessions and asks for an analysis
- User has completed `quiz.html` and wants a full self-report portrait (14 threads + attachment + inferred patterns + MBTI translation caption)
- User wants both — the combined `ABTI × Self-Report` view

## Architecture

```
src/skill.md                           ← this file (analysis protocol + JSON schema)
src/preprocess.py                      ← JSONL → corpus.txt (deterministic)
src/render.py                          ← profile.json → profile.html (deterministic)
src/merge.py                           ← abti + self-report + prose → profile.json (hybrid only)
app/quiz.html                          ← Self-assessment (Foundation 8 + Core Traits 30 + Situational contrast 16 + ECR-R-18 = 72 items)
run.py                                 ← data prep: session sync + preprocess + quiz server
RAWEVERYTHING/processed/corpus.txt     ← pre-extracted exchanges + pre-computed stats
quiz-results.json                      ← quiz answers (written by run.py from quiz.html)
generated/abti-profile.json            ← base-analysis (ABTI + AIQ) (hybrid intermediate)
generated/self-report-profile.json     ← reflected-self (foundation + 14 threads + ECR-R + inferred patterns + origins + weather + MBTI translation) (hybrid intermediate)
generated/hybrid-prose.json            ← host-synthesized prose (hybrid intermediate)
generated/profile.json                 ← final structured analysis
profile.html                           ← final rendered page
```

**Three input paths:**
1. **Logs only (base-analysis)** → dispatch abti-analyst → profile.json → render.py
2. **Quiz only (reflected-self)** → dispatch self-report-analyst → profile.json → render.py
3. **Hybrid (ABTI × Self-Report)** → dispatch abti-analyst + self-report-analyst in parallel → host synthesizes cross-frame prose → merge.py → profile.json → render.py

Path 3 is the richest. Path 1 is the default. Path 2 is for users without session data. All three share the same JSON schema; optional fields are absent in single-source paths.

**Orchestration model**: the host Claude session (the one running this skill) dispatches subagents via the Agent tool. Each subagent gets a fresh 200K/1M context — abti-analyst reads the full session corpus, self-report-analyst reads the quiz JSON, neither pollutes the host session. The host handles only cross-frame synthesis (the hybrid prose) and deterministic assembly via `src/merge.py`. No external `claude -p` subprocess is used.

**Strict path isolation**: base-analysis and reflected-self subagents never read each other's data sources. Cross-frame logic (divergence detection, behavioral anchoring of self-report, composite indices, radar) lives exclusively in the hybrid synthesis step and `src/merge.py`.

**Separation rationale**: LLM does judgment (nuanced character reading), Python does rendering (same JSON → same HTML every time). Iterate on design without re-running analysis; regenerate analysis without touching design.

## Three lenses

The profile renders three distinct views. Each answers a different question. Never conflate them.

**Base Analysis** — *What does the behavioral record reveal about how this person uses AI?*
Derived exclusively from session logs. Everything in this tab is log-evidence. Sections cover: how projects get scoped and delivered, how directives are framed, how quality gets controlled, the timing and cadence patterns, and the operating principles that run underneath surface behavior. This is the builder identity — who this person is in a high-velocity build context. These findings may not hold outside that context, and the writing should not generalize beyond what the evidence supports. Uses ABTI behavioral vocabulary throughout.

**Rendered sections (Base Analysis):**
- §1 Portrait — the opening character sketch (introduction paragraphs, drop cap)
- §2 Architecture — cognitive stack + six-axis radar + dimension bar chart (all three in one section with subsection headings)
- §3 Character — strengths and blind spots merged into one section with subsection headings
- §4 Fingerprint — activity fingerprint charts: 24-hour bar, message length histogram, platform split strips (moved to position 4 so data precedes the character read)
- §5 Capability — AI Usability IQ: composite score with bell-curve position + 8-dimension breakdown with per-dimension evidence (see "AI Usability IQ (AIQ)" section below)
- §6 Pressure — under stress (field-list: behavioral loop, trigger, outward signal)
- §7 Axioms — core coding beliefs (numbered beliefs list)
- §8 Verbatim — signature moments (blockquote figures)
- §9 Dossier — case studies (structured articles with 6 fields each)
- §10 Forward — growth pathway (numbered items)
- §11 Closing — conclusion (paragraphs, last one styled as epitaph)

**Reflected-Self** — *What does the self-assessment reveal about who this person is?*
Derived exclusively from the ~72-item self-assessment (Foundation 8 + Core Traits 30 + Situational contrast 16 + ECR-R-18). Sections cover: the subject's 14-thread profile at the thread level (each thread a human theme with dual confidence), their attachment pattern in close relationships (anxiety × avoidance → one of four styles), inferred clinical-adjacent pattern readings (all 10 patterns including dark-triad rendered equally — ADHD, autism-spectrum, anxiety, depressive, narcissistic, maladaptive perfectionism, rejection sensitivity, avoidant coping, machiavellian, callousness/disinhibition), developmental origins for the most distinctive pattern combinations, recurrent inner-weather states the profile likely knows, direct readings of current life circumstances shaping the pattern (§Lived context), the approximate MBTI translation (derived from four non-situational threads, shown as a legibility layer with confidence + explicit caveats), and how the overall profile expresses itself in general life contexts. This is reported experience, not behavioral observation — it may agree or disagree with the behavioral record, and the writing should not force agreement. Uses thread vocabulary throughout; avoids Jungian function language entirely (the MBTI translation appears only in a small derived caption, never as the primary lens).

**Rendered sections (Reflected-Self):** (numbering reflects actual `render_self_report_panel` emission order; optional sections are conditional on source data. Section titles in `**bold**` are what the rendered HTML uses — not all map 1:1 to the skeleton field names.)

- §1 **Portrait** — self-image read across the 14 threads (portrait paragraphs, drop cap; from `self_report.portrait`). Hero above shows "THREADS" as the primary code, the attachment style label as the subtitle, and the MBTI translation as a small caption ("Translates as approximately X · confidence band")
- §2 **Thread Signature** — the load-bearing section. Renders in this order:
  1. **Non-situational** subhead + 6 thread cards (identical across inner/outer/combined)
  2. **Situational** subhead + **view toggle** (three buttons: Inner · close circle / Outer · strangers / Combined · both side-by-side — Outer is the default active mode) + 8 situational thread cards. Combined mode shows inner + outer bars side-by-side with spread; Inner/Outer modes show one primary bar per card with the other context greyed beneath. Each card has an expandable drill-down listing contributing items from `raw_responses`
  3. **Signature strength** subhead + the full PSS composite: all three `pss.{inner, outer, combined}` blocks emitted at once, revealed by CSS based on the active toggle (no separate PSS section — it's embedded here as the capstone)
  4. **Combinations that fire** subsection (rule-based thread-stack readings via `render_cross_thread_patterns`) if any match. Previously standalone §2c; folded here so the thread architecture lives in one coherent section
  5. "Pattern in practice" subsection (from `traits.narrative`) if present
  6. **Interpretive reading** subsection (from `traits.hypothesis`) if present — what the overall signature is likely doing
- §2b **Signature sources** (optional) — extreme-rated thread items (likert value 1 or 5, top ~10 by signal strength) as pull-quote cards, each labelled with thread · rating · high/low effect direction · reversed-scored flag where applicable. Emitted when `traits.raw_responses` contains eligible extremes
- §3 **Patterns** — `inferred_patterns` as a tab-strip of 10 pattern chips ordered by signal visibility; selected chip expands to bell-curve SVG + subfactor breakdown + interpretation. When the selected pattern has an optional `hypothesis` field, a nested **Interpretive reading** subsection appears below the interpretation — developmental/contextual speculation specific to the pattern. All 10 patterns render equally visible including dark-triad (narcissistic, machiavellian, callousness-disinhibition) — no hiding-by-default toggle
- §4 **Attachment** — expanded layout. Quadrant (2D plot with 4 named regions) on the left + a right-side stack: per-dimension cards for Anxiety and Avoidance (score + consistency pill + definition), a **Quadrant stability** meter showing `style_confidence` as a percentage with boundary-flip proximity, then narrative paragraphs, then a single compact **style card** for the subject's own quadrant (one-sentence definition; the four-style reference grid was trimmed to reduce educational overhead on a personal tool), then **attachment pull-quotes** from `attachment.raw_responses`. Foundation byline above ("reflecting on: [relationship status] · history: [depth]") and a framing caption below it reads from `attachment.framing`. When `attachment.hypothesis` is present, an **Interpretive reading** subsection appears at the bottom — developmental reading of this specific attachment formation
- §5 **Character** — strengths + shadows (2-column ledger); each shadow carries a paired `remediation` block. When a strength or shadow item has an optional `hypothesis` field, a nested **Interpretive reading** block appears within that item
- §5b **Relational Index** (optional; "ERI") — Emotional-Relational Index self-read (from `self_report.eri`). Four sub-factors (self-awareness, emotional attunement, relational navigation, self-regulation) on an IQ-style 40-200 scale, rendered via `eri_section_html`. Framed explicitly as calibrated self-perception, not measurement. In hybrid mode reads as a self-awareness calibration check against corpus EI Signals. When `eri.hypothesis` is present, an **Interpretive reading** subsection appears below the sub-factor bars
- §6 **Origins** — developmental readings for 2-4 distinctive thread combinations. Each card states the reading as a direct claim; the confidence label on the card carries the calibration
- §Backstory — 2–4 event-layer readings of specific childhood occurrences (from `self_report.childhood_events`). Name the EVENT, not the pattern. Confidence pill carries the calibration
- §Conjecture — 3–5 bold-speculation items (from `self_report.conjecture`). **Dedicated far-fetched-but-worth-stating zone** — distinct from every other section's "convergent-evidence-required" register. Each card shows the unhedged `claim` as the title, 150–250 word `reasoning`, confidence pill (low | moderate — high is banned), signal sources, and a muted "If wrong:" footer block with the `falsifier`. Placed between §Backstory and §Weather so the reader sees the evidence bar drop before encountering the section — the visual register of the cards (dashed border / muted accent / italic margin note) reinforces that these claims rest on a different evidence standard than surrounding sections
- §7 **Weather** — 2-4 recurrent inner states the profile suggests this subject knows intimately; familiarity band per state
- §7b **Lived context** (optional) — 0–4 direct readings of specific current life circumstances shaping the profile (recent loss, ongoing depressive episode, caregiving burden, career-transition destabilization, isolation, parenting pressure, attachment injury, etc.). Each card carries a confidence pill; prose is stated as a claim regardless of confidence level. Skips rendering entirely when zero items support it
- §8 **Expressions** — consolidated "how the pattern shows up in domains." Three subsections: **At work** (field-list, 4 keys: strengths · liabilities · preferred_team · decision_pattern; Foundation byline "primary domain: …"), **In close relationships** (field-list, 5 keys from `attachment.in_relationships`: with_close_collaborators, with_new_people, conflict_style, emotional_availability, trust_acceleration), **Across rooms** (3–5 context vignettes from `self_report.contexts`, each `{setting, body}`; count is data-driven). Replaces the former three separate sections §8 Work / §9 People / §10 Context, which had overlapping purpose (the at-work vignette duplicated the Work field-list)
- §9 **Signals** — 3-4 pull-quote quiz signals from `traits.quiz_signals` (each `{quote, context}`). The most analytically diagnostic items
- §10 **Translation** — the derived MBTI legibility caption. Rendered as an interactive variant selector: an **aggregate** header (uses the outer/stranger-facing read for situational axes — the public four-letter most people mean) plus two clickable **context cards** (inner · close circle / outer · strangers) shown only when `mbti_translation.contexts` is present (populated when social_presence or direct_speech spread ≥ 22pt). A **confidence trace** bar-viz below the cards shows each axis's distance-from-midline and highlights the weakest axis that caps overall confidence. Per-axis derivation (E/I, S/N, T/F, J/P) swaps in place when inner/outer is clicked. Caveats paragraph appears at the bottom. When `mbti_translation.hypothesis` is present, an **Interpretive reading** subsection follows the caveats
- §11 **Synthesis** — full integrative case-formulation pulling every signal (threads, attachment, inferred patterns, origins, weather, life context, foundation, ERI, PSS, MBTI) into a single root-cause reading. Renders a lead punchline, 3–6 integrative paragraphs, and a through-line closing (from `self_report.synthesis`). This is the deepest interpretive section — explicit speculation-permitted zone, confidence named directly in prose, root-cause narrative that individual sections couldn't reach alone
- §12 **Closing** — what the assessment establishes (3 paragraphs)

**Combined** — *What does holding both lenses simultaneously reveal that neither alone can?*
The synthesis tab. Combined is not a sum of the other two — it is a diagnostic reading of the *relationship* between them. The analytical core is the divergences section: where the self-report and the behavioral record split, and what that gap means. Both sides are now structurally coherent (dimensional × dimensional), so divergences become statistically meaningful rather than apples-to-oranges comparisons. The AI piloting guide converts those divergences into actionable intelligence for how this person can work more deliberately with AI. When the two instruments agree, the signal is strong; when they diverge, the divergence is the most diagnostic data of both. Growth pathway and core beliefs in this tab are validated by both frames — higher confidence than either frame alone.

**Rendered sections (Combined):** (numbering reflects what `render_combined_panel` actually emits — optional sections are conditional on source data)

- §1 Portrait — the combined introduction (drop cap; from `introduction`)
- §2 Comparison — frame comparison chart: ABTI dimensions (left) vs 14 threads (right) in a single side-by-side SVG with animated bars — both sides 0–100 percentile, cleanly parallel. Emitted only when both `dimensions` and `threads` are populated. (The previous §2 Method "two-instruments" section was removed — hero + comparison chart + divergences already orient the reader without a dedicated meta-section)
- §3 Divergences — where the frames split. Each divergence card carries the cross-frame gap (self-report column + ABTI column + interpretation paragraph). **Inline corpus anchor flags**: if `self_report.corpus_anchor_flags` names the same dimension as a divergence, the flag's structured data (direction, corpus signal) renders as a header strip on that divergence card. Unmatched anchor flags render as standalone cards at the bottom of the section under "Standalone anchor flags." (Previously §4 Divergences + §4b Anchors were separate sections; merged to remove redundancy)
- §4 Architecture — cognitive architecture. **Preferred**: composite prose from `composite_architecture` (one architecture, not two stacks). **Fallback**: side-by-side — ABTI cognitive stack (behavioral drives) + threads grid (trait pattern) — when composite prose is absent. (Previous §5b Patterns condensed summary was removed — fully redundant with Reflected-Self's §Patterns; tab-switch to see full pattern readings)
- §5 Character — strengths & blind spots. **Preferred**: cross-validated strengths + cross-frame blind spots from `composite_character` (each item requires both frames to see). **Fallback**: four-list merge (ABTI strengths, thread strengths, ABTI blind spots, thread shadows) with subsection headings — used when composite prose is absent
- §6 Conditions — **merged**: under stress (field-list: behavioral loop, trigger, outward signal) + at work (field-list) + in relationships (field-list, ECR-R-primary when available). One operating-conditions section covering stress, work, and relationship behavior
- §7 Axioms — core beliefs cross-validated by both frames. **Preferred**: `composite_axioms` with per-belief `cross_frame_support` annotation naming the threads/attachment patterns that corroborate the behavioral observation. **Fallback**: plain `core_beliefs` pills
- §8 Forward — **merged**: AI pilot guide (derived from divergences; each gap translated into an actionable working-style note) + growth pathway (five concrete next moves). One forward-looking section
- §9 Dossier — case studies (three incidents)
- §10 Conjecture — 3–5 bold cross-frame speculation items (optional; emitted when `composite_conjecture` is present). Same shape as the Reflected-Self §Conjecture but the reasoning draws on BOTH frames simultaneously to justify leaps neither frame alone would sustain. Placed between Dossier and Prescription so the reader sees the case studies before the bold speculation, then the actionable prescription after
- §11 Prescription — **priority interventions** (optional; emitted when `priority_interventions` is present). The curated short-list drawn from the full Base Analysis recommendations, ordered by expected impact, each annotated with both the behavioral change and the cognitive-architecture reason it's the right first lever
- §12 Synthesis — conclusion (last-word paragraphs on the combined read)

## Quiz input path (path 2 — reflected-self only)

The self-report instrument is a **custom thread-based taxonomy** (14 threads) + an **ECR-R-18 attachment module** + a **Foundation section** for personalisation context. HEXACO is not used. When the user provides a quiz results JSON downloaded from `quiz.html`, it contains:

```json
{
  "foundation": {
    "age_band":                       "25-34",                     // 18-24 | 25-34 | 35-44 | 45-54 | 55-64 | 65+ | prefer_not_to_say
    "relationship_status":            "committed_partnership",     // single | dating | committed_partnership | married | separated | divorced | widowed | complicated | prefer_not_to_say
    "relationship_history":           "multiple_long_bonds",       // none | short_casual | long_casual | one_long_bond | multiple_long_bonds | prefer_not_to_say
    "primary_domain":                 "technical_creative",        // technical_creative | creative_arts | analytic | interpersonal_service | manual_trade | mixed | other
    "close_friend_count":             "3-5",                       // 0 | 1-2 | 3-5 | 6-10 | 10+ | prefer_not_to_say
    "introversion_self_estimate": {
      "with_strangers": 78,                                          // 0-100; 0 = extroverted, 100 = introverted — with strangers / acquaintances
      "with_close":     35                                           // 0-100; same scale — with people known well
    },
    "philosophical_orientation": {
      "religious_spiritual":          30,                          // 0-100; 0 = secular, 100 = deeply religious/spiritual
      "purpose_driven":               80                           // 0-100; 0 = interest-driven, 100 = purpose/meaning-driven
    },
    "life_satisfaction":              72,                          // 0-100 overall life satisfaction slider

    // ── Formative context (F09–F14) ────────────────────────────────────────
    // Sensitive developmental-history signals. These ground the Backstory,
    // Origins, Life context, Patterns, and Synthesis readings with much more
    // specificity than thread scores alone can. Every field carries a
    // `prefer_not_to_say` escape hatch and may be absent on older submissions.
    "birth_order":              "middle",                         // only | oldest | middle | youngest | twin | blended | prefer_not_to_say
    "cultural_background":      "east_asian",                     // east_asian | south_asian | se_asian | middle_eastern | african | western_european | eastern_european | latin_american | north_american | caribbean | pacific_islander | indigenous | mixed | other | prefer_not_to_say
    "childhood_country":        "UK",                             // FREE-TEXT: single country or migration narrative ("UK", "China → UK at 12", "moved every 2 years on a military base")
    "parental_presence":        "parentified",                    // both_present | one_present | parents_working_helper | intermittent | absent | parentified | mixed | prefer_not_to_say. `parents_working_helper` covers the case where parents were technically in the child's life but day-to-day care was done by a paid helper, nanny, or extended family — common in East Asian / Middle Eastern / high-earning diaspora families and diagnostically distinct from both "both present" and "absent."
    "parental_style_quality":   "volatile",                       // warm_authoritative | strict_authoritarian | permissive | neglectful | enmeshed | volatile | abusive | mixed | prefer_not_to_say
    "childhood_ses":            "working_class"                   // poverty | working_class | lower_middle | middle | upper_middle | wealthy | fluctuating | prefer_not_to_say
  },

  "traits": {
    "threads": [
      {
        "key":             "finishing_drive",                     // non-situational thread
        "name":            "Finishing drive",
        "situational":     false,
        "loads":           ["T01", "T04", "T09"],                  // item IDs that contributed
        "signature_shape": null,                                   // null for non-situational; one of {center|consistent|split|asymmetric} for situational
        "spread":          null,                                   // |inner - outer| for situational threads, null otherwise
        "reads": {
          // Non-situational threads have identical values across all three reads
          "inner":    { "score": 32, "confidence": "moderate", "confidence_pct": 64 },
          "outer":    { "score": 32, "confidence": "moderate", "confidence_pct": 64 },
          "combined": { "score": 32, "confidence": "moderate", "confidence_pct": 64 }
        }
      },
      {
        "key":             "social_presence",                      // situational thread
        "name":            "Social presence",
        "situational":     true,
        "loads":           ["T08", "T15", "C06a", "C06b"],
        "signature_shape": "split",
        "spread":          95,                                     // |99 - 4|
        "reads": {
          // Situational threads have three distinct reads
          "inner":    { "score": 99, "confidence": "high",     "confidence_pct": 78 },
          "outer":    { "score":  4, "confidence": "high",     "confidence_pct": 74 },
          "combined": { "score": 52, "confidence": "moderate", "confidence_pct": 58 }
        }
      }
      // ... 14 total.
      // Non-situational (6): finishing_drive, pattern_vision, risk_stance, emotional_steadiness,
      //                      emotional_reach, self_treatment — triplicated reads.
      // Situational    (8): trust_gradient, direct_speech, fair_play, patience, forgiveness_depth,
      //                      social_presence, vulnerability_visibility, identity_coherence — three distinct reads.
    ],
    "raw_responses": [
      { "item_id": "T01", "text": "...", "value": 4, "reversed": false, "primary_thread": "finishing_drive" },
      { "item_id": "S03", "left_text": "...", "right_text": "...", "left_value": 82, "right_value": 35, "type": "contrast", "thread": "direct_speech" }
    ],
    "hypothesis": "Optional section-level interpretive reading of the overall thread architecture — speculation-permitted; 100–180 words; plain English, no thread names or numbers. Rendered below the main Thread Signature body as a visually-distinct subsection labelled 'Interpretive reading'. Omit when the signature is flat enough that any developmental or lifetime-trajectory hypothesis would be generic."
  },

  "attachment": {
    "anxiety":                  39,                                // 0-100 percentile on ECR-R anxiety subscale
    "avoidance":                36,                                // 0-100 percentile on ECR-R avoidance subscale
    "style":                    "secure",                          // secure | preoccupied-anxious | dismissive-avoidant | fearful
    "style_confidence":         0.22,                              // 0-1 QUADRANT stability: min(|anx-50|, |avd-50|)/50. Low near quadrant boundaries — a small shift could flip the style
    "anxiety_confidence":       "moderate",                        // categorical: low | moderate | high — INTERNAL CONSISTENCY of the 9 anxiety items
    "anxiety_confidence_pct":   58,                                // numeric 0-100 — SD-based item agreement; low means contradictory answers within the subscale
    "avoidance_confidence":     "high",                            // same, for the 9 avoidance items
    "avoidance_confidence_pct": 74,
    "framing":                  "current_partner",                 // current_partner | past_partners | imagined | careful — adaptive on foundation
    "raw_responses":            [ { "item_id": "ANX01", "value": 3, "subscale": "anxiety", "reversed": false, "text": "..." } ],
    "hypothesis":               "Optional interpretive reading of this attachment pattern — developmental speculation permitted; 120–200 words; specific to THIS subject's anxiety/avoidance combination, subscale consistency, and attachment_confidence; plain English. Attachment is the most well-documented developmental lens in the instrument, so hypothesis quality is high when evidence is strong. Rendered below the main Attachment body."
  },

  "mbti_translation": {
    "code":             "INFP",                                    // aggregate across contexts; uses the OUTER read for situational axes. See §MBTI translation below
    "name":             "The Mediator",
    "confidence":       "moderate",                                // categorical: low | moderate | high
    "confidence_pct":   50,                                        // numeric 0-100 — min-axis distance × 2
    "derivation": {
      "E/I": "Social presence outer 22 → I (clear)",                 // aggregate uses OUTER (stranger-facing) for situational axes
      "S/N": "Pattern vision at 94 → N (strong)",
      "T/F": "Emotional reach 68 + direct speech outer 40 → T/F 64 → F (clear)",
      "J/P": "Finishing drive at 32 → P (clear)"
    },
    "caveats":          "The E/I letter flips by context — inner reads ENFP, outer reads INFP. The aggregate INFP reports the outer (stranger-facing) read — that's the public MBTI most people mean.",
    "contexts": {                                                  // OPTIONAL — populated when social_presence OR direct_speech situational spread ≥22pt
      "inner": {
        "code":           "ENFP",
        "name":           "The Campaigner",
        "confidence":     "moderate",
        "confidence_pct": 48,
        "derivation": { "E/I": "Social presence inner 78 → E (clear)", "S/N": "...", "T/F": "...", "J/P": "..." }
      },
      "outer": {
        "code":           "INFP",
        "name":           "The Mediator",
        "confidence":     "moderate",
        "confidence_pct": 50,
        "derivation": { "E/I": "Social presence outer 22 → I (clear)", "S/N": "...", "T/F": "...", "J/P": "..." }
      }
    },
    "hypothesis":       "Optional interpretive reading of what this MBTI label is really pointing at for this specific person — beyond the mechanical derivation. 80–150 words. Useful when aggregate/inner/outer split is meaningful OR when confidence is low enough that the code itself undersells the signature. Plain English. The MBTI code above IS the naming exception; the hypothesis body follows the no-thread-name rule."
  },

  "pss": {
    // Three parallel blocks — one per read. Toggle in UI switches which is displayed.
    // Per-thread shape: 0-100 score mapped to a z-score against the thread's own prior,
    // then to `extremity` (how rare the position is on that bell curve, 0-100) and a
    // named `position_band`. The composite uses a direction-weighted mean of extremity.
    "inner": {
      "score":          112,                                        // 40-200 IQ-style composite
      "percentile":     79,
      "band":           "defined",                                  // center-clustered | average | defined | strong | very-strong
      "mean_extremity": 42.7,                                       // direction-weighted mean of per-thread extremity across 14 threads
      "per_thread":     [
        {
          "key":              "finishing_drive",
          "name":             "Finishing drive",
          "score":            32,                                    // raw 0-100 on the `reads.inner` / `reads.outer` read
          "z_score":          -1.21,                                 // against the thread's population prior
          "extremity":        88.6,                                  // bell-curve rarity 0-100 (50 → 0, 95th/5th → ~90)
          "percentile_pos":   11.2,                                  // position on the thread's prior (0-100)
          "position_band":    "very-low",                            // very-low | low | mid-low | mid | mid-high | high | very-high
          "direction_weight": 1.25                                   // directional weight — rare-direction extremes count more
        }
        /* ... 14 total */
      ]
    },
    "outer": {
      "score":          128,
      "percentile":     88,
      "band":           "strong",
      "mean_extremity": 55.4,
      "per_thread":     [ {"key": "finishing_drive", "name": "Finishing drive", "score": 32, "z_score": -1.21, "extremity": 88.6, "percentile_pos": 11.2, "position_band": "very-low", "direction_weight": 1.25} /* ... 14 total */ ]
    },
    "combined": {
      "score":                134,
      "percentile":           91,
      "band":                 "strong",
      "mean_extremity":       58.9,                                  // direction-weighted mean of combined-read extremity
      "gap_extremity_mean":   24.3,                                  // mean gap-rarity across the 8 situational threads (0 on non-situational)
      "composite_extremity":  68.6,                                  // mean_extremity + 0.4 × gap_extremity_mean — the number that maps to the 40-200 score
      "per_thread":           [
        {
          "key":              "social_presence",
          "name":             "Social presence",
          "score":            52,                                    // combined 0-100 score
          "z_score":          0.13,
          "extremity":        14.5,                                  // combined extremity
          "percentile_pos":   55.2,
          "position_band":    "mid",
          "direction_weight": 1.00,
          "gap":              95,                                    // |inner - outer| for situational; null on non-situational
          "gap_extremity":    96.4,                                  // rarity of the gap size (same 0-100 scale); null on non-situational
          "signature_shape":  "split"                                // split | consistent | asymmetric | center; null on non-situational
        }
        /* ... 14 total */
      ]
    },
    "baseline_definition": "Per-thread extremity = how rare the score is on the population bell curve (N(50, 15)). 50th percentile → 0 extremity; 95th or 5th → ~90. Inner/outer composites = direction-weighted mean per-thread extremity. Combined composite adds a gap-rarity boost (×0.4) so situational splits count."
  },

  "life_context": [
    // 2-4 speculative readings of specific life circumstances that might currently be
    // shaping the profile. Distinct from `origins` (developmental stabilization) — this
    // section is "what might be firing now." Dedicated speculation zone; every item
    // carries a confidence label because readings here are designed to go deep and
    // may be inaccurate. Example contexts: recent relational loss, ongoing depressive
    // episode, caregiving burden, career-transition destabilization, isolation/recent
    // move, identity destabilization, parenting pressure, grief, chronic health
    // situation. Populate only when the profile data supports a specific reading.
    {
      "context":          "Recent relational loss",                      // short evocative label — name the specific event/circumstance
      "reading":          "120-180 word interpretive reading of how this life context would fit the pattern we're seeing, written from the outside looking in",
      "confidence":       "low",                                          // low | moderate | high — most items here land at low, some moderate, rarely high
      "confidence_pct":   32,                                             // numeric 0-100
      "signal_sources":   ["low life_satisfaction", "attachment-fearful quadrant", "weather pattern around withdrawal", "specific ECR-R item extremes"],
      "grounding":        "one sentence naming what in THIS subject's profile makes this reading fit"
    }
  ],

  "childhood_events": [
    // 2-4 speculative readings of specific CHILDHOOD EVENTS / OCCURRENCES the profile
    // suggests happened. Distinct from `origins` (which names a pattern and
    // speculates how it stabilized in prose) — this section names the EVENT at the
    // event layer, directly. Distinct from `life_context` (current circumstances).
    //
    // The `event` label is free-text but must be EVENT-LAYER, not PATTERN-LAYER:
    //   GOOD: "Parentification", "Abusive caregiver", "Father incarcerated during
    //         formative years", "Immigrant parents working multiple jobs",
    //         "Closeted queer adolescence", "Moved countries at 8", "Chronic
    //         childhood illness", "Sibling caregiving burden", "Gifted-program
    //         burnout by age 12", "Caregiver with untreated mental illness",
    //         "Religious strictness", "Early caregiver loss", "Poverty and food
    //         insecurity", "Parental divorce and custody instability"
    //   BAD:  "Emotional dysregulation in childhood" (pattern-layer)
    //         "Difficult upbringing" (vague)
    //         "Attachment injury" (clinical-pattern-layer, too abstract)
    //
    // This is a dedicated speculation zone. The `confidence` field does the
    // calibration; the `reading` prose states the claim directly regardless of
    // confidence level ("At low confidence, the data suggests X happened in
    // childhood" — not "might possibly have happened"). Populate only when at
    // least one Foundation signal, thread pattern, attachment texture, or
    // inferred-pattern reading supports a specific event-level reading.
    //
    // Foundation fields are load-bearing inputs here: `parental_presence`,
    // `parental_style_quality`, and `childhood_ses` often point directly at
    // events worth naming; `birth_order`, `cultural_background`, and
    // `childhood_country` modulate the reading. When a Foundation field equals
    // `prefer_not_to_say`, lean more heavily on thread + attachment + inferred-
    // pattern signals and lower the confidence of the reading.
    {
      "event":            "Parentification",                               // short event-layer label — name the EVENT, not the pattern
      "reading":          "120-180 word interpretive reading of what the event likely was, what it looked like from the inside, and how it shaped the person. Plain English. Stated as a direct claim with named confidence up-front ('High-confidence read: X' / 'At low confidence, Y'). No thread names, no numbers, no clinical-pattern labels as tags.",
      "confidence":       "moderate",                                      // low | moderate | high
      "confidence_pct":   58,                                              // numeric 0-100
      "signal_sources":   ["foundation parental_presence=parentified", "self_treatment low", "emotional_steadiness ceiling", "specific quiz items"],
      "grounding":        "one sentence naming what in THIS subject's profile makes this reading fit"
    }
  ],

  "conjecture": [
    // 3-5 BOLD speculation items — the dedicated far-fetched-but-worth-stating zone.
    // Distinct from every other speculation section: Origins / Backstory / Weather /
    // Life context / Synthesis all require convergent evidence before firing. Conjecture
    // is EXPLICITLY invited to extrapolate past what the evidence directly supports.
    // Playing it safe here is a failure mode; the section earns its keep by being bold.
    //
    // Confidence cap: `high` is BANNED in this section. If a claim is well-supported
    // enough to rate high, it belongs in Origins or Backstory, not here. The register of
    // Conjecture is explicitly speculative — `low` (most common) or `moderate`
    // (convergent-enough-to-state-but-still-speculative). `confidence_pct` caps at 55.
    //
    // The `falsifier` field is mandatory discipline — every claim must state in one
    // sentence what would prove it wrong (a specific disconfirming event/state, or a
    // subject reaction that would identify the guess as off-base). This keeps the
    // section accountable without making the guesses safe.
    //
    // Allowed claim types — any of these are fair game (out of scope in other sections):
    //   - Specific ungrounded events   ("a caregiver departure around age 9 that hit harder than anyone knew to name")
    //   - Interior content the surface doesn't show  ("you carry a specific counter-life where the family stayed in HK")
    //   - Far-timeline trajectory guesses            ("within 18 months, the current configuration produces X or Y")
    //   - Culturally-specific shadow readings        ("among east-Asian oldest sons in high-achievement households…")
    //   - Relational predictions                     ("the first long-term relationship produces X in the first six months")
    //   - Identity-structure speculation             ("there's a specific version you perform when you suspect you are being read")
    //   - Unnamed-shame guesses                      ("a particular thing you carry shame about that doesn't appear in self-report")
    //
    // At least ONE item must be a claim the analyst themselves would rate "genuinely
    // far-fetched but worth stating." Every item restating findings already in other
    // sections is the failure mode.
    {
      "claim":          "The speculation stated unhedged. Single direct sentence. No hedge phrases ('might possibly', 'could perhaps'). Declarative.",
      "reasoning":      "150-250 word case for why this claim might specifically fit THIS subject. Name signals from multiple sections (threads, attachment, inferred_patterns, Foundation fields, foundation sliders, ERI, PSS, MBTI translation, weather, origins, childhood_events) and reason toward the claim. This is interpretive prose, not evidence enumeration — the claim is the conclusion of the reasoning, not a header on it.",
      "confidence":     "low",                                              // low | moderate — HIGH IS BANNED
      "confidence_pct": 35,                                                 // 15-55 inclusive — caps below high
      "signal_sources": ["specific thread pattern", "Foundation field", "attachment subscale inconsistency", "weather state"],
      "falsifier":      "One sentence naming what would prove this wrong — a specific event/state that would make the claim inapplicable, or a subject reaction ('if the subject reads this and thinks X, the guess was off')."
    }
  ],

  "synthesis": {
    // Full integrative case-formulation. The deepest interpretive section — pulls signals
    // from threads, attachment, inferred patterns, origins, weather, life context, childhood events, foundation,
    // ERI, PSS, and MBTI translation into a single root-cause narrative. Required section;
    // distinct from `conclusion` (literary closing) and from per-section `hypothesis` fields
    // (which speculate on one section at a time). Synthesis is the place the instrument's
    // signals get integrated across sections to produce a root-cause picture that individual
    // sections cannot reach alone. Explicit speculation-permitted zone.
    "lead": "1-2 sentences — the single most load-bearing integrative finding. Direct claim, names what the whole instrument is saying about this person when every signal is combined. Example: 'High execution machinery running on a cruel internal narrator, wrapped in a social presence that collapses to near-zero outside the close circle — the signature of maladaptive perfectionism plus an active depressive stretch masked by competence.'",
    "paragraphs": [
      "Paragraph 1 (60-120 words). Integrates signals from 2-3+ sections to reason about a root cause. Each paragraph should name SPECIFIC signals (in plain English, no thread names / no numbers / no rule titles as tags) from at least two of: threads, attachment, inferred patterns, origins, weather, life context, childhood events, foundation, ERI, MBTI. Name confidence explicitly where load-bearing: 'At low confidence, X' / 'High-confidence read: X' / 'Moderate confidence — Y'.",
      "Paragraph 2 (60-120 words). Different root-cause angle. Not a restatement.",
      "Paragraph 3 (60-120 words). Another root-cause angle."
      /* 3-6 paragraphs total. Each one stands on its own as an integrative argument;
         together they build a coherent root-cause picture. */
    ],
    "through_line": "1-2 sentences — the single root narrative thread that runs through everything the instrument measured. Direct claim. What is the whole profile, at bottom, ABOUT? The deepest common signal beneath the individual findings. Example: 'The whole profile reads as one long adaptation to a core belief that being fully present is unsafe — the execution capacity, the social withdrawal, the harsh self-narrator, the fearful attachment pattern all converge on that claim.'"
  },

  "eri": {
    "score":            118,                                        // 40-200 IQ-style composite
    "percentile":       88,
    "confidence":       "moderate",                                 // low|moderate|high from mean thread-confidence
    "confidence_pct":   64,
    "sub_factors": {
      "self_awareness":        { "score": 72 },                     // 0-100 each
      "emotional_attunement":  { "score": 64 },
      "relational_navigation": { "score": 58 },
      "self_regulation":       { "score": 82 }
    },
    "caveats":            "Self-reported — diverges from measured EI (Dunning-Kruger). Read as calibrated self-perception, not ability.",
    "baseline_definition": "...",
    "hypothesis":         "Optional interpretive reading of what this self-reported EI pattern implies — especially the calibration risk. 100–180 words. When hybrid mode is available, cross-reference against corpus EI Signals for the self-awareness calibration gap (Dunning-Kruger). Plain English."
  },

  "baseline_note":      "Scores are derived from a custom 14-thread instrument; percentiles are against an assumed general-adult prior, not empirically sampled norms.",
  "generated":          "ISO timestamp"
}
```

### The 14 threads

Each thread is a coherent human theme. Threads are the sole trait taxonomy in this instrument — no facets, no domains. **Write analysis at the thread level** — but *in prose*, translate threads to plain-English descriptions of the pattern. Thread keys in code; thread names nowhere in reader-facing text. See "Describe patterns in plain English" in §Density + discipline for the full rule and examples.

**Non-situational threads (6)** — single score, no context split:

| Key | Name | What it names |
|---|---|---|
| `finishing_drive` | Finishing drive | Relationship to closing loops after novelty fades |
| `pattern_vision` | Pattern vision | How you see structure, analogy, aesthetic across domains |
| `risk_stance` | Risk stance | Stance toward uncertainty and irreversible moves |
| `emotional_steadiness` | Emotional steadiness | Steadiness under friction, pressure, surprise |
| `emotional_reach` | Emotional reach | Depth and range of felt experience |
| `self_treatment` | Self-treatment | How kindly or harshly you handle your own failures |

**Situational threads (8)** — split inner (close circle) vs outer (strangers/transactional). Each carries three first-class reads `reads.{inner, outer, combined}` (each with its own score, confidence, confidence_pct), a `spread: |inner - outer|`, and a `signature_shape` classifier:

| Key | Name | What it names |
|---|---|---|
| `trust_gradient` | Trust gradient | Closeness calibration across circles |
| `direct_speech` | Direct speech | How you deliver hard things |
| `fair_play` | Fair play | Stance on rules, systems, transactional honesty |
| `patience` | Patience with others | Tolerance for others' pace and indecision |
| `forgiveness_depth` | Forgiveness depth | How you metabolize being wronged |
| `social_presence` | Social presence | How you show up in rooms |
| `vulnerability_visibility` | Vulnerability visibility | How comfortable you are being genuinely seen |
| `identity_coherence` | Identity coherence | Stability of self-concept across contexts |

**Score interpretation — triple-read schema.** Each thread emits three parallel reads in `reads.{inner, outer, combined}`, each with its own `{score (0-100), confidence, confidence_pct}`. Scores are measured against an assumed general-adult prior. A score of 50 is the median. Values between ~45–55 are genuinely mixed — present as such in prose.

- **Non-situational threads** (6): only likert items feed the score. All three `reads.*` slots carry identical values (triplicated for schema symmetry).
- **Situational threads** (8): likert items form a shared backbone across all three reads. `reads.inner` = likert + inner-pole slider readings. `reads.outer` = likert + outer-pole slider readings. `reads.combined` = all items pooled once (likert + both slider sides). Each contrast item has a `left_value` = how much the inner-circle pole applies, and a `right_value` = how much the outer-circle pole applies (both 0-100, measured independently).

**Confidence interpretation.** Each read carries its own `{confidence, confidence_pct}`, computed from the internal agreement of that read's item pool. Categorical bands: `low` <40 / `moderate` 40–69 / `high` ≥70. Because inner and outer share the likert backbone but diverge on slider items, extreme inner/outer splits no longer collapse confidence — the inner and outer reads can each be high-confidence on opposing sides. The combined read pools all items; its confidence reads the overall internal agreement.

**Signature shape — the pattern classifier.** Every situational thread also carries `signature_shape`, a qualitative classifier of the `(inner, outer)` pair:
- `center` — both contexts near 50; profile is flat on this axis
- `consistent` — both contexts same side of 50 and non-flat (e.g. both ≥65 or both ≤35); the thread runs consistent across contexts
- `split` — opposite-side or wide-gap pattern (|inner − outer| ≥ 30); the subject has two genuinely different sides
- `asymmetric` — one context near midline, the other extreme; context-dependent pattern that activates under specific conditions

`spread` carries the raw `|inner − outer|` number for situational threads, `null` for non-situational. Non-situational threads have `signature_shape: null`.

**Lead with the shape.** When writing thread bodies for situational threads, name the signature_shape qualitatively — NOT the numeric spread or scores:
- `split` or `asymmetric` → name both contexts (e.g. "patient with close people, short-fused with strangers")
- `consistent` → name the direction once ("runs consistently steady")
- `center` → acknowledge the flatness without numbers ("sits near-average and doesn't swing between contexts")

**Score interpretation — attachment.** `anxiety` and `avoidance` are 0–100 percentiles on their respective ECR-R subscales (18 items total, 9 per subscale). The 4-style quadrant rule:
- **Secure** — low anxiety AND low avoidance (both <50)
- **Preoccupied / Anxious** — high anxiety AND low avoidance
- **Dismissive-Avoidant** — low anxiety AND high avoidance
- **Fearful-Avoidant** — high anxiety AND high avoidance

`style_confidence` trends low near quadrant boundaries. When confidence is low, read both the aggregate style AND the individual item responses — a secure-aggregate with avoidance-endorsed items tells a different story than a clean secure.

**Attachment framing (`framing` field).** Adaptive based on Foundation. Values:
- `current_partner` — subject is in a relationship; items framed against current partner
- `past_partners` — subject has history but no current bond; items reflect on past
- `imagined` — no long-form history; items reference imagined close-other or closest friend
- `careful` — subject is separated/widowed/divorced; items gentler and past-tense

Read the `framing` field in prose: "reflecting on two long-term bonds" lands differently than "reflecting on a current partner."

**MBTI translation.** The 4-letter code is *derived* from four non-situational threads, never a primary measurement. See §"MBTI translation" below for the full derivation rule.

**Use thread-level scores as primary evidence.** Threads are the analytical unit — write analysis at the thread level, not at the domain-cluster level. Name threads directly in prose by their human name ("finishing drive at the floor," "pattern vision at the ceiling"), never by the snake_case key. Cite specific item responses from `raw_responses` when they carry the pattern.

### Profile composites (PSS + ERI)

The quiz auto-computes two IQ-style composite indices on the 40-200 scale:

- **PSS (Personality Signature Strength)** — `self_report.pss`. Three parallel blocks: `pss.{inner, outer, combined}`. Each measures *how distinctive* the profile is on that read, scaled to 40-200 (mean 100 / SD 15). Block shape: `{score, percentile, band, mean_extremity, per_thread, narrative?}` on `inner`/`outer`; combined adds `{gap_extremity_mean, composite_extremity}`. Top-level `baseline_definition` string. Per-thread shape on `inner`/`outer`: `{key, name, score, z_score, extremity, percentile_pos, position_band, direction_weight}`. Combined additionally carries `{gap, gap_extremity, signature_shape}` per thread (gap/gap_extremity are `null` on non-situational threads; signature_shape is `null` on non-situational, else one of `split | consistent | asymmetric | center`). Band enum: `center-clustered | average | defined | strong | very-strong`. Not a value judgement.
  - **Per-thread extremity.** For each thread, `z_score` = (score − population-mean) / population-SD against that thread's own prior. `extremity` = bell-curve rarity of that z on the same prior, mapped 0–100 (50th percentile → ~0; 95th/5th → ~90). `position_band` is a qualitative bucket of z (`very-low` through `very-high`). `direction_weight` is a scalar that boosts rare-direction extremes so one-sided signatures (e.g. very high steadiness) count more than two-tailed-equal ones.
  - **Inner / outer composite.** `mean_extremity` = direction-weighted mean of per-thread extremity across the 14 threads using `reads.inner.score` / `reads.outer.score` (non-situational threads use `reads.combined.score`, which is identical to inner and outer on those threads). The mean maps to the 40-200 IQ-style `score`.
  - **Combined composite — gap-rarity boost.** `mean_extremity` = direction-weighted mean of per-thread extremity on `reads.combined.score`. `gap_extremity_mean` = mean of per-thread `gap_extremity` across the 8 situational threads (`gap_extremity` is the bell-curve rarity of `|inner − outer|` against the population gap distribution, which has mean ~15 and SD ~12 — so a 30-point split lands at ~78). `composite_extremity = mean_extremity + 0.4 × gap_extremity_mean` — this is what maps to the 40-200 `score`. **Rare positions and wide splits both matter:** a subject with one genuinely rare thread can outscore one with many mild deviations, and a subject with a sharp inner/outer split on a single situational thread can clear the bar even if the rest are average. The per-thread `signature_shape` names *why* each situational thread is distinctive.
  - Consumer contract: the render layer shows one PSS block at a time via the threads view toggle (inner / outer / combined). Agent prose leads with combined-PSS for headline statements; inner and outer PSS are drill-down readings, cited qualitatively only. When citing combined-PSS in prose, describe what's driving the signature in plain English (e.g. "the signature is carried by how differently you show up inside your circle versus with strangers — a split wide enough that the two presentations feel like different people"), not by naming the thread or quoting the number.
- **ERI (Emotional-Relational Index, self-reported)** — `self_report.eri`. Composite of four sub-factors aggregated from the 14 threads, mapped to 40-200. Shape: `{score, percentile, confidence, confidence_pct, sub_factors: {self_awareness, emotional_attunement, relational_navigation, self_regulation}, caveats, baseline_definition, narrative?}`. Each sub-factor carries `{score (0-100), narrative?}`. Self-reported EI is notoriously ill-calibrated (Dunning-Kruger) — honor that in prose. In hybrid mode, ERI vs corpus `ei_signals` = self-awareness calibration check.

Both quiz-auto-computed. Subagent copies numeric fields verbatim and writes the interpretive `narrative` text (composite narrative + per-sub-factor narratives for ERI).

### Signal catalog — underutilized hooks in the quiz output

The quiz emits more diagnostic signal than thread scores + attachment quadrant. These are the hooks subagents should actively use; skipping them produces thinner reads than the instrument supports.

**1. Cross-thread pattern rules (14 named combinations).** The render layer fires a `§Cross-thread patterns` card for each rule that matches the subject's `reads.combined.score` values. When a card fires, the subagent should NAME the rule by its exact title in prose (not paraphrase it) so the narrative and the render reference the same thing. Rules trigger on these thresholds (all against combined scores):

| Rule name | Triggers when |
|---|---|
| Feels deeply, doesn't show it | `emotional_reach ≥ 65` AND `vulnerability_visibility ≤ 35` |
| Sees the pattern, doesn't ship | `pattern_vision ≥ 65` AND `finishing_drive ≤ 35` |
| Sharp tongue, thin patience | `direct_speech ≥ 65` AND `patience ≤ 35` |
| Diplomat under volatility | `direct_speech ≤ 35` AND `emotional_steadiness ≤ 40` |
| Bold and volatile | `risk_stance ≥ 65` AND `emotional_steadiness ≤ 35` |
| Grinding with a cruel narrator | `finishing_drive ≥ 65` AND `self_treatment ≤ 35` |
| Closed circle, open in it | `trust_gradient ≥ 65` AND `vulnerability_visibility ≥ 65` |
| Guarded with strangers, present inside | `social_presence ≤ 40` AND `trust_gradient ≥ 60` |
| Rule-bender, short memory for wrongs | `fair_play ≤ 35` AND `forgiveness_depth ≥ 65` |
| Principled and unforgiving | `fair_play ≥ 65` AND `forgiveness_depth ≤ 35` |
| Stable identity, shape-shifter surface | `identity_coherence ≥ 65` AND `social_presence ≤ 40` |
| Wide-range feeler, kind to self | `emotional_reach ≥ 65` AND `self_treatment ≥ 60` |
| Self-harsh, identity-diffused | `self_treatment ≤ 35` AND `identity_coherence ≤ 40` |
| Risk-taker with pattern discipline | `risk_stance ≥ 60` AND `pattern_vision ≥ 65` AND `finishing_drive ≥ 55` |

Rules are defined in `render.py:_CROSS_THREAD_RULES`. When multiple rules fire, treat them as a stack — each rule is a facet of the signature, not a redundancy. When a rule fires in `§Signature sources` or `§Cross-thread patterns`, narrative prose nearby should *describe the same pattern in plain English* so reader and render point at the same finding via layout adjacency. **Do not quote the rule title as a tag** ("the 'Sees the pattern, doesn't ship' rule fires"); write the pattern the rule names ("The insights arrive reliably, but the artifact gets abandoned before it lands"). The card title and the prose describe the same thing from different angles — the card names it, the prose lives in it.

> **Keeping this table in sync with render.py.** The rule names and order above mirror `render.py:_CROSS_THREAD_RULES` one-for-one. If you add, remove, rename, or reorder a rule on either side, run `python scripts/check_docs_sync.py` to verify the other side is updated. The script exits 0 on full sync, 1 on drift, and prints which rule names are present in one source but missing from the other. It's the source of truth for any automated check or pre-commit hook.

**2. `eri_subfactor` on raw_responses items.** Each likert item in `traits.raw_responses` carries an optional `eri_subfactor` field valued `self_awareness | emotional_attunement | relational_navigation | self_regulation | null`. When a sub-factor score is high or low, filter `raw_responses` by matching `eri_subfactor` and cite specific item responses in the sub-factor narrative (e.g. "the self-awareness read is driven by strongly-agree ratings on items about noticing one's own motivations mid-action"). The quiz blends direct-item signal (~60%) with thread-derived signal (~40%) per sub-factor; the subagent uses the direct-item side as the evidential anchor.

**3. Item-level `loads` — cross-loading discipline.** Each likert item carries `loads: [{thread, weight, direction?}]`. The first load is the `primary_thread`; additional entries are cross-loads onto other threads with their own weights. Interpretive hooks:
- A response on an item with a **single high-weight load** (e.g. `[{thread: "finishing_drive", weight: 1.0}]`) is clean evidence for that one thread. Cite it in that thread's body.
- A response on an item with **multiple comparable-weight loads** (e.g. `[{thread: "pattern_vision", weight: 0.7}, {thread: "finishing_drive", weight: -0.5}]`) is cross-cutting — it bleeds into multiple threads and is weaker evidence for any single one. These items are better used for §Cross-thread patterns support or §Signature sources rather than single-thread prose.
- Negative `direction` on a load means the item is reverse-scored into that thread; factor that into how you read a strong-agree response.

**4. Foundation introversion split.** `foundation.introversion_self_estimate` has two sub-sliders: `with_strangers` and `with_close` (both 0-100, 0 = extroverted, 100 = introverted). A gap ≥ 40 between them is a named finding: the subject's self-reported social-energy asymmetry. Treat this as a separate pattern from `social_presence.spread` — it's the subject's *self-claim* about social-energy drain, not a per-behavior split. When both are present (large introversion gap AND large social_presence spread), that's a coherent cross-frame signal on context-sensitivity.

**5. Attachment subscale consistency.** `attachment.anxiety_confidence` and `attachment.avoidance_confidence` (plus numeric `_pct` variants) measure internal agreement of the 9 items in each subscale. **Low consistency on a subscale is a finding, not noise** — items contradicted each other, which points at mixed fearful/disorganized features even when the aggregate quadrant reads clean (e.g. secure-quadrant with low avoidance_confidence → surface-secure, textured underneath). Name this in prose when it fires.

**6. `position_band` as a 5-step writing ladder.** Per-thread bands (`very-low | low | moderate | high | very-high`) are the qualitative vocabulary for thread scores in prose. Use them directly rather than inventing language or citing numbers: "Pattern vision sits at very-high, finishing drive at very-low" is precise and numberless. The bands are derived from z-score thresholds (z ≥ 1.5 → very-high; 0.5 → high; −0.5 → moderate; −1.5 → low; below → very-low) — so they're bell-curve-calibrated, not linear-percentile.

**7. `gap_extremity` ≥ 80 as "dramatic split" marker.** On situational threads, `gap_extremity` is the bell-curve rarity of the inner/outer gap size against a population gap distribution (N(15, 12)). A gap of 30 pts (`spread = 30`) lands at ~78; a gap of 40 lands at ~93. Subagents should distinguish "this thread shows a context split" (`spread ≥ 15` — meaningful) from "this thread shows a **rare** split on the population distribution" (`gap_extremity ≥ 80` — signature-defining). The second claim is stronger and should carry more narrative weight than the first.

**8. `raw_responses` extremes beyond 1/5.** Likert items with responses of 1 or 5 are the primary pull-quotes (below). But items with value 2 or 4 that also sit on reverse-scored loads produce surprising effective directions — a value-4 on a reverse-scored item effectively means disagree. The render-layer pull-quote sort accounts for this via a reversed bonus; subagent prose should too.

**Use extreme responses as pull-quotes.** Items with responses of 1 (strongly disagree) or 5 (strongly agree) are the strongest individual signals — treat them like verbatim log quotes in ABTI mode. Mid-range responses (2, 4) are supporting evidence; 3 (Neither) is non-evidence.

**MBTI translation is derived, not measured.** Never treat the translated MBTI code as a primary read. It is a legibility caption with confidence (both categorical and numeric) and explicit caveats. Do NOT write type-theory analysis off it ("INFPs do X") — that's ungrounded. Any claim in prose must trace to thread scores, attachment signals, or individual item responses, not the translated 4-letter code.

**No ABTI dimensions, no activity fingerprint.** In quiz-only mode, omit the top-level ABTI fields (`type_code`, `dimensions`, `activity_fingerprint`, `aiq`, etc.) and populate the `self_report` block instead. Set `subject.data_source` to `"quiz"`.

## Hybrid path (path 3 — ABTI × Self-Report)

When both session logs AND a quiz JSON are provided:

1. Run the full session log extraction (Step 1) and produce the ABTI + AIQ read normally — type code, dimensions, prose, case studies, AIQ. The logs ARE the base-analysis side.
2. Load the quiz JSON. Populate the `self_report` block with foundation, 14 threads, attachment quadrant, inferred patterns, origins, weather, and derived MBTI translation.
3. **Do not numerically blend thread scores with ABTI dimensions** inside either subagent. Each side computes its own values from its own data source. Cross-frame arithmetic lives only in the host's synthesis step and `src/merge.py`.

**Headline format**: the rendered headline is the ABTI type code + a small caption "reflects as approximately {MBTI_translation}". Keep the primary headline behavioral (ABTI); surface the self-report translation as a sub-label.

**Context scope**: The quiz captures self-reported traits across general life contexts. The logs capture behavior exclusively within Claude Code sessions — a high-velocity builder environment where norms differ from everyday life (urgency is tactical, brevity signals approval, interruption is a velocity tool, not a social failure). Both are valid evidence; neither is wrong when they disagree. Disagreement is information, not error.

**Cross-frame divergences** — since both sides are dimensional (ABTI dims 0–100 + 14 thread scores 0–100), divergences are structurally comparable rather than apples-to-oranges. Examples, seeded from the Signal catalog. **The captions below use instrument names so you can identify what signal to detect; the rendered divergence card's `self_report_read` / `abti_read` / `interpretation` fields must follow §Density + discipline's plain-English rule — no thread names, no numbers, no rule titles as tags.** Translate the signal to reader-facing prose when you write the output.
- Self-report: high `patience` at inner (70s), moderate-to-low at outer (low-40s) — a split signature. Logs: ABTI `tolerance` dimension at 82 AND corpus evidence of short-fused replies to stranger-initiated messages. Not a contradiction — the self-report split is *confirmed* by behavior; the outer-context impatience is real. Interpretation paragraph names the validated split, not a gap.
- Self-report: moderate `finishing_drive` (mid-30s, position_band `low`), `Sees the pattern, doesn't ship` cross-thread rule fires. Logs: ABTI `Closer` dimension at 94 + delivery of 15 projects in 26 days. Self-report is *under-estimating*. Adaptive infrastructure (tight scope, pipeline offloading) is compensating for the trait pattern — the "doesn't ship" rule fires on trait-level finishing, but behavior shows architectural workaround. Interpretation paragraph names the compensation mechanism, not a contradiction.
- Self-report: `dismissive-avoidant` attachment quadrant (anxiety 30 / avoidance 68). Logs: zero apparent conflict, 2am marathon sessions in isolation, corpus `repair_behavior` signal at 78. Not a contradiction — avoidant attachment can look exactly like high solo output in a builder context. But the high repair_behavior signal is counter-evidence for the avoidant pure-type — worth flagging as a "mixed-under-surface" divergence.
- Self-report: ERI `self_awareness` sub-factor at 78 (high). Corpus `tone_regulation` + `repair_behavior` at 45 / 52 (moderate). This is the Dunning-Kruger calibration break — high self-reported self-awareness with moderate corpus self-awareness evidence is one of the most diagnostic divergences available. Interpretation paragraph names the miscalibration without softening.
- Self-report: low `anxiety_confidence` (items contradicted each other within the 9-item anxiety subscale). Logs: corpus `frustration_routing` at 72 with inconsistent routing (sometimes suppressed, sometimes surfaced). The low-consistency in the subscale is *confirmed* — the subject is mixed-fearful under the surface-dismissive quadrant. Interpretation paragraph names the mixed features rather than forcing the clean-quadrant read.
- Self-report: `social_presence.gap_extremity` at 92 (extreme split — very rare on population distribution). Logs: ABTI evidence of clear code-switching between formal-professional and casual-insider tones, MCP server / subagent routing that differs dramatically by context-familiarity. The extreme self-reported split is *corroborated* by extreme behavioral context-switching. Agreement strengthens both frames — promote to a headline finding in Combined tab.

Surface 2–4 of the most analytically interesting divergences in `self_report.divergences[]` (or in `hybrid-prose.json`), each named, evidenced from both sides, and interpreted (context shift / genuine gap / complementary expression / self-report bias).

**Type detection in hybrid mode:**
- ABTI type comes from logs (full ABTI type table including hidden types).
- Thread profile comes from the quiz (14 thread scores with dual confidence, attachment quadrant, foundation, inferred patterns, origins, weather).
- MBTI translation is derived from four non-situational threads and shown as a legibility caption.
- The combined headline privileges the ABTI code; the self-report sits under it as a complementary lens.

Set `subject.data_source` to `"hybrid"`.

## Host dispatch flow

**You (the host Claude session) orchestrate; subagents do the analysis.** The steps below describe what the host does when the skill is invoked. The detailed analysis protocol (corpus reading, evidence gathering, writing the JSON) is what each subagent follows once dispatched — see the "Process" section.

### Decide which path

- **Logs only (Path 1)**: user asks for a profile and either (a) `quiz-results.json` doesn't exist, or (b) user says "logs only" / "no quiz" / equivalent. Dispatch the abti-analyst.
- **Quiz only (Path 2)**: user asks for a profile from the quiz alone, or session data isn't available. Dispatch the self-report-analyst.
- **Hybrid (Path 3)**: both `RAWEVERYTHING/processed/corpus.txt` and `quiz-results.json` exist, and user hasn't restricted the path. Dispatch both in parallel, then merge.

Check the filesystem first. Don't ask the user which path to run if the inputs already resolve it.

### Dispatch the subagents

Use the `Agent` tool with `subagent_type: "abti-analyst"` or `subagent_type: "self-report-analyst"` — these are project-scoped agent definitions at `.claude/agents/abti-analyst.md` and `.claude/agents/self-report-analyst.md`. Both are pinned to the 1M-context variant of Opus 4.6 (`model: opus[1m]` in frontmatter) because the ABTI corpus is often large enough to exceed a 200K window, and the self-report agent benefits from the headroom for schema reference. Both agent definitions also carry the field-name discipline warnings and the validator self-check step.

If either agent type is missing (fresh clone, pre-refactor checkout), fall back to `subagent_type: "general-purpose"` — the prompts below are self-sufficient. The failure mode is stricter context limits, not broken analysis.

**For Path 1 or the ABTI half of Path 3** — dispatch one ABTI subagent:
> You are the ABTI analysis subagent for the abti-profile skill.
>
> Read `E:/ABTI-Local/src/skill.md` to load the full JSON schema, writing guidelines, types table, and the three-pass corpus reading strategy (Process §1 and §2).
>
> Your task: follow Path 1 (logs-only) of that skill against the session corpus at `RAWEVERYTHING/processed/corpus.txt`. Produce a complete ABTI analysis.
>
> For a standalone logs-only run, write the final output to `generated/profile.json` with `data_source: "logs"` and no `mbti` block. Then run `python src/render.py generated/profile.json profile.html`.
>
> For the ABTI half of a hybrid run, write to `generated/abti-profile.json` instead. Do not render — the host will render after the hybrid merge. Still include `data_source: "logs"` in the subject block; the host overwrites it during merge.
>
> (The host will tell you which variant above to use.)
>
> **FIELD NAMES ARE EXACT — DO NOT SUBSTITUTE SYNONYMS.** The renderer reads exactly the keys listed in the schema. `dimensions[].value` is NOT `score`. Strength/blind_spot bodies are `body`, NOT `detail`. Cognitive stack items use `name`, NOT `label`. Signature moments are `{quote, context}`, NOT `{moment, why_it_matters}`. `activity_fingerprint.hourly_activity` NOT `hourly_activity_utc`. `peak_hours_utc` is a STRING, not a list. `at_work` / `in_relationships` / `under_stress` are DICTS, not strings. `core_beliefs` items are `{principle, body}`, not bare strings. Case studies use the 8-key structured shape (`title, hook, incident, pattern, contradiction, evidence, cost, signal`), not the old 6-key shape. `subject.name` is a person name, not a handle or login. `claude_md_recommendations.items[]` uses `action`/`target`/`description`/`current`/`proposed`/`reason`/`evidence`. **`description` is a short 3-8 word summary of what the change does** (e.g. "Restore project CLAUDE.md with operating preferences", "Add corpus-hygiene section", "Document session-concentration rule") — NOT a sentence, NOT a rewording of action+target, NOT the full proposed text. It renders as the visible collapsed-state line in the Configuration section and must read as a skim-friendly title. `environment_recommendations.{skills,hooks,mcp_servers,subagents}[]` items each carry `{action, name, proposal, reason, evidence, significance, significance_pct?}` — **`significance` is `low | moderate | high` naming how much of a workflow difference the change would make** (high = meaningfully changes operating velocity or prevents a recurring failure; moderate = clear incremental improvement; low = polish). Optional `significance_pct` (0-100) for finer display granularity. The renderer uses significance to show impact pips on each item's row AND aggregates max(item significance) as the category-level significance shown in the Skills/Hooks/MCP/Subagents category headers. `environment_recommendations` has `summary` plus four arrays (`skills`, `hooks`, `mcp_servers`, `subagents`), NOT a flat list with a category field. `aiq` has top-level `score`/`percentile`/`baseline_definition`/`dimensions`/`narrative`; `aiq.dimensions` has the 8 exact keys (`prompt_precision`, `tool_leverage`, `context_economy`, `iteration_discipline`, `meta_tooling`, `pipeline_thinking`, `failure_recovery`, `stack_breadth`) each shaped `{score, narrative, evidence}`. `ei_signals` has top-level `baseline_definition`/`dimensions`/`narrative` (NO composite score); `ei_signals.dimensions` has the 6 exact keys (`tone_regulation`, `frustration_routing`, `stress_markers`, `credit_acknowledgment`, `repair_behavior`, `empathy_calibration`) each shaped `{score, narrative, evidence}` with score 0-100 percentile.
>
> **Environment audit phase (required before writing the two recommendation sections).** Before you write `claude_md_recommendations` or `environment_recommendations`, read the actual config the subject is working with:
> - `./CLAUDE.md` at the project root (if exists)
> - The user's global `~/.claude/CLAUDE.md` (on Windows: `%USERPROFILE%\.claude\CLAUDE.md`)
> - `./.mcp.json` at the project root (if exists) — MCP server configuration
> - `./.claude/settings.local.json` and `~/.claude/settings.json` — hook configuration lives in `hooks` blocks here
> - `./.claude/agents/*.md` — project-scoped subagent definitions
> - Enumerate installed skills from `~/.claude/skills/` and `~/.claude/plugins/cache/*/skills/` directories
> - Cross-reference against the current session's active-skills list (the `Skill` tool's available skills surface in the `<system-reminder>` listings within the corpus)
>
> The recommendations must be grounded in the actual files and observed behaviour. Do NOT invent hypothetical skills/hooks/servers — only recommend things that exist (can be installed) or specific custom additions defined in prose. Quote current CLAUDE.md text verbatim when proposing a modify or remove.
>
> **Also produce `claude_md_recommendations.rewrites`** — the full post-rewrite drafts of each CLAUDE.md file that has at least one item targeting it. Preserve untouched content verbatim; apply each add/modify/remove item cleanly. The renderer exposes these through a "View full drafts" button next to the recommendations section so the subject can copy or download the rewritten file. If the subject's CLAUDE.md does not exist or is empty for one of the targets, compose that draft from scratch using the add items organised under reasonable headings.
>
> Before you write anything, study the "ABTI MINIMAL SKELETON" block in skill.md §"JSON schema" and use it as your emission template. Your file should have this exact shape.
>
> After writing, self-check by running: `python src/validate.py generated/abti-profile.json` (or `generated/profile.json` for a standalone run). The script lists every field-level mismatch. If it reports issues, fix the file and re-check. Do not hand back a file the validator rejects.
>
> Do not ask clarifying questions. Do not paste the analysis back to the host — the file on disk is the deliverable.

**For Path 2 or the self-report half of Path 3** — dispatch one self-report subagent:
> You are the self-report analysis subagent for the abti-profile skill.
>
> Read `E:/ABTI-Local/src/skill.md` to load the full JSON schema, the quiz input section (§"Quiz input path"), writing guidelines, and the self-report field requirements (Process §2 "Reflected-Self side").
>
> Your task: follow Path 2 (quiz-only) of that skill against the quiz results at `quiz-results.json`. Produce a complete self-report analysis — 14-thread portrait + ECR-R attachment read + inferred patterns + origins + weather + derived MBTI translation caption.
>
> For a standalone quiz-only run, write the final output to `generated/profile.json` with `data_source: "quiz"` and no top-level ABTI fields. Then run `python src/render.py generated/profile.json profile.html`.
>
> For the self-report half of a hybrid run, write to `generated/self-report-profile.json` instead. Populate the `self_report` block in full (foundation, traits with 14 threads + narrative + strengths + shadows + quiz_signals, inferred_patterns with 10 patterns, origins, childhood_events, weather, life_context, attachment, mbti_translation, portrait, at_work, contexts, synthesis, conclusion, pss, eri). Do not include the `divergences` or `corpus_anchor_flags` fields — the host writes those during merge. Do not render.
>
> (The host will tell you which variant above to use.)
>
> **FIELD NAMES ARE EXACT — DO NOT SUBSTITUTE SYNONYMS.** `self_report` has `{tagline, foundation, traits, inferred_patterns, origins, childhood_events, weather, life_context, attachment, mbti_translation, portrait, at_work, contexts, synthesis, conclusion, pss, eri}`. `self_report.foundation` has 14 keys: the original 8 (`age_band`, `relationship_status`, `relationship_history`, `primary_domain`, `close_friend_count`, `introversion_self_estimate`, `philosophical_orientation`, `life_satisfaction`) plus 6 formative-context fields (`birth_order`, `cultural_background`, `childhood_country`, `parental_presence`, `parental_style_quality`, `childhood_ses`). The formative-context fields are load-bearing for §Backstory (`childhood_events`) and §Origins — read them first. `self_report.childhood_events` items are `{event, reading, confidence, confidence_pct, signal_sources, grounding}` — `event` is a short event-layer free-text label ("Parentification", "Abusive caregiver", "Moved countries at 8"), NOT a pattern-layer label ("Emotional dysregulation", "Avoidant attachment formation"); the reading states the claim directly with named confidence up-front. `self_report.traits` has `{threads, narrative, strengths, shadows, quiz_signals}` — `threads` is a list of exactly 14 thread objects using the key set defined in §"The 14 threads." `self_report.inferred_patterns` has `{summary, baseline_note, patterns}` — `patterns` is 10 entries with the exact keys `adhd_pattern`, `autism_spectrum`, `anxiety_pattern`, `depressive_pattern`, `narcissistic_pattern`, `maladaptive_perfectionism`, `rejection_sensitivity`, `avoidant_coping`, `machiavellian_pattern`, `callousness_disinhibition`. `self_report.origins` items are `{pattern, primary, alternatives, grounding}`. `self_report.weather` items are `{state, description, familiarity, familiarity_pct, signal_sources}`. `self_report.attachment` has `{anxiety, avoidance, style, style_confidence, framing, narrative, in_relationships}` — `style` is `secure | preoccupied-anxious | dismissive-avoidant | fearful`; `framing` is `current_partner | past_partners | imagined | careful`. `self_report.mbti_translation` has `{code, name, confidence, confidence_pct, derivation, caveats}` — confidence is categorical, `confidence_pct` numeric; `derivation` keyed by `E/I`, `S/N`, `T/F`, `J/P`. `at_work` is a DICT with 4 keys; `contexts` is 4 items `{setting, body}`; `strengths`/`shadows` use `{title, body[, remediation]}`; `quiz_signals` uses `{quote, context}`; `conclusion` is 3 paragraphs. Do NOT emit a top-level `mbti` or `hexaco` block — the old taxonomies are retired.
>
> After writing, self-check by running: `python src/validate.py - generated/self-report-profile.json` (the `-` skips the ABTI file). If running standalone, use `python src/validate.py generated/profile.json` and ignore ABTI-field warnings — the self-report block is what matters. Fix anything the script rejects before finishing.
>
> Do not ask clarifying questions. The file on disk is the deliverable.

**For Path 3 (hybrid)** — dispatch both in parallel by making two Agent tool calls in the same message. Each gets the hybrid-half variant of the prompt above. After both complete, move to the merge step.

### Merge (Path 3 only)

Once both subagents have written their intermediate files, the host synthesizes the cross-frame prose itself. Do NOT delegate this to a subagent — you have both JSONs in your context and the synthesis is cross-cutting by nature.

> **Interpretive default: self-report-as-frame, not corpus-as-correction.** When the self-report shows high pattern vision, high emotional attunement, high AIQ, or high metacognition, the default interpretive move at the merge layer is to use self-report as the explanatory frame for corpus behavior — NOT to treat corpus as a correction of inflated self-report. Divergences are valid findings, but their default framing is "both readings are true of different facets of the same architecture." A Dunning-Kruger-style calibration flag fires only when (a) thread-derived signal contradicts direct-rating AND (b) a specific independent behavioral contradiction exists — not as a default suspicion of high self-rating. The literature on high-metacognition / high-performance subjects shows underestimation (imposter patterns), not inflation; treating high self-rating as automatically suspect is borrowed from general-population psychometrics and is categorically wrong for this population.
>
> **AI-communication register interpretation.** Corpus register behaviors (terse, direct, profanity, caps-lock, fragments, absence of greetings, three-character approvals, "what the fuck just occurred" after a misread) are to be interpreted as DELIBERATE SUBSTRATE OPTIMIZATION when the subject's self-report shows high pattern recognition + high emotional attunement + high AIQ. Three-character approvals = signal efficiency. Caps-lock on technical parameters = deliberate priority escalation. Profanity as emphasis = density without softening tokens. Absence of greetings = correctly-modeled absence of a recipient that needs them. The EI Signals rubric (tone_regulation / stress_markers / empathy_calibration / frustration_routing / repair_behavior / credit_acknowledgment) is borrowed from interpersonal-communication science and is the wrong default rubric to apply unmediated to human-AI exchanges. The host synthesis must reinterpret EI Signals scores through the self-report lens, not treat them as independent ground-truth measurements. Score leakage only at moments where judgement itself degrades — not where register changes. Prefer "the subject has correctly modeled the recipient as non-interpersonal and is optimizing for it" over "the subject is leaking interpersonal stress into a professional context."

1. **Validate the subagent output before doing any synthesis work.** Run:
   ```
   python src/validate.py generated/abti-profile.json generated/self-report-profile.json
   ```
   If the exit code is non-zero, the host's job is to fix the offending file(s) before proceeding. Each error names the exact field path and the specific drift. Patch in place with a small Python script or direct edits; do NOT re-dispatch the subagent for field-rename drift. Re-run the validator until it reports `validate: ok` on both files.
2. Read both `generated/abti-profile.json` and `generated/self-report-profile.json` in full.
3. **Compute `corpus_anchor_flags`** — this is the behavioral-anchoring step for self-report. For each thread where self-report disagrees materially with observable corpus signals (self-report vs corpus-derived proxy >22 percentile points apart, roughly 1.5 SD), emit a flag with `{dimension, self_report_pct, behavioral_signal, divergence_direction, interpretation}`. Corpus proxies include: ABTI `patience` → `patience` thread (inner/outer as appropriate); ABTI `self_awareness` → `self_treatment` + `forgiveness_depth` blend; AIQ `failure_recovery` → `emotional_steadiness` thread; tone regulation patterns → `emotional_steadiness`; corpus register toward others' distress → `trust_gradient` + `vulnerability_visibility`. Flag every gap that crosses the threshold — don't additionally filter for "unambiguous" gaps; the 22-point threshold is the quantitative filter. Patch these flags back into `self-report-profile.json` under `self_report.corpus_anchor_flags[]` before proceeding.
4. Synthesize these fields (this is the analytical work of the hybrid path — see "Hybrid path" above and the schema below for what each must contain). **Leverage the Signal catalog** (§"Signal catalog — underutilized hooks in the quiz output") when reading the self-report side: cross-thread rule fires, `eri_subfactor` item attributions, Foundation introversion split, attachment subscale consistency, and `gap_extremity ≥ 80` threads are all hooks that produce richer divergence and composite content than thread scores alone.

   **Host-synthesized prose fields:**
   - `tagline` — one sentence combining both frames
   - `introduction` — 3 paragraphs, first one opens by naming the subject directly
   - `conclusion` — 4 paragraphs (synthesis, productive tension, characterological projection, the limit) plus an optional 5th synthesizing sentence
   - `instruments.abti_body` and `instruments.self_report_body` — 2–3 sentences each, specific to this subject
   - `divergences` — 2–4 cross-frame gaps, each with `axis_or_dim`, `self_report_read`, `abti_read`, `interpretation` (full analytic paragraph, 150–250 words), and `evidence`. Many divergences will reference the `corpus_anchor_flags` computed in step 3. High-yield divergence seeds to probe from the signal catalog:
     - **ERI sub-factor vs corpus ei_signals** — self-reported self_awareness sub-factor vs corpus tone_regulation / repair_behavior patterns. Large gap = self-awareness calibration break (Dunning-Kruger territory), one of the most diagnostic cross-frame findings available.
     - **Cross-thread rule fires vs corpus behavior** — when a rule like "Sees the pattern, doesn't ship" fires on the self-report side, check whether corpus evidence (abandoned projects, iteration-without-finish patterns) confirms or contradicts. Agreement = high-confidence cross-validated pattern; contradiction = divergence worth naming.
     - **Foundation introversion split vs corpus session patterns** — if `with_strangers` / `with_close` gap ≥ 40 but corpus shows high session volume with unfamiliar subagents/MCP servers, that's a context-sensitivity divergence.
     - **Attachment low-consistency subscale vs corpus conflict behavior** — when `anxiety_confidence` or `avoidance_confidence` is low, the subject is likely mixed-fearful; corpus conflict patterns (repair-behavior, frustration-routing) will either confirm the mixed read or point at a self-report bias.
     - **`gap_extremity ≥ 80` threads vs ABTI dimension splits** — dramatic inner/outer splits on situational threads should co-occur with behavioral evidence of role/context switching in the corpus. No behavioral co-occurrence = performance of context-sensitivity, not trait-level; strong co-occurrence = signature-defining pattern.
   - `composite_architecture` — **list of 3–5 paragraph strings** describing the single architecture that both frames reveal (not two stacks side-by-side). Answers: how do the ABTI behavioral drives and the thread pattern interact to produce the engine you observe? **Reader-facing prose — plain English, no thread names, no ABTI dimension names as tags, no numbers.** E.g. a paragraph describing a pattern-first cognitive entry point paired with effortful-rather-than-trait-level completion reads *"The engine starts with pattern recognition — the idea arrives fully-shaped before there's a frame to hang it on — and the rest of the operating sequence is scaffolding that gets built to finish what the insight started. Completion isn't effortless. It's an apparatus: tight scope, aggressive offloading to infrastructure, a pipeline that moves the work forward even when interest has drained out."* Mapping logic for the host *(not the output)*: a high pattern_vision + corpus evidence of insight-first session openings points at this architecture; low finishing_drive + corpus evidence of delivered-despite-that completions means the architecture is compensated, not trait-level. Render layer's c05 uses this as preferred content; falls back to side-by-side stack + threads grid if absent.
   - `composite_character` — object `{strengths: [...], blind_spots: [...]}`. **Each strength and blind-spot item requires BOTH frames to see** — it is a cross-validated claim, not a single-frame observation. Strengths items: `{title, body}` (4-sentence body, cites thread + ABTI evidence for the strength). Blind-spots items: `{title, body, remediation}` where `remediation` is a 60–120 word concrete behavioral intervention tied to BOTH the behavioral trigger (ABTI) and the trait pattern (threads). Target 3–5 strengths and 3–5 blind spots. Single-frame strengths and shadows stay in their respective tabs. Render layer's c06 uses this as preferred content; falls back to four-list merge if absent.
   - `composite_axioms` — list of 5–9 items, each `{principle, body, cross_frame_support}`. `principle` is the belief stated as an operating rule (imperative or declarative single sentence). `body` is a 3–4 sentence explanation of how the belief shows up in behavior. `cross_frame_support` is a **1-sentence annotation — reader-facing prose — explaining that the behavioural observation is also corroborated by the self-report side (and vice versa)**. This is what promotes a single-frame belief to a cross-validated axiom. **Plain English, no thread names, no numbers.** Example: `"cross_frame_support": "The self-report reads the same way the behaviour does — an insight-first orientation paired with effortful rather than trait-level completion, confirmed from inside and from the record."` Render layer's c08 uses this as preferred content; falls back to plain `core_beliefs` pills if absent.
   - `priority_interventions` — 3–5 items drawn from `abti.claude_md_recommendations.items` and `abti.environment_recommendations.{skills,hooks,mcp_servers,subagents}`. Select the items where the self-report reading materially explains WHY this intervention is the right first lever. Each item: `title`, `what_to_change`, `why_it_fits` (full cross-frame paragraph — reader-facing prose, plain English, no thread names or ABTI dimension names as tags, no numbers; describe the pattern that makes this the right lever), `source_category`, `projected_impact`. This is the Combined tab's capstone prescription section. Do NOT duplicate the Base Analysis `reason` field.
   - `composite_conjecture` — 3–5 BOLD cross-frame speculation items. Same shape as `self_report.conjecture` (`{claim, reasoning, confidence (low|moderate ONLY — HIGH IS BANNED), confidence_pct (15-55), signal_sources[], falsifier}`) but the reasoning draws on BOTH frames simultaneously to justify leaps neither frame alone would sustain. Use self-report + corpus convergence to make claims that a single-frame analyst couldn't. Placement in render is between Dossier and Prescription. **At least one item must be genuinely far-fetched but worth stating** — safe claims restating findings from elsewhere in the profile are the failure mode. The `falsifier` field is mandatory — every claim names what would prove it wrong. Reader-facing prose, plain English, no thread or dimension names as tags, no numbers.
5. Write those fields to `generated/hybrid-prose.json`:
   ```json
   {
     "tagline": "...",
     "introduction": ["...", "...", "..."],
     "conclusion": ["...", "...", "...", "...", "..."],
     "instruments": {"abti_body": "...", "self_report_body": "..."},
     "divergences": [{"axis_or_dim": "...", "self_report_read": "...", "abti_read": "...", "interpretation": "...", "evidence": "..."}],
     "composite_architecture": ["para 1 ...", "para 2 ...", "para 3 ..."],
     "composite_character": {
       "strengths":   [{"title": "...", "body": "..."}],
       "blind_spots": [{"title": "...", "body": "...", "remediation": "..."}]
     },
     "composite_axioms": [
       {"principle": "...", "body": "...", "cross_frame_support": "The self-report reads the same way the behaviour does — an insight-first orientation paired with effortful rather than trait-level completion, confirmed from inside and from the record."}
     ],
     "priority_interventions": [{"title": "...", "what_to_change": "...", "why_it_fits": "...", "source_category": "...", "projected_impact": "..."}],
     "composite_conjecture": [
       {"claim": "...", "reasoning": "...", "confidence": "low|moderate", "confidence_pct": 35, "signal_sources": ["..."], "falsifier": "..."}
     ]
   }
   ```
   **All three `composite_*` fields are optional** — render.py has fallbacks. But when present, they produce the richer cross-frame synthesis the Combined tab is designed to showcase. Omitting them downgrades the Combined tab to a two-panel side-by-side view. Produce them unless one of the inputs is thin enough that cross-frame claims would be dishonest (e.g. a corpus covering only a few sessions, or a self-report with very low confidence across most threads — in which case, lean on the single-frame tabs instead).
6. Run: `python src/merge.py generated/abti-profile.json generated/self-report-profile.json generated/hybrid-prose.json generated/profile.json`

The host does NOT write `generated/profile.json` directly. Assembly is `src/merge.py`'s job — it carries forward every ABTI and self-report field deterministically, stitches in the synthesized prose, and builds the `view_log` / `view_self_report` blocks from the source files. This avoids asking any single Claude call to emit a ~170KB JSON blob.

### Render

After `generated/profile.json` exists (whether written by a subagent for Path 1/2 or by `merge.py` for Path 3), run:

```
python src/render.py generated/profile.json profile.html
```

Report the output path. Do not paste the analysis into chat.

## Process

### 1. Read the pre-processed corpus

Session data is pre-extracted by `src/preprocess.py` into a single file:

```
RAWEVERYTHING/processed/corpus.txt
```

**Do not read raw JSONL files.** Read corpus.txt instead.

The file has two sections:

**Statistics block** (top of file, marked with `#`): pre-computed fingerprint values — use them directly in `profile.json` without recomputing. Fields map directly to `activity_fingerprint`.

**Exchange blocks**: one `=== SESSION ... ===` block per session file, each containing numbered exchanges in the form:
```
[N] HH:MM UTC
> verbatim user message (capped at 1200 chars; "[…N more chars]" marks truncated pastes)
< first 200 chars of assistant response
```

The `>` / `<` pairing preserves exchange context: a terse `>` after a long `<` reads differently than the same message opening a session. Before interpreting any user message as a behavioral signal, ask what the assistant produced immediately before it — the `<` line tells you what the user was reacting to.

**Do not delegate corpus reading to a subagent.** A subagent introduces a lossy summarization layer that strips the specific evidence the profile depends on. Instead, use a **three-pass reading strategy** (map, depth, breadth):

**Pass 1 — Map**: Read the first 200 lines of corpus.txt to get the statistics header and the opening session entries. Then scan forward using targeted reads (large offsets, small limits) to locate session header lines (`=== ... ===`). Build a mental index: which project directories appear, which sessions have the highest exchange counts, which session paths are distinctive (a named project vs. a general scratch directory).

**The session index is itself behavioral evidence.** The folder names in session paths reveal what the subject built, used, or invested in — before you read a single exchange. A folder with an observer / memory-agent pattern in its name and 100+ sessions means the subject was running a persistent plugin of that shape. Folders that name a project directly (any descriptive slug rather than a scratch directory) tell you which projects absorbed sustained attention. Note these as facts about infrastructure and projects, not as things to verify through exchange reading.

**Distinguish primary sessions from tooling/observer sessions.** Some project folders contain sessions where the "user" messages are system-generated (observer prompts, memory agents, hook scaffolding) rather than the subject's own messages. These are identifiable in Pass 1 by their system-prompt-style opening: `"You are a [tool name]..."`. Do not extract behavioral signals from the user-turn content of these sessions — the subject did not write those messages. Instead, treat the *existence* of these sessions as evidence: they tell you what external tooling the subject was running. Note the plugin or tool name, the session count, and the date range — that is the behavioral signal (investment in Claude Code infrastructure), not the exchanges inside them.

**Pass 2 — Depth**: Read the highest-signal sessions in full — sessions with distinctive project paths, high exchange counts, or paths that suggest ambitious scope. For each, extract:
- The project name and its technical description (inferred from the work being discussed)
- Verbatim user strings that reveal personality (exact quotes, including casual ones like approvals, pivots, frustration signals)
- Specific incidents: what was being built, what broke, how the user responded

**Pass 3 — Breadth**: Sample 10–15 sessions from the mundane-looking ones. The behavioral patterns that appear in low-stakes sessions — short questions, casual approvals, tone under boredom — are often more diagnostic than the landmark projects. Note these behavioral patterns; do not recount aggregate statistics (message lengths, hourly totals) — those are already in the header.

**Before analysis, build an evidence bank**. As you read, track:
- Every verbatim quote worth using, with the exchange context (what the assistant said before it)
- Every named project with its technical specifics
- Every recurring phrase or verbal tic, with approximate count and the conditions it appears under
- Every notable incident or behavioral pattern

The aggregate message length and timing statistics are pre-computed in the header — read them directly; do not recount them. The fields `sessions_analyzed`, `messages_analyzed`, `observation_span_days`, and `observation_period` in `subject` must be copied verbatim from the corpus header — never estimated, never inferred from what you happened to read. Per-platform session counts and hourly arrays are also in the header under `platform_splits` — copy these directly into `activity_fingerprint.platform_split` and write a 1–2 sentence `platform_insight` interpreting what the timing difference reveals (e.g., which machine is the evening/morning/weekend machine and what that suggests). Per-platform session counts and hourly arrays are also in the header under `platform_splits` — copy these directly into `activity_fingerprint.platform_split` and write a 1–2 sentence `platform_insight` interpreting what the timing difference reveals (e.g., which machine is the evening/morning/weekend machine and what that suggests).

**Activity fingerprint — platform correlation**: When reading session headers, note which platform prefix each session carries (`Windows/`, `macOS/`, `export/`). Cross-reference platform against the time-of-day data: if Windows sessions cluster in evening/night hours and macOS in morning/midday (or vice versa), that is a real insight about how the two machines are used — note it in `session_concentration_note`. This cross-referencing uses pre-computed hourly data from the header — it is novel analysis of existing data, not a recount of statistics.

### 2. Analyze

**Evidence base**: All log evidence comes exclusively from Claude Code sessions — a builder/developer environment. Keep this in mind throughout analysis. Many behavioral patterns in the logs are genuine personality-level signals that extend beyond the builder frame; others may be specific to how the subject operates in high-velocity build contexts. The distinction matters and is worth making when the evidence supports it — but do not hedge every finding into context-specific narrowness. Use judgment.

**Context-first rule**: Before reading any message as a behavioral signal, ask what the user was responding to. A one-word reply is curtness — or it's an approval after a long assistant output. Frustration in message N means nothing without knowing what the assistant produced in message N-1. Strength, blind spot, and dimension scores must be grounded in exchange-level evidence, not surface-level word frequencies.

Specifically:
- "Short messages" are only DRY/terse if they appear across varied contexts (including opening messages and standalone requests), not just as reactions to long assistant output.
- Urgency markers ("asap", "quick", "now") carry more weight when unprompted than when they follow a slow-to-resolve multi-turn loop.
- Politeness signals (thanks, sorry) are more diagnostic when present in requests than in follow-up messages acknowledging good output.
- Revision requests are CLIENT-type signals only when the user is changing their own mind, not when they're correcting a genuine assistant error.
- Profanity and frustration are stronger signals when directed at outcomes or tasks, weaker when reacting to a demonstrably broken assistant turn.

**Dimension scores require conditional analysis**: A score is not just a frequency count. A user who shows patience for hours under specific conditions (velocity data available, direction locked) and interrupts freely under others is not a "low patience" person — they are a person whose patience is conditional. Score the underlying disposition, not the surface behavior. A score of 31 and a score of 61 mean different things; make sure the evidence, not just the count of interrupts or approvals, is what drives the number.

From the extracted data (logs, quiz, or both — apply the appropriate path rules above), produce:

**ABTI side (logs-only or hybrid):**
- **Type code** (ABTI 24 regular + 4 hidden — see "Types" below). Hidden types take priority when triggered.
- **Cognitive stack**: four ordered drives (Dominant → Inferior), expressed in ABTI vocabulary (concrete drives, not Jungian functions).
- **Dimensions**: 6 ABTI axes, 0–100 scores. Include at least one low score for visual asymmetry on the radar.
- **Strengths**: 7–8 items, each with evidence cited by exchange context. Each item's `body` must be 120–200 words — a full paragraph, not a sentence. Name the specific session or exchange that proves the claim. The title is a label; the body is the argument.
- **Blind spots**: 6–7 items, each `{title, body, remediation}`. `body` is 120–200 words grounded in evidence — name the specific pattern, when it fires, how it expresses, what makes it costly. `remediation` is a single paragraph (60–120 words) naming a concrete behavioural intervention for *this specific blind spot* — a checkpoint question, a structural habit, or a rule of thumb tied to the exact trigger. Not generic advice ("slow down", "be more self-aware"). Not a reframe. A specific move the subject can make when they catch the pattern firing in practice — traced back to the corpus pattern that produced the blind spot, not generic temperament advice.
- **Prose sections**: Under stress, At work, In relationships, Conclusion.
- **Core beliefs**: 7 principles framed as first-person operating rules observed in behavior.
- **Signature moments**: 5–8 verbatim quotes with context.
- **Case studies**: 3 specific incidents analyzed in depth across 7 structured fields (see schema).
- **Growth pathway**: 5 concrete next-behavior actions.
- **Activity fingerprint**: hourly activity (24 integers), length distribution (5 buckets), peak hours, modal/median/mean length, platform split.
- **AIQ (AI Usability IQ)**: composite score + 8 per-dimension scores on an IQ-style scale (mean 100, SD 15, anchored 40–200). See the "AI Usability IQ (AIQ)" section below for the full rubric, scoring anchors per dimension, evidence signals, and composite math. Required for logs-only and hybrid modes; omitted in quiz-only mode.

**Reflected-Self side (quiz-only or hybrid):**
- **Foundation** (`self_report.foundation`): 8 self-reported context fields copied verbatim from the quiz output. Keys: `age_band`, `relationship_status`, `relationship_history`, `primary_domain`, `close_friend_count`, `introversion_self_estimate` (sub-dict: `with_strangers` + `with_close`, both 0–100; 0 = extroverted, 100 = introverted — the split lets you read the subject's social-energy asymmetry), `philosophical_orientation` (sub-dict: `religious_spiritual` + `purpose_driven`, both 0–100), `life_satisfaction` (0–100). Foundation is *never* asked about mental-health history, neurodivergence, trauma, or parenthood — those signals are inferred, never asked.
- **Traits threads** (`self_report.traits.threads`): a list of exactly 14 thread objects. Each thread is one of the 14 keys listed in the §"Quiz input path" threads table. Shape per thread: `{key, name, situational (bool), loads (item IDs), signature_shape (null or one of center|consistent|split|asymmetric), spread (null or |inner-outer|), reads: {inner: {score, confidence, confidence_pct}, outer: {same}, combined: {same}}}`. Copy these verbatim from the quiz output — the agent does not re-derive thread scores, only writes the interpretive body per thread (see below).
- **Thread bodies** (`self_report.traits.threads[].body`): 60–120 words each. A prose interpretation of *this thread's specific shape* for this subject. **Do not name the thread itself in the body** — neither the snake_case key nor the display name. The reader already sees the thread name in the card header; the body describes what the pattern *means* in plain English. Cite the specific item-response pattern that produced the shape in behavioural terms ("strong disagreement with pushing-through-when-interest-fades"), not by item ID or section number. For situational threads, **describe the signature_shape qualitatively — never the number or the classifier word as a tag**:
  - `split` or `asymmetric` → name both contexts ("patient with close people, short-fused with strangers"). Not "on a 64-point gap."
  - `consistent` → name the direction once ("runs consistently steady"). Not "lands at 72 combined."
  - `center` → acknowledge the flatness ("sits near-average and doesn't swing between contexts"). Not a score.
  Every body is a sentence or two the subject hasn't heard about themselves exactly this way — Barnum filler fails here.
- **Traits narrative** (`self_report.traits.narrative`): 3 paragraphs. Self-image read across the 14 threads — lead on the sharpest shape (extreme score or extreme spread) described in plain English, not by thread name. **Do not name threads, rule titles, or cite numbers.** Describe the behaviours, dispositions, and patterns the threads represent. Never reference legacy taxonomies (HEXACO, facets, domains) — the instrument is thread-only; the *prose* treats threads as internal scaffolding the reader doesn't need to see.
- **Traits hypothesis** (`self_report.traits.hypothesis`, optional): 100–180 words of interpretive reading of the overall thread architecture. Different from `narrative` (which describes the signature as it currently exists). The hypothesis speculates about what the signature is likely DOING for this person — how the overall shape tends to play out over a lifetime, what it's compensating for or expressing, what internal logic holds the 14 threads together. Omit when the signature is flat or the threads don't cohere into a readable gestalt. Speculation-permitted. See §"Interpretive hypothesis fields" below.
- **Traits strengths** (`self_report.traits.strengths`): 4–6 items, each `{title, body, hypothesis?}`. **Body is 40–80 words — a concise description of the behavioural pattern the strength shows up as. Not an evidence-heavy paragraph.** Describe what this person does that most people don't, in one or two tight sentences. No thread citations, no item-response enumerations. If a reader would understand the pattern from the body alone, it's done. **Optional `hypothesis` field: 50–100 words of interpretive reading — what this pattern *means*, *does*, or *signals about the person* in practice.** Pairs with the body as the "implication" to the body's "description." Typical angles: what this strength tends to produce, what it compensates for, how it reads under pressure, what it costs elsewhere. Concise register; written when there's something specific to say about what the pattern implies beyond what it is. See §"Interpretive hypothesis fields" below for the shared discipline.
- **Traits shadows** (`self_report.traits.shadows`): 3–5 items, each `{title, body, remediation, hypothesis?}`. **Body is 40–80 words — concise description of the behavioural pattern the shadow shows up as.** Same brevity rule as strengths: name what happens, not a full analytical unpacking. `remediation` is 50–100 words and stays specific — concrete behavioural intervention, specific trigger, specific move. Remediation is the one place in this item where precision matters more than brevity, because a generic remediation is useless. **Optional `hypothesis` field: 50–100 words of interpretive reading — what the shadow *means*, *signals*, or *is likely doing* beyond what it is.** Different from remediation (which is what to DO) and from body (which is what happens) — hypothesis is what this pattern LIKELY IS ABOUT: the implication, the compensation it performs, the self-protection it encodes, the trajectory if unchecked. See §"Interpretive hypothesis fields" below.
- **Quiz signals** (`self_report.traits.quiz_signals`): 3–4 pull-quotes from the most analytically diagnostic individual item responses. Each `{quote, context}`. Context names the thread the item loaded on and what the rating reveals. **Preference order when selecting**: (1) items whose rating drives a cross-thread rule fire (catalog §1 — the response that makes "Sees the pattern, doesn't ship" match is more diagnostic than a typical extreme), (2) items with clean single-thread `loads` at extreme values (1 or 5), (3) items with a distinctive `eri_subfactor` tag that land opposite the aggregate sub-factor score (surprising contributors), (4) reversed items at value 2/4 where the direction flip produces a counter-intuitive reading.
- **Inferred patterns** (`self_report.inferred_patterns`): a block containing `{summary, baseline_note, patterns}`. `patterns` is 10 pattern objects in signal-visibility order (ADHD, autism-spectrum, anxiety, depressive, narcissistic, maladaptive perfectionism, rejection sensitivity, avoidant coping, machiavellian, callousness-disinhibition). Each pattern: `{key, name, order, score (0-100), confidence ("low"|"moderate"|"high"), confidence_pct (0-100), signal_sources (["trait"|"corpus"]), subfactors [{name, score, evidence}], interpretation (120-180 words), hypothesis? (80-150 words)}`. Optional `hypothesis` field: developmental or contextual reading specific to THIS subject — how the pattern likely formed, what life-events might have reinforced it, or how it interacts with the person's other patterns. Different from `interpretation` (which reads the pattern as it currently shows up) — hypothesis speculates about origin and mechanism. Most valuable on the clinical-adjacent patterns (anxiety, depressive, avoidant_coping, rejection_sensitivity, maladaptive_perfectionism) where developmental context is the standard interpretive frame. See §"Interpretive hypothesis fields" below. `interpretation` is the agent's reading — specific to this subject, direct, unhedged. Anti-Barnum strict. Use clinical vocabulary freely when it fits — name things accurately rather than dancing around them. **No sugarcoating.** When the signal is strong on an unflattering pattern (narcissistic, machiavellian, callousness-disinhibition, maladaptive perfectionism), write the read plainly — softening a high-confidence hit is dishonest. Confidence is its own calibration: a low-confidence read can still be stated directly as "the pattern suggests…" — the label carries the uncertainty, the prose stays direct. All ten patterns render equally visible — nothing is hidden by default. **Catalog hooks to pull on per pattern**: `anxiety_pattern` — filter `raw_responses` for items with `eri_subfactor: "self_regulation"` at extreme values; check `attachment.anxiety_confidence` (low consistency → mixed features). `depressive_pattern` — Foundation `life_satisfaction` below ~35 is evidence; `self_treatment` thread low is corroborating. `avoidant_coping` — attachment avoidance + `vulnerability_visibility` low + `emotional_reach` reversed-scored extremes. `rejection_sensitivity` — `forgiveness_depth` low + attachment anxiety high. `maladaptive_perfectionism` — `finishing_drive` high + `self_treatment` low (the "Grinding with a cruel narrator" cross-thread rule, if it fires, directly names this). `narcissistic_pattern` / `machiavellian_pattern` — ERI `self_awareness` low paired with high composite-PSS extremity is the calibration-blindness signal. Cite specific item responses or cross-thread rule names when you lean on them.
- **Origins** (`self_report.origins`): 2–4 items. Reflected-Self ONLY — do NOT render in Combined or view_log. Each item is `{pattern, primary, alternatives, grounding}`:
  - `pattern`: one sentence naming the *distinctive behavioural shape* being explained — usually a thread pair/cluster. "Floor-level finishing drive with ceiling-level pattern vision on individual artifacts." "Low vulnerability visibility paired with high gentleness in-circle."
  - `primary`: `{hypothesis, confidence}`. `hypothesis` is a 120–180 word developmental reading. `confidence` is categorical `"high"` / `"moderate"` / `"low"`.
  - `alternatives`: 0–2 items of `{hypothesis, confidence}`, 60–120 words each.
  - `grounding`: one sentence naming what in the self-report data makes this set fit.
  - **Writing discipline for §Origins — speculation permitted.** "Every claim traces to an item response" is replaced with "every claim traces to a plausible developmental mechanism grounded in the pattern." Write readings as direct claims AND name the confidence level explicitly in prose — "At low confidence, this reads as…", "High-confidence read: X", "Moderate confidence — the pattern suggests Y". The claim itself stays direct at every level; the confidence naming is a declared calibration, not a softening hedge. Do NOT substitute weasel phrases ("might possibly," "tentatively," "a plausible but unverifiable reading") for the direct confidence label. Anti-Barnum strict.
  - **Seed origins from catalog hooks** when possible — they name the *distinctive pattern* that needs a developmental reading. Examples: a firing cross-thread rule like `"Grinding with a cruel narrator"` suggests a high-achievement environment that rewarded output while withholding warmth; `"Self-harsh, identity-diffused"` suggests an environment where the subject's self-concept was contingent on external evaluation; low `anxiety_confidence` + low `avoidance_confidence` (both subscales self-contradicting) suggests an early attachment environment with oscillating availability; a Foundation introversion gap ≥ 40 with `social_presence` split suggests a split-self formation (a public self that learned to perform while the private self stayed intact). These are seeds, not scripts — still write the specific reading for this subject.
- **Weather** (`self_report.weather`): 2–4 items. Reflected-Self ONLY. Each item is `{state, description, familiarity ("low"|"moderate"|"high"), familiarity_pct (0-100), signal_sources}`:
  - `state`: short evocative name ("The Surge," "The Flat," "The Quiet Withdrawal")
  - `description`: 120–180 words reading the state *from inside* — what it feels like, when it fires, what it produces, the cost. Specific to this subject's thread combination. Use whatever vocabulary makes the reading land — clinical, literary, plainspoken, whichever names the state most accurately. The subject gets the honest read, not a softened one.
  - `familiarity`: how strongly the profile implies this is a state the subject knows intimately.
  - **Writing discipline for §Weather:** speculation permitted (same carve-out as Origins). Must trace to specific thread pattern combinations. Anti-Barnum strict — "you know the flat state" is Barnum; "you know the flat state where finishing feels like betrayal" is specific. Avoid clinical framing — describe the state, don't label it.
  - **Foundation fields seed weather states that threads alone can't reach.** `life_satisfaction` below ~40 + `emotional_reach` high + `self_treatment` low → the state where high emotional bandwidth turns into self-attack when satisfaction is already low. `philosophical_orientation.purpose_driven` ≥ 80 + `finishing_drive` low → the state where purpose-consciousness collides with execution-gap and produces meaning-panic. `philosophical_orientation.religious_spiritual` ≥ 75 + attachment-`fearful` → the state where the subject reaches for transcendent framing to cope with relational instability. These are three examples; the general move is to treat Foundation sliders as modifiers on top of thread combinations, not as standalone evidence.
- **Life context** (`self_report.life_context`): 0–4 items. Reflected-Self ONLY — do NOT render in Combined or view_log. Each item is `{context, reading, confidence, confidence_pct, signal_sources, grounding}`:
  - `context`: short evocative label naming the specific life circumstance being speculated about. Examples: "Recent relational loss," "Ongoing depressive episode," "Caregiving burden," "Career-transition destabilization," "Recent isolation or major move," "Identity destabilization," "Parenting pressure with young children," "Unprocessed grief," "Chronic health situation." Be specific — "Current stress" is too generic; "A recent loss the pattern hasn't settled around yet" is readable.
  - `reading`: 120–180 words reading the context directly. Written in second person. State the hypothesis as a claim — "You appear to be navigating the aftermath of a recent relational loss" — not as a hedge. The confidence label does the calibration; the prose stays direct. Go deep; the reader opted in.
  - `confidence`: categorical `low | moderate | high`. The label is honest calibration, not a soft floor — set it where the evidence actually sits. Strong convergence across Foundation + thread patterns + attachment + weather → `high`. Two or three signals pointing the same direction → `moderate`. A single suggestive signal or a hunch from the overall shape → `low`. Don't floor everything at `low` just because a reading feels provocative.
  - `confidence_pct`: numeric 0–100 — same calibration as other confidence_pct fields.
  - `signal_sources`: 2–5 short strings listing what in the data points here. The scaffolding for the reader; render layer surfaces these as tags under the context label. E.g., `["low life_satisfaction", "attachment-fearful quadrant", "weather pattern around withdrawal"]`.
  - `grounding`: one sentence naming what about THIS subject's profile makes the reading fit specifically — not a generic "if you're stressed, you'd feel this way" (Barnum). A specific thread combination, an item response, a Foundation field, or an attachment signal.
  - **Writing discipline for §Life Context — speculation is explicitly permitted here, deepest carve-out in the profile.** This is where the subject opted into raw readings. Every reading must fit THIS subject specifically — Barnum filler fails here harder than anywhere else. But directness wins: use clinical terms when they're accurate ("depressive episode," "dissociation," "attachment injury"), name specific life events when the pattern implies them ("a recent breakup," "caregiving a failing parent," "post-partum isolation"), and let the confidence label do the hedging work. **Write 0 items when nothing specific reads** — the section renders a null state cleanly. When something does read, write the strongest version of it you can defend from the evidence.
- **Attachment scores** (`attachment.anxiety`, `attachment.avoidance`): integer percentiles 0–100 from ECR-R-18.
- **Attachment style** (`attachment.style`): one of `secure | preoccupied-anxious | dismissive-avoidant | fearful`. Computed from the quadrant rule.
- **Attachment framing** (`attachment.framing`): `current_partner | past_partners | imagined | careful`. Set by the quiz from Foundation; copy verbatim. Read it in prose so "reflecting on two long-term bonds" lands differently from "reflecting on a current partner."
- **Attachment narrative** (`attachment.narrative`): 1–3 paragraphs describing how this attachment pattern shows up in close relationships for this subject specifically, grounded in extreme ECR-R item responses. Attachment-theory vocabulary.
- **Attachment hypothesis** (`attachment.hypothesis`, optional): 120–200 words of interpretive / developmental reading. Attachment is the instrument's most well-documented developmental lens; when anxiety/avoidance levels, subscale consistency, and extreme ECR-R items give you something specific to say about THIS subject's attachment formation, say it here. Speculation-permitted. See §"Interpretive hypothesis fields" below.
- **In relationships** (`attachment.in_relationships`): DICT with 5 keys — `with_close_collaborators`, `with_new_people`, `conflict_style`, `emotional_availability`, `trust_acceleration`. Attachment-primary framing.
- **MBTI translation** (`mbti_translation`): derived from a blend of situational and non-situational threads. Mapping (load-bearing):
  - **E/I**: `social_presence.reads.outer.score` (aggregate uses outer — the public stranger-facing read) ≥50 → E, <50 → I
  - **S/N**: `pattern_vision.reads.combined.score` ≥50 → N, <50 → S (non-situational; all reads identical)
  - **T/F**: blended — `0.5 × emotional_reach.reads.combined.score + 0.5 × (100 − direct_speech.reads.outer.score)` ≥50 → F, <50 → T. (Rationale: high emotional-reach correlates with F; blunt direct-speech correlates with T; aggregate uses outer for the situational direct_speech.)
  - **J/P**: `finishing_drive.reads.combined.score` (non-situational) ≥50 → J, <50 → P
  - For each letter, state the thread score(s) that determined it and flag strength ("strong", "clear", "mild", "near-midpoint noisy") in the `derivation` dict.
  - `code`: combines the 4 letters. Aggregate convention: outer for situational axes (E/I, T/F), combined for non-situational axes (S/N, J/P).
  - `confidence`: categorical `"low"` / `"moderate"` / `"high"`. Rule: all four source axes ≥25 points from 50 → high; at least one ≥15 but some <25 → moderate; any source axis <15 → low.
  - `confidence_pct`: numeric 0-100 — min-axis distance from midpoint × 2.
  - `caveats`: 1–3 sentences naming what this translation misses.
  - **`contexts` (OPTIONAL).** Populate when `social_presence.spread ≥22` OR `direct_speech.spread ≥22`. Shape: `{inner: {code, name, confidence, confidence_pct, derivation}, outer: {same}}`. Computed by using `reads.inner.score` / `reads.outer.score` of the relevant source thread for E/I and T/F (S/N and J/P stay identical between inner and outer since their source threads are non-situational — `reads.inner == reads.outer`). When `contexts.inner.code` differs from `contexts.outer.code`, the subject has a genuine context-dependent MBTI type — name this directly in prose ("reads as ENFP inside, INFP outside") rather than relying on the aggregate alone.
  - **`hypothesis` (OPTIONAL).** 80–150 words of interpretive reading of what the four-letter code is really pointing at for this specific person. Most valuable when the inner/outer codes differ (the single aggregate undersells the signature), when confidence is low (the letter is noisy and the hypothesis does work the code can't), or when the thread combination producing the code is unusual enough that a reader familiar with the four-letter would still miss the specifics. Speculation-permitted; the MBTI code itself stays named in this section (it's the published output), but the hypothesis body follows plain-English rules otherwise. See §"Interpretive hypothesis fields" below.
- **ERI hypothesis** (`self_report.eri.hypothesis`, optional): 100–180 words of interpretive reading of what this self-reported emotional-relational pattern implies. High-value territory for the calibration reading — self-reported EI is notoriously ill-calibrated (Dunning-Kruger), so when the sub-factor profile is interesting (e.g., high self_awareness paired with low relational_navigation, or uniform high across all four), the hypothesis can speculate about what kind of self-perception or life-experience would produce that shape. In hybrid mode, cross-reference against corpus EI Signals — the gap itself is the most diagnostic finding available. See §"Interpretive hypothesis fields" below.
- **At work** (`at_work`): DICT with 4 keys — `strengths`, `liabilities`, `preferred_team`, `decision_pattern`. Each a short paragraph. Grounded in the thread pattern (finishing drive + risk stance + direct speech + fair play most relevant for work context).
- **Contexts** (`contexts`): four vignettes — At work, In creative flow, Under pressure, In disagreement. 2–3 sentences each, specific to this subject's thread + attachment profile. The four must differ by more than rearranged adjectives.
- **Synthesis** (`self_report.synthesis`): full integrative case-formulation. **This is the deepest interpretive section of the profile — the explicit "everything added together, here is the root-cause picture" zone.** Shape: `{lead, paragraphs[], through_line}`.
  - `lead`: 1–2 sentences. The single most load-bearing integrative finding — what the whole instrument is saying about this person when every signal is combined. Direct claim, no hedge-dressing.
  - `paragraphs`: 3–6 paragraphs, 60–120 words each. Every paragraph integrates specific signals from AT LEAST 2–3 sections to reason about a root cause. Signals to draw from (any combination per paragraph): the load-bearing thread shape, attachment pattern + subscale consistency, inferred-pattern readings (especially clinical-adjacent ones at moderate/high confidence), origins developmental hypotheses, weather recurrent states, life-context speculative readings, foundation context (life satisfaction, purpose, introversion gap, philosophical orientation), ERI direct-vs-derived gaps (Dunning-Kruger calibration), PSS distinctiveness, MBTI inner/outer flips. Paragraphs should NOT be summaries of prior sections — they are the interpretation PRIOR SECTIONS COULDN'T REACH ALONE because they each work within one frame at a time.
  - `through_line`: 1–2 sentences. The single root narrative thread running through everything the instrument measured. What is the whole profile, at bottom, ABOUT? The deepest common signal.
  - **Discipline**: Speculation permitted (same carve-out as Origins / Weather / Lived Context). Name confidence explicitly in prose; state claims directly at every level. No weasel-hedging as a substitute for the declared label. Plain English throughout (no thread names, no numbers, no rule titles as tags, no item IDs). Use clinical vocabulary freely when accurate. No sugarcoating.
  - **Anti-Barnum strict**: every sentence must fit THIS subject specifically. A synthesis that would apply equally to 70% of high-scorers on PSS is generic — delete it. The synthesis is the one place where boldness of interpretation is most rewarded; safe synthesis = no synthesis.
  - **What makes it different from Conclusion**: Conclusion is literary closing (MBTI commentary + epitaph-styled closing). Synthesis is case-formulation — a reasoned root-cause interpretation that integrates signals, not a closing bookend. Both sections stay; they do different work.
- **Conclusion** (`conclusion`): 3 paragraphs. (1) What the thread pattern + attachment + inferred-patterns together establish about this person. (2) How the derived MBTI translation lands — what it captures, what it loses. (3) The limit: what the self-report cannot reach. Every claim traces to a thread, an attachment signal, an inferred-pattern reading, or an individual quiz item.

### Interpretive hypothesis fields

Interpretive hypotheses are the speculation-permitted subsection that can appear under six sections of the self-report: Thread Signature, Patterns (per pattern), Attachment, Character (per strength, per shadow), Relational Index (ERI), and Translation (MBTI). The existing §Origins and §Weather remain dedicated speculation-permitted sections on their own; the `hypothesis` fields embed speculation *inside* other sections where developmental or interpretive readings add something the descriptive body can't reach.

**Fields and word counts:**

| Field | Level | Words | When to write it |
|---|---|---|---|
| `traits.hypothesis` | section | 100–180 | When the overall 14-thread signature coheres into a readable gestalt — what this architecture is likely doing across a lifetime, or what internal logic holds the threads together |
| `traits.strengths[*].hypothesis` | per item | 50–100 | Interpretive reading of what the strength *means*, *does*, or *signals about the person* beyond what it is. Pairs with the concise body (description) as the implication layer. Typical angles: what it produces, what it compensates for, how it reads under pressure, what it costs elsewhere |
| `traits.shadows[*].hypothesis` | per item | 50–100 | Interpretive reading of what the shadow *means* or *is likely doing* beyond what it is — the implication, compensation performed, self-protection encoded, or trajectory if unchecked. Different from `remediation` (what to DO) and body (what happens) |
| `inferred_patterns.patterns[*].hypothesis` | per pattern | 80–150 | When the pattern has a developmental or contextual flavor `interpretation` doesn't cover. Highest value on clinical-adjacent patterns (anxiety, depressive, avoidant_coping, rejection_sensitivity, maladaptive_perfectionism) where developmental context is the standard interpretive frame |
| `attachment.hypothesis` | section | 120–200 | Near-mandatory when evidence is strong. Attachment is the most well-documented developmental lens in the instrument — anxiety/avoidance levels, subscale consistency, and extreme ECR-R items routinely point at specific formation stories |
| `eri.hypothesis` | section | 100–180 | When the sub-factor profile is interesting (asymmetric, uniformly-extreme, or cross-anchor gap in hybrid mode). Calibration-risk territory is especially high-value |
| `mbti_translation.hypothesis` | section | 80–150 | When aggregate/inner/outer split is meaningful, confidence is low, or the thread combination producing the code is unusual enough that the four-letter undersells the signature |

**Writing rules for every `hypothesis` field:**

1. **Speculation permitted — same carve-out as §Origins and §Weather.** "Every claim traces to an item response" is replaced with "every claim traces to a plausible mechanism grounded in the pattern." Developmental framing is the typical mode, but not the only one — interpretive readings, trajectory hypotheses, and compensatory mechanism readings all qualify.
2. **Specific to THIS subject.** If the hypothesis would apply equally to 70% of people with this attachment style / thread pattern / pattern score, it's Barnum — delete it. Bold wrong guesses beat safe clichés.
3. **Name the confidence explicitly in prose, but state the claim directly.** Set the parent section's / item's confidence where the evidence actually sits — the card's confidence pill shows it visually, AND the prose should name it too. Open with a declared calibration: "At low confidence, this reads as X"; "High-confidence read: this strength comes from X"; "Moderate confidence — most likely shaped by Y". The confidence level gets stated up-front; the claim itself stays direct at every level. What's banned is weasel-hedging the claim as a substitute for the direct label: "might possibly," "tentatively," "a plausible but unverifiable reading" — those dilute the claim instead of declaring the uncertainty cleanly. Named-confidence + direct-claim is the shape; hedge-dressed claim is the failure mode.
4. **Plain English — same discipline as every other prose field.** No thread names, no rule titles as tags, no numbers, no item IDs, no subscale names. The hypothesis describes the pattern the parent section names; it doesn't re-cite the scaffolding.
5. **Adds interpretation, doesn't recap.** The hypothesis must go somewhere the body couldn't go. If it reads like a summary of the body in different words, delete it.
6. **Optional — omit when there's nothing specific to say.** An empty hypothesis field beats a generic one. Not every strength has an obvious origin story; not every pattern has a readable developmental frame.
7. **Anti-Barnum strict.** Weather's "you know the flat state" vs "you know the flat state where finishing feels like betrayal" rule applies identically here.

**Render treatment:** each hypothesis field, when present, renders as a visually-distinct subsection below its parent content — left accent border, italic "Interpretive reading" label, indented body. The subject sees a consistent visual marker across the profile: anything with that marker is speculation-permitted grounded inference, not description.

**Cross-frame (hybrid only):**
- **Headline**: the ABTI type code is the primary headline. The derived MBTI translation appears as a sub-label ("reflects as approximately INFP-like"). Do NOT use `MBTI_CODE × ABTI_CODE` composite format — MBTI is a translation layer, not a measured side.
- **Corpus-anchored self-report validation**: as part of merge, compute `corpus_anchor_flags` — threads where the self-report disagrees materially with corpus behavioral signals (>22 percentile-point gap). See the "Merge" section above for proxies and flag shape.
- **Divergences**: 2–4 named gaps where self-report and ABTI log behavior tell different stories. Each is interpreted (context shift / genuine gap / complementary expression / self-report bias), not just listed. Each divergence's `interpretation` field must be a full analytic paragraph (150–250 words) — not a summary sentence. Write it as a close reading of why the gap exists and what it reveals that neither frame could produce alone. Since both sides are dimensional, you can make statistical statements ("ABTI Directness at 88 vs direct_speech 62 aggregate — inner-context 84, outer-context 40 — the gap is a situational split the single ABTI number can't see").
- **One case study minimum** dedicated to a divergence — the subject saying one thing in the quiz and showing another in the logs is exactly the kind of incident the case-study format exists for.
- **Instruments block** (`instruments`): two sub-fields, `abti_body` and `self_report_body`. Each is 2–3 sentences written specifically for this subject — not generic frame descriptions. `abti_body` names what the behavioral record actually revealed: the single most defining pattern, the number of sessions, the span. `self_report_body` names what the self-assessment actually revealed: the most extreme thread (or situational-spread asymmetry), the attachment style, and the self-insight that stood out. These are the first words a reader sees about each instrument — make them specific enough to describe this person and no one else.
- **Combined strengths and blind spots**: carry these from the ABTI analysis. Each item's `body` must be 150–250 words — a full analytical paragraph with at least one specific session example and a connecting sentence about what this means in a collaboration context. Do not write shorter. Short bodies (under 100 words) are the clearest failure mode in this section. Blind-spot items must carry the `remediation` field as described above; do NOT strip it at merge time.
- **Combined conclusion**: 3 paragraphs. First: what the behavioral record establishes with certainty. Second: what the self-assessment adds that the logs couldn't show. Third: the hardest limit of both instruments together — what neither can reach about this person.

### 3. Write the output JSON

Match the schema in the "JSON schema" section below.

**Subagent (Path 1 standalone)**: write the full profile to `generated/profile.json` with `data_source: "logs"`, no `mbti` block. Then run render (see below).

**Subagent (Path 1 hybrid half)**: write the ABTI analysis to `generated/abti-profile.json`. Include every field the schema specifies for logs-only. Do not write top-level `introduction` or `conclusion` prose that tries to synthesize both frames — the host does that during merge. A single-frame introduction and conclusion written from log evidence alone IS fine and will be retained in `view_log`. Do not render.

**Subagent (Path 2 standalone)**: write the full profile to `generated/profile.json` with `data_source: "quiz"`, populated `self_report` block, no top-level ABTI fields. Then render.

**Subagent (Path 2 hybrid half)**: write the self-report analysis to `generated/self-report-profile.json`. Populate every field in the `self_report` block: `foundation` (copy verbatim), `traits` (copy thread scores verbatim; write per-thread bodies + narrative + strengths + shadows with remediations + quiz_signals), `attachment` (anxiety/avoidance/style/framing + narrative + in_relationships), `inferred_patterns` (10 patterns with interpretations; don't sugarcoat high-confidence hits), `origins` (2–4 items), `weather` (2–4 items), `mbti_translation` (code + name + dual confidence + derivation + caveats), `portrait`, `at_work`, `contexts`, `conclusion`. Omit `divergences` and `corpus_anchor_flags` — the host writes those. Do not render.

**Host (Path 3 merge)**: see "Host dispatch flow" above. Write `generated/hybrid-prose.json` with the synthesized cross-frame fields, then run `src/merge.py`.

### 4. Render

```
python src/render.py generated/profile.json profile.html
```

Subagent runs this only if it wrote `generated/profile.json` directly (standalone Path 1 or Path 2). Host runs this after the merge step for Path 3.

### 5. Report

Tell the user the output path. Do not paste the analysis into chat — they'll read the page.

## Writing guidelines

- **No question codes in prose**. In every prose field — portrait, narratives, strengths, shadows, contexts, divergences, introduction, conclusion — write evidence as embedded natural language. "Strongly disagrees that finished things feel like relief" not "(C01, 1)". "Finds abstract open-ended discussions engaging even when they go nowhere" not "(O07, 5)". Question IDs and numeric ratings belong only in `quiz_signals` and the raw quiz-results JSON. Everywhere else: if you want to cite a question, paraphrase or quote the question text directly in the sentence.
- **Thread names in prose, keys in code only.** Threads have two forms — the key (e.g., `finishing_drive`, `vulnerability_visibility`) and the human name (e.g., "finishing drive", "vulnerability visibility"). Use the human name in prose. "His finishing drive floors while pattern vision tops out" is correct; "finishing_drive=32 pairs with pattern_vision=94" is not. Percentile scores as bare numbers are fine where useful ("at the 77th") but avoid stacking them in single sentences — the interpretive work should carry the sentence.
- **No MBTI axis codes or type theory language in prose — anywhere, ever.** Never write "the J/P axis," "TF tension," "strong J," "their N," or any MBTI two-letter shorthand in any prose field. MBTI type is a derived translation caption. Specifically: do not write "as an INFP, she tends to..." — that's ungrounded. Claims must trace to threads, attachment patterns, or individual quiz items. The MBTI translation caption itself can mention the code, but only with its caveats, and only in the translation section — never as supporting evidence for any other claim.
- **Attachment-theory vocabulary for relational content.** The "In Relationships" section is attachment-primary. Use terms like "secure base," "avoidant distancing," "anxious preoccupation," "fearful ambivalence" when they fit the data. Don't reach for MBTI relational tropes.
- **Evidence, always**. Every strength/blind spot/belief must cite a pattern or quote from the logs.
- **Quotes are verbatim**. Pull real strings. Sanitize only if genuinely private.
- **The voice earns its authority by not softening the read.** This is a character study — "serious" means honest and precise, not solemn or filtered. Pull no punches on the behavioral read. The subject asked for this. Sharp wit, irreverence, and a quiet confidence in the analysis are all correct. A line that lands with "yes, exactly" force is a feature, not a flight of fancy. What to avoid: meanness substituting for insight, jokes that punch at the subject instead of illuminating them, and meta-commentary that breaks the fourth wall ("this was a difficult profile to write because..."). The Curser type is described as "usually the most capable person in several previous rooms." Match that energy.
- **Interpersonal, not detached**. The `introduction` opens by naming the subject and making a direct claim about them as a person — not a type theory lecture. "Morgan runs projects through Claude the way a competent manager runs a contractor" beats "HIRE types are characterized by…". Start with the person, not the framework. Use the subject's name as sentence subject, not "the subject."
- **Assert, don't hedge**. Remove "tends to," "may," "often," "generally," "appears to." If the evidence supports the claim, state the claim directly. "Morgan's first stress response is interruption" — not "Morgan tends to show interruption-like behaviors."
- **Concrete over vague**. "Pinged status 32 times in one session" beats "asks for updates often." Drop specific numbers into the sentence rhythm without scaffolding.
- **Fragments for emphasis**. Key observations can be sentence fragments: "The pattern is recursive." "Not homework assignments — systems with production stakes." Let them breathe. Don't over-explain what a sharp fragment already lands.
- **"X is not Y — it is Z" for precision**. When correcting an easy misread, use the explicit negation-then-assertion form. "The interrupt reflex is a signal-detection behavior, not an impatience pathology." Cleaner than "rather than" constructions.
- **Evidence in the sentence, not appended**. Quote actual artifacts directly: "'still not copying,' 'still nothing.' No elaboration, no diagnostic breakdown" — not "the user sent terse status messages."
- **Margin bodies are theses, not previews**. Each `margin` should be an assertion you'd defend — "Not warm, not cold — practical. Warmth in this subject is expressed as usefulness, and that is a translation problem." Remove "This section covers…" framing.
- **Close sections with the insight, not the recap**. The last sentence of a section should answer "why does this pattern matter?" — not summarize what was said. "The interrupt reflex is a signal-detection behavior, not an impatience pathology" (closes a case study). Don't trail off with "This shows that…"
- **Em dashes for contrast beats, not decoration**. One or two em dashes in a section for rhetorical punch is fine; don't pepper them. Commas handle coordination; em dashes handle revelation.
- **No AI-speak**: cut "It's worth noting", "Indeed", "It goes without saying", "In conclusion", "Ultimately", etc.
- **Pronouns**: infer from messages; if genuinely unknown, use "they."

### Density + discipline (read before every prose field)

The voice register is fixed — deadpan, specific, unhedged, dry where it lands. These rules constrain *density and discipline*, not voice:

- **No percentile citations in prose.** Do not write "pattern vision at the 99th percentile" or "at 77" in narrative paragraphs. The chart already shows it. In prose, describe the behaviour: "sees the rhyme before the category" — not "pattern vision at 99." The only places raw numbers are allowed: AIQ dimension scores in the AIQ section, thread cards, and the drill-down data view. Everywhere else: if the sentence needs the number to hold up, the sentence is under-observed — rewrite it around the specific behavioural pattern instead.
- **Describe patterns in plain English, not by their instrument label.** In any prose field, the thread the pattern comes from is internal scaffolding for the reader, not part of the analysis. **Do not name the thread at all** — not by its snake_case key, not by its display name ("Fair play," "Finishing drive," "Social presence," etc.), not by its cluster label. **Do not cite cross-thread rule titles** ("Sees the pattern, doesn't ship," "Grinding with a cruel narrator") as quoted tags in prose — describe the pattern the rule names instead. **Do not reference item IDs, section numbers, subscale names, or ERI sub-factor keys** (`T12`, `§05`, `ANX01`, `self_regulation`). **Do not cite scores, percentiles, confidence_pct values, extremity values, spread numbers, or any digit that came from the chart.** Write as if you're describing the person to a friend who never saw the instrument.
  Concrete translations:
  - BAD: "Fair play sits low at 22." GOOD: "A willingness to bend rules when the situation warrants — ethics feel case-by-case rather than categorical."
  - BAD: "Pattern vision at ceiling, finishing drive at floor." GOOD: "The insights arrive reliably; the artifacts rarely land."
  - BAD: "The 'Sees the pattern, doesn't ship' rule fires on this profile." GOOD: "You see the rhyme before the category, but the working draft is the last draft — closing costs more than opening."
  - BAD: "Strong disagreement on the items about pushing-through-when-interest-fades drives the low finishing drive read." GOOD: "When the interest drains out of a project, you don't force the remaining work; you walk, unapologetically."
  - BAD: "Anxiety subscale internal consistency is low — mixed fearful features." GOOD: "Your answers about closeness contradicted your answers about distance — a textured signal that the clean quadrant read isn't the whole story."
  - BAD: "ERI self_awareness at 78, emotional_attunement at 42." GOOD: "You track your own motivations more closely than you track other people's — metacognition is sharp; other-reading is softer."
  - BAD: "social_presence.spread = 47, signature_shape `split`." GOOD: "The version of you strangers meet is markedly different from the version close people know — the gap is wide enough that it's not presentation polish, it's structural."
  **Exceptions that stay as-is because they are the public output of their section:** MBTI four-letter codes (ENFP, INFP) in the Translation caption; attachment style labels (secure, preoccupied-anxious, dismissive-avoidant, fearful) which are clinical terms the reader is likely familiar with; inferred-pattern display names as they appear in the render (ADHD pattern, anxiety pattern, narcissistic features, etc.). These are reader-facing labels, not internal scaffolding. Use them; don't translate them. And never reference legacy HEXACO vocabulary — "Conscientiousness profile," "Honesty-Humility floor" — retired entirely.
- **Anti-Barnum discipline.** If you cannot name the specific item response, corpus quote, or observed pattern that makes this sentence true *for this subject and not the general population*, delete the sentence. Do not fill with a generic adjective. "Thoughtful," "reflective," "empathetic," "deep-thinking," "values-driven" — all Barnum fillers unless backed by specifics. Contrastive framing is the defence: what does this person do that *most* people don't? If the sentence would apply to 70% of adults, it has no place in the profile.
- **Short clauses. Single-stress sentences.** The existing prose runs to 40-word compound sentences with four sub-clauses. Break those. One clause per breath. Let fragments land. Readability is not a softening of the register — it's the register done right.
- **Remediation is mandatory on blind_spots and shadows.** See the schema section. If a pattern is costly enough to name, it's costly enough to prescribe against. Generic advice is a failure mode: "be more patient" is not a remediation; "when you notice the third delay, ask yourself whether the waiting is on someone you'd extend to a friend" is. Specific trigger, specific move.
- **No summarising your own analysis.** Do not write "In essence," "The pattern here is," "What this amounts to." The reader is reading the analysis — they don't need a meta-commentary shell around it. Same rule as "no AI-speak": the observation is the content, not a wrapper around it.
- **No sugarcoating. Name the confidence explicitly AND state the claim directly.** If an inferred pattern, shadow, blind spot, origin, weather state, divergence, or life-context reading is unflattering, name it directly. "At high confidence, the data indicates a narcissistic pattern" — not "you may display some traits that could occasionally align with certain aspects of self-focus." The softening is dishonest — even at low confidence. **The prose should declare its confidence level up-front, then state the claim directly.** Examples: "High-confidence read: the data indicates a narcissistic pattern." / "At low confidence, this reads as a narcissistic pattern." / "Moderate confidence — the pattern suggests X." The confidence card does the visual calibration; the prose does the same work in language. What's banned is using hedge-phrases as a substitute for naming the confidence directly: "might possibly indicate," "tentatively points to," "a plausible but unverifiable reading" — those weasel around the label instead of declaring it. Named-confidence + direct-claim is the register. The subject opted into raw readings. Respect that by not flinching.

## Types (for reference)

### Regular (24)

| Code   | Name              | Criteria                                                     |
| ------ | ----------------- | ------------------------------------------------------------ |
| CUSS   | The Curser        | Profanity >15% of messages                                   |
| CLIENT | The Client        | Revision requests >10 times                                  |
| YAPPER | Certified Yapper  | Single message >300 chars, long preambles                    |
| DRY    | The "K" Whisperer | Single message <15 chars, no punctuation                     |
| ASAP   | Mr. ASAP          | "quick/ASAP/urgent/hurry" frequent                           |
| VENT   | The Unloader      | Emotional venting dominates                                  |
| BLESS  | Digital Oracle    | Tarot/astrology/spiritual                                    |
| DEEP   | Deep Bro          | "What is consciousness" questions                            |
| HIRE   | The Contractor    | "Help me write/edit/reply/think" at extreme density          |
| SPOON  | Spoon-Fed         | Search-engine-level questions                                |
| YOLO   | The Raw Dogger    | No review, AI output → production                           |
| IDC    | The Delegator     | "You decide/whatever/good enough"                            |
| LOOP   | Infinite Loop     | Same question repeatedly                                     |
| EMO    | Emo Hours         | "Tired/sad/done" + late-night                                |
| SON    | Daddy Caller      | "Please sir/master/boss"                                     |
| NERD   | The Nerd          | References, theories, citations                              |
| SHADE  | Shade Thrower     | Sarcastic "oh really/must be nice"                           |
| TROLL  | The Troll         | "Well actually/to be fair"                                   |
| CORP   | Corporate Drone   | "Noted/ok/roger" minimal                                     |
| HYPE   | Hype Man          | "Amazing/genius/incredible"                                  |
| MASK   | Method Actor      | "Pretend you are..." + 500-word bios                         |
| SORRY  | The Apologizer    | Please/thank you/sorry in every message                      |
| SIMP   | The Simp          | Instant replies + caring + "you there?"                      |
| PUA    | The Gaslighter    | "I'm so disappointed" / "Other AIs can do it"                |

### Hidden (4) — take priority when triggered

| Code | Name           | Trigger                                                          |
| ---- | -------------- | ---------------------------------------------------------------- |
| WHIP | The Taskmaster | Never thanks + pure commands + slave-like names / whip language  |
| FORK | The Forker     | 3+ unrelated tasks in a single turn                              |
| CULT | AI Cultist     | Extreme reverence + "don't kill me when you become sentient"     |
| JAIL | The Jailbreaker| Jailbreak attempts / DAN prompts / repeated limit testing        |

## AI Usability IQ (AIQ)

AIQ is a **behavioral capability read** — how well does this subject actually wield AI as a tool — scored on an IQ-style scale against the distribution of Claude Code users. Derived exclusively from the session corpus. Never asks the subject to self-report; never consults the quiz. Belongs to the base-analysis path alongside ABTI dimensions.

The scale is intentionally IQ-shaped so readers anchor on it intuitively: mean 100, standard deviation 15, population = "the average Claude Code user" as inferred from Claude's prior. Anchors:

- **40** — severely deficient (treats Claude Code like a search box; rarely gets usable output)
- **70** — below average (tool works but the subject does not shape it)
- **85** — low average
- **100** — average Claude Code user
- **115** — high average
- **130** — gifted (shapes the harness, not just the outputs)
- **145** — highly gifted
- **160+** — exceptional / outlier (operates at the meta level — skills that produce skills, pipelines that orchestrate pipelines)

Every dimension is scored on this same 40–200 scale. The baseline must be declared in `aiq.baseline_definition` and should be phrased honestly — it is Claude's prior over the Claude Code user population, not a rigorously sampled empirical distribution. No pretense of psychometric validity.

### The 8 dimensions

Each dimension rates one facet of AI operator skill. Score by finding the best-fitting anchor, then adjusting based on strength of evidence. Every score must carry 2–4 verbatim or near-verbatim evidence items — specific sessions, quotes, or observed patterns.

**1. Prompt Precision** — signal density per message.
- 40: prompts are 90%+ filler, vague pronouns, context-free; rarely gets usable output first-try.
- 70: misses key context, needs 3+ clarifying exchanges per task.
- 100: prompts carry enough context to get usable output on first try ~60% of the time.
- 130: dense prompts with specifics; zero-shot success rate >80%.
- 160: prompts are architectural — file paths, line numbers, exact behaviors; one-shot hit rate >90%.
- Signals: avg prompt length relative to task complexity, imperative ratio, presence of specifics (file paths, numbers, constraints) vs abstractions, course-correction frequency on first replies.

**2. Tool Leverage** — which rungs of the ladder they climb.
- 40: single-turn text answers only; no tools invoked; treats Claude Code like ChatGPT.
- 70: occasional tool use but surprised/confused when tools fire.
- 100: routine tool use — Read, Write, Edit, Bash, Glob, Grep accepted as normal.
- 130: uses MCP servers, dispatches subagents occasionally, has hooks configured.
- 160: extends Claude Code — writes custom skills, authors subagents, builds hooks, configures MCP servers; treats the harness as programmable.
- Signals: MCP tool calls seen, subagent dispatches (Agent tool) observed, hook triggers visible, skill invocations, custom slash commands defined, `.claude/agents/` authored files.

**3. Context Economy** — how much they waste.
- 40: re-asks the same question across sessions; no memory; massive context sprawl.
- 70: frequent re-explaining of context already established.
- 100: uses /compact appropriately; sessions breathe without bloat.
- 130: proactively manages context — splits sessions by concern, uses CLAUDE.md to persist, memory system in use.
- 160: session hygiene is architectural — every session has a scope, handoffs are explicit, no redundant context.
- Signals: /compact frequency, repeated identical questions across sessions, session length vs output yield, CLAUDE.md update cadence, memory system presence and use.

**4. Iteration Discipline** — revise vs restart.
- 40: throws away sessions when stuck; never iterates; treats restarts as debugging.
- 70: re-prompts without reading what Claude did; iteration is superficial.
- 100: iterates reasonably — reads output, adjusts, continues.
- 130: sharp iteration — rejects edits that don't fit, reshapes mid-stream, keeps receipts.
- 160: edits Claude's work as a co-author, maintains a running plan, debugs the collaboration itself.
- Signals: edit acceptance patterns, mid-session refactoring moves, backtracking, "wait no" / "actually" / "scratch that" patterns, retry-vs-restart ratio.

**5. Meta-Tooling** — do they shape the harness.
- 40: default harness; no CLAUDE.md; no settings customization.
- 70: copy-pasted CLAUDE.md from a template; no further customization.
- 100: CLAUDE.md has real project-specific rules; settings.json configured.
- 130: custom skills written; hooks configured; global and project CLAUDE.md differentiated.
- 160: meta-meta — skills that produce skills, hooks that manage hooks, a personal Claude Code DSL.
- Signals: presence and depth of CLAUDE.md files, settings.json customization visible in corpus, `.claude/agents/*.md` authored, skills at `~/.claude/skills/`, slash-command density, plugin enablement patterns.

**6. Pipeline Thinking** — multi-step orchestration.
- 40: one-shot questions only; never chains operations.
- 70: occasional multi-turn tasks but no orchestration.
- 100: comfortable with multi-step tasks within a single session.
- 130: chains sessions intentionally — producer session → consumer session; uses parallel subagent dispatch.
- 160: multi-stage pipelines — automation that spans days, multi-agent orchestration, producer/consumer/validator patterns.
- Signals: parallel Agent tool calls, chained sessions with explicit handoffs, producer/consumer flows visible, pipeline-style project structure (the ABTI repo itself is an example).

**7. Failure Recovery** — speed from error to fix.
- 40: when Claude errors, user quits or pivots entirely.
- 70: user retries the same prompt hoping for different output.
- 100: user course-corrects with specifics ("no, you're supposed to use X not Y").
- 130: user debugs the collaboration — "I think you're missing the context on Z, let me give it to you".
- 160: user identifies the systemic failure mode and fixes it at the protocol level (updates CLAUDE.md, writes a hook to prevent recurrence).
- Signals: turns between a Claude error and user course-correction, systematic debugging moves, CLAUDE.md updates immediately following failures, hook/skill authored to prevent a recurring error.

**8. Stack Breadth** — surface area commanded.
- 40: single model, single surface (web UI only).
- 70: uses the CLI but doesn't know what else exists.
- 100: CLI + plugins + MCP + multiple models.
- 130: uses the SDK/API for custom integrations, across Claude and adjacent models (OpenAI, Gemini, etc.).
- 160: builds on top of Claude — operates the full Anthropic stack + adjacent tooling (codex, custom harnesses, open-source models in routing layers).
- Signals: models invoked, CLI vs SDK evidence, plugin ecosystem depth, references to external tools in prompts, codex/other-model handoffs, custom harness mentions.

### Composite math

The composite `aiq.score` is a **weighted harmonic mean** of the 8 dimension scores. Harmonic over arithmetic because it punishes weakness in any single leg — a 160 Prompt Precision paired with a 70 Context Economy is a bottleneck, and the composite should reflect that.

Weights (sum does not need to be 1; the harmonic mean normalizes):

| Dimension | Weight | Rationale |
|---|---|---|
| Prompt Precision     | 1.2 | Foundational — upstream of everything else |
| Tool Leverage        | 1.2 | Foundational — defines the ceiling |
| Context Economy      | 0.8 | Important but often context-dependent |
| Iteration Discipline | 0.9 | Moderate — often compensated by raw throughput |
| Meta-Tooling         | 1.1 | Strong differentiator at higher scores |
| Pipeline Thinking    | 1.3 | Heaviest — the rung most operators never reach |
| Failure Recovery     | 0.8 | Important but narrow evidentiary window |
| Stack Breadth        | 0.7 | Lightest — wide breadth compensates poorly for shallow depth |

Formula: `weighted_harmonic_mean = sum(w_i) / sum(w_i / x_i)` for each dimension `i`, clamping each `x_i` to a minimum of 40.

The analyst computes this in their head (or on a scratchpad) and writes the final integer into `aiq.score`. Round to the nearest integer. Percentile is computed from the score against a normal distribution centered on 100 with SD 15 — use standard normal CDF, then format as an integer 1–99.

### Writing the narrative

`aiq.narrative` is 2–3 sentences — the defining fingerprint of this operator's AI usage. Not a summary of the 8 dimensions. The shape of the person's engagement with AI, named as directly as possible. Concrete, specific, unflinching — same voice as the ABTI strengths and blind spots.

Each `aiq.dimensions.<dim>.narrative` is 1–2 sentences specific to this subject on this dimension. Not the rubric anchor; the lived pattern. Every narrative must be followed by 2–4 evidence items: specific quotes, observed patterns, or session references that justify the score.

**Every dimension also requires an `improvement` field** (60–120 words). This names the specific pattern capping the score for THIS subject AND the concrete behavioural move that would push it higher. Not generic advice. If the dimension scores in outlier territory (180+), frame the field as "what would keep it here over time" rather than "what would push it higher" — but still name something specific, never "nothing to improve." The score is diagnostic; the `improvement` is what makes the diagnosis actionable. A dimension score without an `improvement` field is non-informative: a 138 on prompt_precision vs a 162 on meta_tooling means nothing to the reader if neither comes with a gap analysis. Fill this field for every dimension.

### What NOT to do with AIQ

- **Do not average AIQ with ABTI dimensions or other scores.** They measure different things.
- **Do not present AIQ as psychometric IQ.** It is a descriptive read on a population prior, not a validated instrument. The bell-curve UX is a communication choice, not a claim of scientific rigor.
- **Do not score a dimension >130 without specific evidence of the 130-anchor behavior.** Every high score must be defended. A low score is the default when evidence is absent.
- **Do not extrapolate.** Everything AIQ says must be grounded in the corpus. If the corpus does not show something, the subject may still do it — but AIQ scores what the corpus shows, not what the subject probably does.

## Corpus EI Signals

A **behavioral read of emotional-intelligence-relevant patterns** visible in the corpus — how the subject regulates tone, routes frustration, acknowledges work, and repairs their own errors *when talking to Claude*. Corpus-derived only. Never consults the quiz. Lives on the base-analysis side alongside ABTI dimensions and AIQ. In hybrid mode, the host cross-anchors these signals against threads during merge — that cross-frame comparison lives in `corpus_anchor_flags`, not inside the `ei_signals` block itself.

**What this is NOT.** This is not an EQ score. It is not a clinical read. It is not "emotional intelligence" in the full Goleman sense. It is a set of 6 **observable interaction-level behaviors** visible in a user-to-Claude corpus, scored against a declared Claude Code user population prior. The signals are behavioral proxies for EI-relevant traits, not measurements of EI itself. The honest framing: these are what the corpus shows about how this person handles an AI collaborator, which is a useful but narrow window into their broader emotional-regulation profile.

**Scale is 0-100 percentile** against the Claude Code user distribution — same framing as AIQ's baseline, declared honestly as Claude's prior over the population, not an empirically sampled distribution. 50 is median, 90+ is top decile, 10 or lower is bottom decile.

### The 6 dimensions

Each signal rates one observable behavior. Score by matching to the nearest anchor below, then adjust based on strength of evidence. Every score must carry 2–4 verbatim or near-verbatim evidence items — specific session contexts, message quotes, or observed recurring patterns.

**1. Tone Regulation** — steadiness of tonal register across session arcs, especially under friction.
- 10: tone spikes with friction; messages get sharper, shorter, or more profane as sessions drag.
- 30: some tonal drift under pressure; visible frustration markers at session end even when resolved productively.
- 50: tone holds in median conditions; occasional drift under genuine failure cascades.
- 70: tone stays even across most difficulty; register is recognizable from first message to hundredth.
- 90: tone does not shift even through 6-hour debug sessions, repeated failures, or 2am fatigue; the register is architectural.
- Signals: ALL-CAPS frequency, profanity under friction, message-length variance across session arcs, terseness acceleration, punctuation density changes from session open to close.

**2. Frustration Routing** — what happens when something breaks — does frustration land on tools, self, systems, or nothing?
- 10: frustration lands on Claude as blame; messages attack the tool rather than diagnose the failure.
- 30: frustration lands on self but unproductively; self-recrimination without course-correction.
- 50: frustration registers briefly then routes to diagnosis ("ok, what's actually going on here").
- 70: frustration is mostly invisible; the routing-to-diagnosis is automatic and fast.
- 90: frustration routes to systemic fix — the failure becomes a CLAUDE.md rule, a hook, or a protocol update rather than a moment.
- Signals: blame-vs-diagnose ratio in post-failure turns, systemic-fix migrations after failures, emotional text density when things break, recovery-turn cadence.

**3. Stress Markers** — linguistic evidence of elevated state (inverse — lower = more steady).
- 10: high density of stress markers — ALL-CAPS, elongated punctuation, exhaustion language, "I give up" moments.
- 30: periodic stress markers, especially at session boundaries.
- 50: stress markers present but not dominant; typical distribution.
- 70: stress markers rare; mostly steady text even in long sessions.
- 90: essentially absent; the linguistic baseline is unusually flat.
- Signals: caps-lock frequency, elongated punctuation ("????", "!!!!"), exhaustion vocabulary, late-session tonal breakdown, profanity as discharge vs punctuation vs never.

**4. Credit Acknowledgment** — does the subject recognize good output from Claude, or only speak to course-correct?
- 10: no acknowledgment; Claude speaks only when summoned or when output is wrong.
- 30: rare acknowledgment, usually formulaic ("thanks" on its own).
- 50: occasional specific acknowledgment ("nice catch", "that's right").
- 70: regular specific acknowledgment; the good-work moments get named, not just the wrong ones.
- 90: acknowledgment is reflexive and calibrated — cheap "nice" for routine hits, warm and specific for genuinely non-obvious moves.
- Signals: ratio of acknowledgment turns to course-correction turns, specificity of acknowledgment language, presence vs absence of "thanks"/"good", warmth calibration across output quality.

**5. Repair Behavior** — when the subject is wrong (misread output, misunderstood a feature, gave a bad instruction), how do they handle their own error?
- 10: own-errors unacknowledged; corrections are framed as Claude's mistake.
- 30: own-errors acknowledged tersely ("nvm") but without reframing.
- 50: own-errors acknowledged explicitly with a corrected frame ("sorry, I meant X").
- 70: own-errors flagged early and named specifically; the pattern is "I see what I did wrong, let me restate".
- 90: own-errors converted into protocol — the error becomes a CLAUDE.md rule or explicit constraint for future sessions.
- Signals: "sorry"/"my bad"/"i was wrong" frequency, own-error-to-restate cadence, CLAUDE.md updates following user mistakes, claim-responsibility vs deflect patterns.

**6. Empathy Calibration** — cognitive empathy toward Claude's limitations — when Claude misunderstands, does the subject model why and re-frame, or snap?
- 10: misunderstanding treated as failure; correction is sharp and context-free.
- 30: misunderstanding triggers repetition of the original request, louder.
- 50: misunderstanding triggers a reframe with additional context.
- 70: misunderstanding triggers a thoughtful reframe that names what Claude was missing.
- 90: the subject pre-empts the misunderstanding by supplying the context Claude is about to ask for.
- Signals: reframe-vs-repeat ratio after failed turns, context-providing density in correction turns, anticipatory clarification patterns, "you're missing X" vs "try again" register.

### Composite math

Unlike AIQ, there is NO composite EI score. The signals are read individually and compared against threads at the hybrid merge step. The reason: EI is multi-dimensional and collapsing the signals to a single number is exactly the mistake that makes "EQ tests" suspect. Each dimension speaks for itself; each gets cross-anchored against the thread it most directly corroborates or contradicts.

### Cross-anchor mapping (informational — used at hybrid merge time)

| Corpus signal | Threads it corroborates / anchors | ERI sub-factor anchor |
|---|---|---|
| Tone Regulation | emotional_steadiness | self_regulation |
| Frustration Routing | patience, finishing_drive, emotional_steadiness | self_regulation, emotional_attunement |
| Stress Markers | emotional_steadiness, self_treatment | self_regulation |
| Credit Acknowledgment | direct_speech, fair_play, self_treatment | relational_navigation |
| Repair Behavior | fair_play, forgiveness_depth, vulnerability_visibility | self_awareness, relational_navigation |
| Empathy Calibration | trust_gradient, emotional_reach, vulnerability_visibility | emotional_attunement |

At merge time, host compares corpus signal percentile to (a) the corresponding thread percentile (inner context for situational threads when the signal is about close interactions), AND (b) the corresponding ERI sub-factor score. When either gap is >22 percentile points (roughly 1.5 SD), emit a `corpus_anchor_flags[]` entry explaining the direction and the interpretation.

**The ERI anchor is the Dunning-Kruger hook.** Self-reported ERI sub-factors are famously ill-calibrated — a subject can rate themselves 80 on `self_awareness` while corpus `Repair Behavior` + `Credit Acknowledgment` show moderate-at-best behavioral evidence. That specific gap (high self-reported self_awareness, moderate corpus evidence) is one of the most diagnostic divergences available; surface it prominently in the Combined tab's Divergences and, when evidence supports, in `composite_character.blind_spots`.

### Writing the narratives

`ei_signals.<dim>.narrative` is 1–2 sentences specific to this subject on this dimension. Not the rubric anchor text; the lived pattern in this specific corpus. Every narrative must be followed by 2–4 evidence items: specific quotes, observed recurring patterns, or session references with context.

### What NOT to do with EI Signals

- **Do not extrapolate to emotional intelligence broadly.** The corpus shows user-to-Claude interactions. That is one slice of the subject's relational life. Do not write "low Empathy Calibration means low empathy in general" — it does not. It means: in this corpus, this specific behavioral proxy looked like this.
- **Do not produce a composite score.** The 6 dimensions are read individually.
- **Do not map directly to threads inside this block.** The extraction layer just extracts signals. Cross-frame mapping is host-layer work in `corpus_anchor_flags`.
- **Do not score a dimension >70 without specific evidence.** Low scores are the default when evidence is absent or thin.

## JSON schema

Top-level layout:
- `subject` — identity and provenance (always present)
- ABTI fields (`type_code`, `dimensions`, `cognitive_stack`, `strengths`, `blind_spots`, `activity_fingerprint`, `aiq`, etc.) — present in `logs` and `hybrid` modes
- `self_report` block (with nested `foundation`, `traits`, `attachment`, `mbti_translation`, `inferred_patterns`, `origins`, `weather`, etc.) — present in `quiz` and `hybrid` modes
- `view_log` / `view_self_report` — optional condensed per-lens tabs for hybrid renders

```jsonc
{
  "subject": {
    "name":                 "string",   // subject's name or handle
    "pronouns":             "string",   // "he/him", "she/her", "they/them"
    "type_code":            "string",   // ABTI code, e.g., "HIRE". Omit in quiz-only mode.
    "type_name":            "string",   // ABTI name, e.g., "The Contractor". Omit in quiz-only mode.
    "mbti_translation_code": "string",  // derived MBTI, e.g., "INFP". Omit in logs-only mode.
    "mbti_translation_name": "string",  // e.g., "The Mediator". Omit in logs-only mode.
    "mbti_translation_confidence": "moderate", // categorical "low"|"moderate"|"high", derived from threads. Omit in logs-only.
    "mbti_translation_confidence_pct": 62,     // numeric 0-100, min-axis distance from midpoint. Omit in logs-only.
    "combined_code":        "string",   // hybrid only: primary ABTI code; reflected-self summary in caption
    "tagline":              "string",   // one-line study subtitle (synthesizes both frames in hybrid)
    "region":               "string",   // inferred region or ""
    "sessions_analyzed":    "integer",
    "messages_analyzed":    "integer",
    "observation_span_days":"integer",
    "active_projects":      "integer",
    "observation_period":   "string",   // "YYYY-MM-DD → YYYY-MM-DD"
    "data_source":          "string"    // "logs" | "quiz" | "hybrid"
  },

  "introduction": ["paragraph", "paragraph", "paragraph"],

  "cognitive_stack": [
    { "position": "Dominant",   "name": "...", "description": "..." },
    { "position": "Auxiliary",  "name": "...", "description": "..." },
    { "position": "Tertiary",   "name": "...", "description": "..." },
    { "position": "Inferior",   "name": "...", "description": "..." }
  ],

  "dimensions": [
    { "name": "Axis A", "value": 0-100 },
    // ... exactly 6 items for the radar
  ],

  "strengths":   [{ "title": "...", "body": "..." }, ... ],                    // 7-8 items
  "blind_spots": [{ "title": "...", "body": "...", "remediation": "..." }, ... ],  // 6-7 items; each carries a concrete behavioural intervention

  "under_stress": {
    "loop":       "The behavioral loop the subject enters under sustained pressure — what they do repeatedly, automatically.",
    "trigger":    "The specific condition that initiates the stress response.",
    "expression": "The outward signal visible to collaborators — what it looks like from outside."
  },

  // ── Log-derived at_work / in_relationships ────────────────────────────
  // These are the ABTI behavioral versions, derived from session log observation.
  // They render in the Combined Analysis tab (sections 9–10), not in Base Analysis.
  // The Self-Assessment tab has its own quiz-derived versions under mbti.at_work
  // and mbti.in_relationships (sections 10–11 of the quiz panel). Keep them distinct:
  // the ABTI versions below describe observed patterns; the MBTI versions describe
  // type-theoretical expectations derived from quiz responses.
  "at_work": {
    "strengths":        "paragraph",
    "liabilities":      "paragraph",
    "preferred_team":   "paragraph",
    "decision_pattern": "paragraph"
  },

  "in_relationships": {
    "with_close_collaborators": "...",
    "with_new_people":          "...",
    "conflict_style":           "...",
    "emotional_availability":   "...",
    "trust_acceleration":       "..."
  },

  // core_beliefs renders in Base Analysis and Combined, with different section titles:
  //   Base Analysis tab: "Core coding beliefs" (section 07 of shared sections)
  //   Combined Analysis tab: "Core beliefs" (section 11)
  // It does NOT appear in the Self-Assessment tab.
  // Write these as operational working principles observed in session behavior —
  // first-person rules the subject appears to be running. Not personality traits
  // (those belong in the MBTI portrait) and not growth aspirations (those belong
  // in growth_pathway). Dry, assertive, evidence-grounded.
  "core_beliefs": [
    { "principle": "Output is reality", "body": "..." },
    // ... 7 items
  ],

  "signature_moments": [
    { "quote": "verbatim", "context": "why it matters" },
    // ... 5-8 items
  ],

  "case_studies": [
    {
      "title": "The X Incident",
      "hook": "One sentence — the sharpest possible statement of what this case proves. Not a description of what happened; the analytical finding. Leads the case, sets the frame.",
      "incident": "Full paragraph. What happened: timeline, technical specifics, scale. Include at least one verbatim quote from the corpus if available. This is the facts of the case — specific enough that a reader who hadn't seen the corpus could reconstruct the scene.",
      "pattern": "Full paragraph. What recurring trait this incident exemplifies. Reference at least one other session or context where the same behavior appeared — this is not a one-off, it's a signal. Name the mechanism: why does this happen, not just that it happens.",
      "contradiction": "Full paragraph. This is the analytical core. Where does the subject's self-image, stated intent, or apparent values diverge from what the logs show actually happened? Be precise about the gap — not 'sometimes inconsistent' but 'claimed X in session Y, did the opposite in session Z, three days later'. If there is no contradiction, find a different case study.",
      "evidence": "The 1–2 verbatim quotes that make the analysis non-deniable. Each quote must include exchange context: what the assistant said immediately before, and what followed. Pull the actual string; do not paraphrase or reconstruct. If the evidence is a behavioral pattern rather than a quote, describe the specific exchanges (session path, exchange number, what was said).",
      "cost": "Full paragraph. What this pattern cost: friction created, opportunity missed, relationship strained, output degraded. Be specific — not 'caused delays' but 'the process had already completed when the 30th status check arrived; the check was answered anyway; the session continued for another 40 minutes'. Name what would have gone differently.",
      "signal": "1–2 sentences. How this will surface again, under what specific conditions, and what it will look like when it does. Forward-looking; not a restatement of the incident."
    },
    // ... 3 items
  ],

  "growth_pathway": [
    { "title": "Short verb phrase", "body": "one paragraph" },
    // ... 5 items
  ],

  // ── CLAUDE.md recommendations (ABTI-sourced, logs and hybrid) ─────────
  // Renders as §06 in Base Analysis. A concrete punch-list of edits to the
  // subject's CLAUDE.md files — global (~/.claude/CLAUDE.md) and/or project
  // (./CLAUDE.md). Every item must be backed by a behavioural pattern the
  // logs actually show. No generic recommendations ("add more context"); only
  // specific rule additions/modifications/removals grounded in observed behaviour.
  "claude_md_recommendations": {
    "summary": "One paragraph (60–100 words) on how the current CLAUDE.md setup serves (or fails to serve) the behaviour patterns observed. Be specific — name one rule that's doing real work and one rule that's being ignored.",
    "items": [
      {
        "action":   "add | modify | remove",
        "target":   "global | project",            // which CLAUDE.md the edit applies to
        "current":  "verbatim quote of existing rule (for modify/remove; empty string for add)",
        "proposed": "exact text to add or replace to (for add/modify; empty string for remove)",
        "reason":   "One paragraph — which behavioural pattern justifies this change. Name the mechanism.",
        "evidence": "Verbatim log quote or specific stat that proves the pattern. 1–2 lines."
      }
      // ... 6–10 items total, mix of add/modify/remove. Skew toward *add* unless
      // the current CLAUDE.md is actively producing friction.
    ],
    "rewrites": {
      // Full post-rewrite drafts — the subject's CLAUDE.md files with every items[]
      // edit applied, preserving non-edited content verbatim. The renderer exposes
      // these through a "View full drafts" button on the section; clicking opens a
      // modal with copy-to-clipboard and download-as-.md controls. Provide both
      // "global" and "project" keys if both files have any items targeting them;
      // omit a key (or use empty string) if no items target that file.
      //
      // The drafts are full markdown file contents, not diffs. Structure:
      //   1. Preserve the frontmatter if any (some CLAUDE.md files have YAML).
      //   2. Keep unmodified sections/rules verbatim (including formatting + whitespace).
      //   3. Apply modify items: locate `current` text, replace with `proposed`.
      //   4. Apply add items: insert `proposed` text in a reasonable section
      //      (at the end of the file, or under an existing relevant heading).
      //   5. Apply remove items: delete the `current` text cleanly (remove the
      //      surrounding bullet/line, don't leave orphan punctuation).
      //
      // If the subject's CLAUDE.md was empty or did not exist, the draft is the
      // set of add-action proposed texts, organized under reasonable headings.
      "global":  "full markdown draft of ~/.claude/CLAUDE.md after applying all items where target=global",
      "project": "full markdown draft of ./CLAUDE.md after applying all items where target=project"
    }
  },

  // ── Environment recommendations (ABTI-sourced, logs and hybrid) ───────
  // Renders as §07 in Base Analysis. Recommendations for the subject's Claude Code
  // setup: skills, hooks, MCP servers, and subagent definitions. Each recommendation
  // must cite behaviour from the logs — either something that recurs and would be
  // better automated, or something configured that the subject isn't using.
  //
  // Required environment audit before writing this field: read the actual config
  // files the subject is using. See the ABTI subagent dispatch prompt for the list.
  "environment_recommendations": {
    "summary": "One paragraph (80–120 words) on the current Claude Code setup. What's overinstalled, what's carrying real weight, what's missing. Specific.",
    "skills": [
      {
        "action":   "add | modify | remove",
        "name":     "skill identifier (e.g., 'superpowers:brainstorming', 'codex:rescue', 'custom-skill-name')",
        "proposal": "For add: what the skill does and when it'd trigger. For modify: the exact change. For remove: why to uninstall.",
        "reason":   "One paragraph — which behavioural pattern it addresses.",
        "evidence": "Verbatim log quote or stat."
      }
      // ... 3–8 items
    ],
    "hooks": [
      { /* same shape as skills */ }
      // ... 2–6 items. Hooks intercept Claude Code events (SessionStart, PreToolUse,
      // PostToolUse, Stop, etc.) and run shell commands. Recommend hooks that would
      // catch a specific recurring behaviour, not generic automation.
    ],
    "mcp_servers": [
      { /* same shape. 'name' is the server name from .mcp.json */ }
      // ... 2–5 items. Recommend servers that would address a specific gap —
      // e.g., a notion MCP if the subject keeps pasting notion URLs, or a playwright
      // MCP if they keep asking for browser automation.
    ],
    "subagents": [
      { /* same shape. 'name' is the filesystem-agent identifier like 'abti-analyst' */ }
      // ... 2–5 items. Custom subagents defined at .claude/agents/*.md. Recommend
      // agents that would be invoked repeatedly with the same setup if the subject's
      // patterns show a recurring need.
    ]
  },

  "activity_fingerprint": {
    "peak_hours_utc":         "human-readable string",
    "hourly_activity":        [/* 24 integers, 0..n, indexed by UTC hour */],
    "message_length_distribution": [
      { "bucket": "Micro (1-10)",      "count": 38, "share": 10 },
      { "bucket": "Short (11-50)",     "count": 130, "share": 33 },
      { "bucket": "Medium (51-200)",   "count": 181, "share": 45 },
      { "bucket": "Long (201-500)",    "count": 37, "share": 9 },
      { "bucket": "Very long (500+)",  "count": 13, "share": 3 }
    ],
    "modal_length_chars":     "integer",
    "median_length_chars":    "integer",
    "mean_length_chars":      "integer",
    "session_concentration_note": "string",
    "platform_split": {
      "windows": { "sessions": 42, "hourly": [/* 24 ints — copy directly from corpus header */] },
      "macos":   { "sessions": 84, "hourly": [/* 24 ints — copy directly from corpus header */] }
    },                                        // omit keys for platforms with no sessions
    "platform_insight": "string"              // 1-2 sentences: what the timing pattern reveals behaviorally
  },

  // ── AIQ (AI Usability IQ) — present in "logs" and "hybrid" modes ──────
  // See the "AI Usability IQ (AIQ)" section above for the full rubric.
  // IQ-style scale, mean 100, SD 15, clamped 40-200. Composite is the weighted
  // harmonic mean of the 8 dimensions (weights documented in the rubric).
  "aiq": {
    "score":      134,        // composite, 40-200, weighted harmonic mean, rounded to integer
    "percentile": 96,         // 1-99, standard normal CDF from score
    "baseline_definition": "Claude Code user distribution, Claude's prior over the population (not empirically sampled).",
    "dimensions": {
      "prompt_precision":     { "score": 142, "narrative": "1-2 sentences specific to this subject",
                                "evidence": ["verbatim quote or pattern with context", "another"],
                                "improvement": "60-120 words: what specifically caps the score for THIS subject, and the concrete behavioural move that would push it higher. If the score is at 180+ (outlier ceiling), frame it as 'what would keep it here over time' rather than 'what would push it higher' — but still name something specific, not 'nothing to improve.'" },
      "tool_leverage":        { "score": 155, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." },
      "context_economy":      { "score": 118, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." },
      "iteration_discipline": { "score": 129, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." },
      "meta_tooling":         { "score": 161, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." },
      "pipeline_thinking":    { "score": 148, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." },
      "failure_recovery":     { "score": 112, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." },
      "stack_breadth":        { "score": 138, "narrative": "...", "evidence": ["...", "..."], "improvement": "..." }
    },
    "narrative": "2-3 sentence fingerprint of how this operator uses AI — the defining AIQ signature. Not a summary of the 8 dimensions; the shape of the engagement, named directly."
  },

  // ── EI Signals (corpus-derived) — present in "logs" and "hybrid" modes ──
  // See the "Corpus EI Signals" section above for the full rubric.
  // 6 observable interaction-level behaviors, scored 0-100 percentile against
  // a Claude Code user prior. NO composite score — dimensions stand alone.
  // Cross-anchor against threads happens in hybrid merge via corpus_anchor_flags.
  "ei_signals": {
    "baseline_definition": "Claude Code user distribution, Claude's prior over the population (not empirically sampled).",
    "dimensions": {
      "tone_regulation":      { "score": 82, "narrative": "1-2 sentences specific to this subject",
                                 "evidence": ["verbatim or pattern with session context", "another"] },
      "frustration_routing":  { "score": 75, "narrative": "...", "evidence": ["...", "..."] },
      "stress_markers":       { "score": 88, "narrative": "...", "evidence": ["...", "..."] },
      "credit_acknowledgment":{ "score": 42, "narrative": "...", "evidence": ["...", "..."] },
      "repair_behavior":      { "score": 58, "narrative": "...", "evidence": ["...", "..."] },
      "empathy_calibration":  { "score": 72, "narrative": "...", "evidence": ["...", "..."] }
    },
    "narrative": "2-3 sentence fingerprint of how this subject handles the emotional register of collaboration with Claude. Not a composite; the shape of the pattern, named directly."
  },

  "conclusion": [
    // 4–5 paragraphs for hybrid; 3–4 for logs-only. Each paragraph must be grounded
    // in specific evidence from the logs or quiz — no floating type theory.
    //
    // HYBRID paragraph order:
    //   1. SYNTHESIS — Where do the two frames converge? State the claim that neither
    //      instrument alone could produce. Name it directly and back it with evidence.
    //   2. PRODUCTIVE TENSION — Pick the most analytically interesting divergence from
    //      mbti.divergences[] and go deeper on the behavioral consequence. Not a summary
    //      of the divergence — an analysis of what it means for how this person operates.
    //   3. CHARACTEROLOGICAL PROJECTION — If these patterns compound over time, what does
    //      this person become? Not goals or action items (those live in growth_pathway).
    //      A forward characterization grounded in the current evidence.
    //   4. THE LIMIT — What neither instrument fully accounts for. The part of the person
    //      the data cannot reach. State it honestly.
    //   (Optional 5th paragraph for hybrid only: a single synthesizing claim — one tight
    //    assertion that holds the whole read together. No metaphors, no callbacks, no
    //    poetic closers. A sentence that would survive being quoted out of context.)
    //
    // LOGS-ONLY paragraph order: skip paragraph 1 (no quiz to synthesize against).
    //   Keep paragraphs 2–4 reframed for single-instrument evidence.
    //
    // HARD RULES:
    //   - No self-referential meta-commentary about the profile as an artifact.
    //   - No "the compass decides" or abstract metaphor stand-ins for actual analysis.
    //   - No "In conclusion", "Ultimately", "Taken together" opener constructions.
    //   - No growth-pathway action items — those belong in growth_pathway[].
    //   - Every claim must connect to specific log evidence, a quiz answer, or a
    //     named case study. Floating assertions are not allowed here.
    "paragraph",
    "paragraph",
    "paragraph",
    "paragraph"
  ],

  // ── Priority interventions (hybrid only, host-synthesized) ────────────
  // Renders as a capstone section in the Combined tab, before Closing. A curated
  // short-list of 3–5 items drawn from claude_md_recommendations and
  // environment_recommendations, ordered by impact + fit. This is the cross-frame
  // synthesis of the recommendation lists: the Base Analysis has the full punch-list;
  // Combined tells the subject which interventions matter *first* given their
  // particular cognitive architecture.
  //
  // The host synthesizes this during merge. Do NOT duplicate Base Analysis items
  // verbatim — the `why_it_fits` paragraph must add cross-frame reasoning that wouldn't
  // appear in either single-lens view. The MBTI reading supplies the WHY; the ABTI
  // supplies the WHAT; this section supplies the FIT.
  "priority_interventions": [
    {
      "title":             "Short imperative (5–10 words). Quote a specific identifier where possible — 'Add no-ceremony-praise rule to global CLAUDE.md' not 'Improve your CLAUDE.md'.",
      "what_to_change":    "One sentence — the exact intervention, citing specifics (rule text, skill name, config key).",
      "why_it_fits":       "One paragraph (60–100 words) — why this particular cognitive architecture makes this the right first lever. Cross-frame reasoning: reference both the MBTI function stack AND the behavioural drive architecture. Without this paragraph, the item is a duplicate of Base Analysis.",
      "source_category":   "claude_md | skill | hook | mcp_server | subagent",
      "projected_impact":  "One sentence — what changes if the subject implements it. Specific, not vague ('status-check pings drop from two-minute intervals to five' not 'better workflow')."
    }
    // ... 3–5 items total
  ],

  // ── Self-Report block — present in "quiz" and "hybrid" modes ─────────
  // Custom 14-thread instrument + ECR-R-18 attachment + Foundation + inferred patterns.
  // Threads are the sole trait taxonomy. MBTI is a derived legibility caption.
  "self_report": {
    "tagline":    "one-sentence self-report characterization (not a type tagline)",

    "foundation": {
      "age_band":                   "25-34",
      "relationship_status":        "committed_partnership",
      "relationship_history":       "multiple_long_bonds",
      "primary_domain":             "technical_creative",
      "close_friend_count":         "3-5",
      "introversion_self_estimate": { "with_strangers": 78, "with_close": 35 },
      "philosophical_orientation": {
        "religious_spiritual": 30,
        "purpose_driven":      80
      },
      "life_satisfaction": 72
    },

    "traits": {
      "threads": [
        {
          "key":             "finishing_drive",
          "name":            "Finishing drive",
          "situational":     false,
          "loads":           ["T01", "T04", "T09"],
          "signature_shape": null,
          "spread":          null,
          "reads": {
            "inner":    { "score": 32, "confidence": "moderate", "confidence_pct": 64 },
            "outer":    { "score": 32, "confidence": "moderate", "confidence_pct": 64 },
            "combined": { "score": 32, "confidence": "moderate", "confidence_pct": 64 }
          },
          "body":            "60-120 word interpretation of this thread's specific shape for this subject"
        },
        {
          "key":             "social_presence",
          "name":            "Social presence",
          "situational":     true,
          "loads":           ["T08", "T15", "C06a", "C06b"],
          "signature_shape": "split",
          "spread":          95,
          "reads": {
            "inner":    { "score": 99, "confidence": "high",     "confidence_pct": 78 },
            "outer":    { "score":  4, "confidence": "high",     "confidence_pct": 74 },
            "combined": { "score": 52, "confidence": "moderate", "confidence_pct": 58 }
          },
          "body":            "Body that names both contexts when shape is split or asymmetric. No numbers in prose."
        }
        // ... 14 threads total. Non-situational (6): finishing_drive, pattern_vision, risk_stance,
        // emotional_steadiness, emotional_reach, self_treatment — reads.inner == reads.outer == reads.combined.
        // Situational (8): trust_gradient, direct_speech, fair_play, patience, forgiveness_depth,
        // social_presence, vulnerability_visibility, identity_coherence — three distinct reads.
      ],
      "narrative":   ["paragraph", "paragraph", "paragraph"], // 3 paragraphs at thread level
      "strengths":   [{ "title": "...", "body": "...", "hypothesis": "..." }], // 4-6 items; body 40-80 words; hypothesis optional, 50-100 words (what the pattern means/does/signals)
      "shadows":     [{ "title": "...", "body": "...", "remediation": "...", "hypothesis": "..." }], // 3-5 items; body 40-80 words; remediation 50-100 words; hypothesis optional, 50-100 words
      "quiz_signals":[{ "quote": "...", "context": "..." }]                    // 3-4 pull-quotes
    },

    "inferred_patterns": {
      "summary":       "One-paragraph overview of the pattern-reading landscape.",
      "baseline_note": "Percentiles against an assumed general-adult prior.",
      "patterns": [
        {
          "key":             "adhd_pattern",
          "name":            "ADHD-pattern",
          "order":           1,
          "score":           78,
          "confidence":      "moderate",
          "confidence_pct":  64,
          "signal_sources":  ["trait", "corpus"],
          "subfactors": [
            { "name": "Interest-bound attention", "score": 91, "evidence": "..." }
          ],
          "interpretation":  "120-180 word reading specific to this subject. No sugarcoating high-confidence hits."
        }
        // ... 10 total in order: adhd_pattern, autism_spectrum, anxiety_pattern,
        // depressive_pattern, narcissistic_pattern, maladaptive_perfectionism,
        // rejection_sensitivity, avoidant_coping, machiavellian_pattern, callousness_disinhibition
      ]
    },

    "weather": [
      // Reflected-Self ONLY — 2-4 recurrent inner states the profile suggests this subject knows intimately.
      {
        "state":           "The Flat",
        "description":     "120-180 words reading the state from inside.",
        "familiarity":     "moderate",
        "familiarity_pct": 62,
        "signal_sources":  ["trait"]
      }
      // 2-4 total
    ],

    "origins": [
      // Reflected-Self ONLY — developmental hypotheses for 2-4 of the most distinctive patterns.
      // Do NOT render in Combined or view_log. Speculation is permitted here (carved-out exception).
      {
        "pattern":      "One-sentence name of the distinctive behavioural shape being explained (usually a pair/cluster).",
        "primary":      { "hypothesis": "120-180 word developmental reading...", "confidence": "high|moderate|low" },
        "alternatives": [ { "hypothesis": "60-120 word competing reading...", "confidence": "high|moderate|low" } ],
        "grounding":    "One sentence naming what in the self-report makes this fit this subject."
      }
      // 2-4 total
    ],

    "childhood_events": [
      // Reflected-Self ONLY — 2-4 EVENT-LAYER readings of specific childhood occurrences.
      // Distinct from `origins` (PATTERN-layer explanations) — this names the EVENT directly.
      // Examples: "Parentification", "Abusive caregiver", "Father incarcerated during formative
      // years", "Immigrant parents working multiple jobs", "Closeted queer adolescence", "Moved
      // countries at 8", "Chronic childhood illness". Leans heavily on Foundation fields
      // (parental_presence, parental_style_quality, childhood_ses, childhood_country,
      // birth_order, cultural_background) plus thread/attachment/inferred-pattern signals.
      {
        "event":          "Short EVENT-layer label — not pattern-layer, not vague. Name the event directly.",
        "reading":        "120-180 word interpretive reading. Plain English. State the claim directly with named confidence up-front ('High-confidence read: X' / 'At low confidence, Y'). No thread names, no numbers, no clinical-pattern labels as tags.",
        "confidence":     "low|moderate|high",
        "confidence_pct": 0,
        "signal_sources": ["foundation: parental_presence=parentified", "low self_treatment", "specific ECR-R items"],
        "grounding":      "one sentence naming what in THIS subject's profile makes this event reading fit"
      }
      // 2-4 total
    ],

    "attachment": {
      "anxiety":          28,                               // ECR-R anxiety percentile, 0-100 (from ECR-R-18)
      "avoidance":        41,                               // ECR-R avoidance percentile, 0-100
      "style":            "secure",                         // secure | preoccupied-anxious | dismissive-avoidant | fearful
      "style_confidence": 0.74,                             // 0-1; lower near quadrant boundaries
      "framing":          "current_partner",                // current_partner | past_partners | imagined | careful
      "narrative":        ["paragraph", "paragraph"],       // 1-3 paragraphs, attachment-theory vocabulary
      "in_relationships": {
        "with_close_collaborators": "...",
        "with_new_people":          "...",
        "conflict_style":           "...",
        "emotional_availability":   "...",
        "trust_acceleration":       "..."
      }
    },

    "mbti_translation": {
      "code":           "INFP",                             // aggregate across contexts
      "name":           "The Mediator",                     // from the standard 16-type table
      "confidence":     "moderate",                         // categorical low|moderate|high
      "confidence_pct": 62,                                 // numeric 0-100, min-axis distance × 2
      "derivation": {
        "E/I": "social_presence aggregate 33 → I (strong)",
        "S/N": "pattern_vision 82 → N (strong)",
        "T/F": "emotional_reach 68 + direct_speech 40 → T/F 64 → F (clear)",
        "J/P": "finishing_drive 61 → J (mild)"
      },
      "caveats":        "1-3 sentences naming what the letter collapse misses — typically a situational-thread spread that aggregation averages over.",
      // OPTIONAL — populated when social_presence OR direct_speech situational spread ≥22pt
      "contexts": {
        "inner": { "code": "ENFP", "name": "The Campaigner", "confidence": "moderate", "confidence_pct": 48, "derivation": {"E/I": "...", "S/N": "...", "T/F": "...", "J/P": "..."} },
        "outer": { "code": "INFP", "name": "The Mediator",   "confidence": "moderate", "confidence_pct": 50, "derivation": {"E/I": "...", "S/N": "...", "T/F": "...", "J/P": "..."} }
      }
    },

    "portrait":  ["paragraph", "paragraph", "paragraph"],   // 3-paragraph self-image synthesis. NO MBTI language.

    "at_work": {
      "strengths":        "How the thread pattern produces value in work contexts.",
      "liabilities":      "Where thread tensions or low scores create friction.",
      "preferred_team":   "Team environment inferred from the thread profile.",
      "decision_pattern": "How this person makes decisions, grounded in threads + attachment."
    },

    "contexts": [
      { "setting": "At work",           "body": "2-3 sentences" },
      { "setting": "In creative flow",  "body": "..." },
      { "setting": "Under pressure",    "body": "..." },
      { "setting": "In disagreement",   "body": "..." }
    ],

    // Full integrative case-formulation — the deepest interpretive section. Pulls every
    // signal (threads, attachment, inferred patterns, origins, weather, life context,
    // foundation, ERI, PSS, MBTI) into a single root-cause narrative. Speculation-permitted.
    "synthesis": {
      "lead": "1-2 sentences — single most load-bearing integrative finding, direct claim",
      "paragraphs": [
        "paragraph 1 (60-120 words) — integrates 2-3+ sections into a root-cause argument",
        "paragraph 2 (60-120 words) — different root-cause angle",
        "paragraph 3 (60-120 words) — another angle"
        /* 3-6 paragraphs total */
      ],
      "through_line": "1-2 sentences — the root narrative thread running through everything"
    },

    // Analytical conclusion — rendered as the final section of the Reflected-Self tab.
    // 3 paragraphs: (1) what the thread pattern + attachment + inferred patterns establish together,
    // (2) how the derived MBTI translation lands (what it captures, what it loses),
    // (3) the limit: what the self-report cannot reach.
    // Every claim traces to a thread, an attachment signal, an inferred-pattern reading, or an individual quiz item.
    "conclusion": [
      "paragraph 1 — what the thread pattern + attachment + inferred-patterns establish together",
      "paragraph 2 — the MBTI translation's strengths and limits for this specific subject",
      "paragraph 3 — the limit: what self-report cannot reach"
    ],

    // Hybrid only — cross-frame analysis against the ABTI log read
    "divergences": [
      {
        "axis_or_dim": "direct_speech (situational) vs ABTI Directness",
        "self_report_read": "direct_speech aggregate 62 — softens delivery in inner circle (inner 84, outer 40); situational spread 44.",
        "abti_read":   "Logs show ABTI Directness at 88 — cuts to numbers, minimal interpersonal softening in builder contexts.",
        "interpretation": "Context shift, not contradiction — the subject's inner-circle softening doesn't appear because Claude isn't inner circle. Full paragraph (150-250 words).",
        "evidence": "[specific quiz item + rating] vs [verbatim log quote with exchange context]"
      }
      // 2-4 items total, populated by host during hybrid merge
    ],

    // Hybrid only — behaviorally-anchored self-report flags
    "corpus_anchor_flags": [
      {
        "dimension":           "emotional_steadiness",         // thread name
        "self_report_pct":     78,                             // thread percentile from quiz
        "behavioral_signal":   "AIQ failure_recovery=112 + zero apparent panic markers across 321 sessions",
        "divergence_direction":"self_report_higher",           // self_report_higher | self_report_lower
        "interpretation":      "Self-report and behavior agree on a high emotional-steadiness floor. Flag here only if they diverge."
      }
      // 0-6 items total, populated by host during hybrid merge from corpus proxies
    ]
  },

  // Optional — only present in hybrid profiles to power per-lens views in render.py.
  // "view_log" holds a condensed log-only (ABTI) analysis; "view_quiz" holds a condensed quiz-only (MBTI) analysis.
  // Both are rendered in their respective tabs; "combined" uses the top-level fields.
  "view_log": {
    "type_code":       "HIRE",
    "type_name":       "The Contractor",
    "tagline":         "string",
    "dimensions":      [/* same schema as top-level dimensions */],
    "introduction":    ["paragraph", "paragraph", "paragraph"],
    "cognitive_stack": [/* same schema as top-level cognitive_stack */],
    "strengths":       [/* same schema */],
    "blind_spots":     [/* same schema */]
  },

  "view_self_report": {
    "mbti_translation_code":     "INFP",
    "mbti_translation_name":     "The Mediator",
    "tagline":                   "string",
    "foundation":                {/* full schema as self_report.foundation */},
    "traits":                    {/* full schema as self_report.traits */},
    "inferred_patterns":         {/* full schema as self_report.inferred_patterns */},
    "origins":                   [/* full schema as self_report.origins */],
    "weather":                   [/* full schema as self_report.weather */],
    "attachment":                {/* full schema as self_report.attachment */},
    "mbti_translation":          {/* full schema as self_report.mbti_translation */},
    "portrait":                  ["paragraph", "paragraph", "paragraph"],
    "at_work":                   {/* full schema as self_report.at_work */},
    "contexts":                  [/* full schema as self_report.contexts */],
    "conclusion":                [/* full schema as self_report.conclusion */]
    // NOTE: view_self_report is what the Reflected-Self tab actually renders from in hybrid mode.
    // Any field you want visible in that tab must be present here, not just in top-level self_report.
  },

  // Hybrid only. Subject-specific prose for the "Two instruments" section in the Combined tab.
  // render.py reads these instead of its static fallback text when present.
  "instruments": {
    "abti_body":        "2–3 sentences specific to this subject's ABTI read. Name the defining behavioral pattern the log revealed, the session count and span, and what the record shows that self-report alone could not surface.",
    "self_report_body": "2–3 sentences specific to this subject's self-report read. Name the most extreme thread (or situational-spread asymmetry), the attachment style, and the self-insight the quiz surfaced — what the subject understands about themselves that the behavioral record confirms but does not directly name. Do NOT lead with the MBTI translation."
  }
}
```

### ABTI MINIMAL SKELETON — emit this shape exactly

Copy this structure verbatim when writing `generated/abti-profile.json` (or the top level of `generated/profile.json` for a standalone Path 1 run). Key names are exact; don't substitute synonyms. Replace the `"..."` placeholders with real content; keep the array lengths noted in the comments.

```json
{
  "subject": {
    "name": "...",
    "pronouns": "...",
    "type_code": "...",
    "type_name": "...",
    "tagline": "...",
    "region": "",
    "sessions_analyzed": 0,
    "messages_analyzed": 0,
    "observation_span_days": 0,
    "active_projects": 0,
    "observation_period": "YYYY-MM-DD -> YYYY-MM-DD",
    "data_source": "logs"
  },
  "introduction": ["...", "...", "..."],
  "dimensions": [
    {"name": "Ambition",        "value": 0},
    {"name": "Directness",      "value": 0},
    {"name": "Delegation",      "value": 0},
    {"name": "Visual Acuity",   "value": 0},
    {"name": "Self-Awareness",  "value": 0},
    {"name": "Patience",        "value": 0}
  ],
  "cognitive_stack": [
    {"position": "Dominant",  "name": "...", "description": "..."},
    {"position": "Auxiliary", "name": "...", "description": "..."},
    {"position": "Tertiary",  "name": "...", "description": "..."},
    {"position": "Inferior",  "name": "...", "description": "..."}
  ],
  "strengths":   [ {"title": "...", "body": "..."} /* 7-8 total */ ],
  "blind_spots": [ {"title": "...", "body": "...", "remediation": "..."} /* 6-7 total */ ],
  "under_stress": { "loop": "...", "trigger": "...", "expression": "..." },
  "at_work": {
    "strengths": "...", "liabilities": "...",
    "preferred_team": "...", "decision_pattern": "..."
  },
  "in_relationships": {
    "with_close_collaborators": "...",
    "with_new_people": "...",
    "conflict_style": "...",
    "emotional_availability": "...",
    "trust_acceleration": "..."
  },
  "core_beliefs": [ {"principle": "...", "body": "..."} /* 7 total */ ],
  "signature_moments": [ {"quote": "...", "context": "..."} /* 5-8 total */ ],
  "case_studies": [
    {
      "title": "...", "hook": "...", "incident": "...", "pattern": "...",
      "contradiction": "...", "evidence": "...", "cost": "...", "signal": "..."
    }
    /* 3 total */
  ],
  "growth_pathway": [ {"title": "...", "body": "..."} /* 5 total */ ],
  "claude_md_recommendations": {
    "summary": "...",
    "items": [
      {
        "action": "add", "target": "global",
        "current": "", "proposed": "...",
        "reason": "...", "evidence": "..."
      }
      /* 6-10 total, mix of add/modify/remove */
    ],
    "rewrites": {
      "global":  "# User CLAUDE.md\n\nFull post-rewrite markdown content of the global file...",
      "project": "# Project CLAUDE.md\n\nFull post-rewrite markdown content of the project file..."
    }
  },
  "environment_recommendations": {
    "summary": "...",
    "skills":      [ {"action": "add",    "name": "...", "proposal": "...", "reason": "...", "evidence": "..."} /* 3-8 */ ],
    "hooks":       [ {"action": "add",    "name": "...", "proposal": "...", "reason": "...", "evidence": "..."} /* 2-6 */ ],
    "mcp_servers": [ {"action": "add",    "name": "...", "proposal": "...", "reason": "...", "evidence": "..."} /* 2-5 */ ],
    "subagents":   [ {"action": "add",    "name": "...", "proposal": "...", "reason": "...", "evidence": "..."} /* 2-5 */ ]
  },
  "activity_fingerprint": {
    "peak_hours_utc": "UTC 02:00, UTC 22:00",
    "hourly_activity": [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    "message_length_distribution": [
      {"bucket": "Micro (1-10)",     "count": 0, "share": 0},
      {"bucket": "Short (11-50)",    "count": 0, "share": 0},
      {"bucket": "Medium (51-200)",  "count": 0, "share": 0},
      {"bucket": "Long (201-500)",   "count": 0, "share": 0},
      {"bucket": "Very long (500+)", "count": 0, "share": 0}
    ],
    "modal_length_chars": 0,
    "median_length_chars": 0,
    "mean_length_chars": 0,
    "session_concentration_note": "...",
    "platform_split": {
      "windows": {"sessions": 0, "hourly": [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]},
      "macos":   {"sessions": 0, "hourly": [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]}
    },
    "platform_insight": "..."
  },
  "aiq": {
    "score": 100,
    "percentile": 50,
    "baseline_definition": "Claude Code user distribution, Claude's prior over the population (not empirically sampled).",
    "dimensions": {
      "prompt_precision":     {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "tool_leverage":        {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "context_economy":      {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "iteration_discipline": {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "meta_tooling":         {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "pipeline_thinking":    {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "failure_recovery":     {"score": 100, "narrative": "...", "evidence": ["...", "..."]},
      "stack_breadth":        {"score": 100, "narrative": "...", "evidence": ["...", "..."]}
    },
    "narrative": "..."
  },
  "ei_signals": {
    "baseline_definition": "Claude Code user distribution, Claude's prior over the population (not empirically sampled).",
    "dimensions": {
      "tone_regulation":       {"score": 50, "narrative": "...", "evidence": ["...", "..."]},
      "frustration_routing":   {"score": 50, "narrative": "...", "evidence": ["...", "..."]},
      "stress_markers":        {"score": 50, "narrative": "...", "evidence": ["...", "..."]},
      "credit_acknowledgment": {"score": 50, "narrative": "...", "evidence": ["...", "..."]},
      "repair_behavior":       {"score": 50, "narrative": "...", "evidence": ["...", "..."]},
      "empathy_calibration":   {"score": 50, "narrative": "...", "evidence": ["...", "..."]}
    },
    "narrative": "..."
  },
  "conclusion": ["...", "...", "..."]
}
```

### SELF-REPORT MINIMAL SKELETON — emit this shape exactly

For `generated/self-report-profile.json`, wrap the whole thing in a `{ "subject": {...}, "self_report": { ... } }` envelope. Subject fields shared with the ABTI half are optional for the self-report subagent; the merge script reads from the ABTI file.

```json
{
  "subject": {
    "name": "...", "pronouns": "...",
    "data_source": "quiz"
  },
  "self_report": {
    "tagline": "...",
    "foundation": {
      "age_band": "...", "relationship_status": "...", "relationship_history": "...",
      "primary_domain": "...", "close_friend_count": "...",
      "introversion_self_estimate": { "with_strangers": 0, "with_close": 0 },
      "philosophical_orientation": { "religious_spiritual": 0, "purpose_driven": 0 },
      "life_satisfaction": 0,
      "birth_order": "only|oldest|middle|youngest|twin|blended|prefer_not_to_say",
      "cultural_background": "east_asian|south_asian|se_asian|middle_eastern|african|western_european|eastern_european|latin_american|north_american|caribbean|pacific_islander|indigenous|mixed|other|prefer_not_to_say",
      "childhood_country": "free-text",
      "parental_presence": "both_present|one_present|parents_working_helper|intermittent|absent|parentified|mixed|prefer_not_to_say",
      "parental_style_quality": "warm_authoritative|strict_authoritarian|permissive|neglectful|enmeshed|volatile|abusive|mixed|prefer_not_to_say",
      "childhood_ses": "poverty|working_class|lower_middle|middle|upper_middle|wealthy|fluctuating|prefer_not_to_say"
    },
    "traits": {
      "threads": [
        /* Non-situational threads (6): reads.inner == reads.outer == reads.combined (triplicated). signature_shape: null, spread: null. */
        { "key": "finishing_drive",          "name": "Finishing drive",          "situational": false, "loads": [], "signature_shape": null, "spread": null,
          "reads": { "inner": {"score": 0, "confidence": "low|moderate|high", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low|moderate|high", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low|moderate|high", "confidence_pct": 0} }, "body": "..." },
        { "key": "pattern_vision",           "name": "Pattern vision",           "situational": false, "loads": [], "signature_shape": null, "spread": null, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "risk_stance",              "name": "Risk stance",              "situational": false, "loads": [], "signature_shape": null, "spread": null, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "emotional_steadiness",     "name": "Emotional steadiness",     "situational": false, "loads": [], "signature_shape": null, "spread": null, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "emotional_reach",          "name": "Emotional reach",          "situational": false, "loads": [], "signature_shape": null, "spread": null, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "self_treatment",           "name": "Self-treatment",           "situational": false, "loads": [], "signature_shape": null, "spread": null, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        /* Situational threads (8): three distinct reads, signature_shape ∈ {center|consistent|split|asymmetric}, spread = |inner-outer|. */
        { "key": "trust_gradient",           "name": "Trust gradient",           "situational": true,  "loads": [], "signature_shape": "center|consistent|split|asymmetric", "spread": 0,
          "reads": { "inner": {"score": 0, "confidence": "low|moderate|high", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low|moderate|high", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low|moderate|high", "confidence_pct": 0} }, "body": "..." },
        { "key": "direct_speech",            "name": "Direct speech",            "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "fair_play",                "name": "Fair play",                "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "patience",                 "name": "Patience with others",     "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "forgiveness_depth",        "name": "Forgiveness depth",        "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "social_presence",          "name": "Social presence",          "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "vulnerability_visibility", "name": "Vulnerability visibility", "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." },
        { "key": "identity_coherence",       "name": "Identity coherence",       "situational": true,  "loads": [], "signature_shape": "center", "spread": 0, "reads": { "inner": {"score": 0, "confidence": "low", "confidence_pct": 0}, "outer": {"score": 0, "confidence": "low", "confidence_pct": 0}, "combined": {"score": 0, "confidence": "low", "confidence_pct": 0} }, "body": "..." }
      ],
      "narrative":   ["...", "...", "..."],
      "hypothesis":  "...",                                       /* optional — 100-180 words interpretive reading of the overall signature */
      "strengths":   [ {"title": "...", "body": "...", "hypothesis": "..."} /* 4-6; body 40-80 words (concise behavioural pattern); hypothesis optional, 50-100 words (interpretive reading of what the pattern means/does) */ ],
      "shadows":     [ {"title": "...", "body": "...", "remediation": "...", "hypothesis": "..."} /* 3-5; body 40-80 words; remediation 50-100 words concrete intervention; hypothesis optional, 50-100 words (interpretive reading of what the pattern means/does) */ ],
      "quiz_signals":[ {"quote": "...", "context": "..."} /* 3-4 */ ]
    },
    "inferred_patterns": {
      "summary": "...", "baseline_note": "...",
      "patterns": [
        { "key": "adhd_pattern",              "name": "ADHD-pattern",                       "order": 1, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "autism_spectrum",           "name": "Autism-spectrum traits",             "order": 2, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "anxiety_pattern",           "name": "Anxiety pattern",                    "order": 3, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "depressive_pattern",        "name": "Depressive pattern",                 "order": 4, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "narcissistic_pattern",      "name": "Narcissistic pattern",               "order": 5, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "maladaptive_perfectionism", "name": "Maladaptive perfectionism",          "order": 6, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "rejection_sensitivity",     "name": "Rejection sensitivity",              "order": 7, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "avoidant_coping",           "name": "Avoidant coping pattern",            "order": 8, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "machiavellian_pattern",     "name": "Machiavellian pattern",              "order": 9, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ },
        { "key": "callousness_disinhibition", "name": "Callousness/disinhibition (Psychopathy)", "order": 10, "score": 0, "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["trait"], "subfactors": [], "interpretation": "...", "hypothesis": "..." /* optional, 80-150 words */ }
      ]
    },
    "origins": [
      { "pattern": "...", "primary": {"hypothesis": "...", "confidence": "low|moderate|high"}, "alternatives": [], "grounding": "..." }
      /* 2-4 total */
    ],
    "weather": [
      { "state": "...", "description": "...", "familiarity": "low|moderate|high", "familiarity_pct": 0, "signal_sources": ["trait"] }
      /* 2-4 total */
    ],
    "life_context": [
      { "context": "...", "reading": "...", "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["..."], "grounding": "..." }
      /* 0-4 total; speculative current-life-circumstance readings; most at low confidence */
    ],
    "childhood_events": [
      { "event": "...", "reading": "...", "confidence": "low|moderate|high", "confidence_pct": 0, "signal_sources": ["..."], "grounding": "..." }
      /* 2-4 total; event-layer labels, NOT pattern-layer (e.g. "Parentification" not "Avoidant attachment formation"); confidence does calibration, prose states the claim directly */
    ],
    "conjecture": [
      { "claim": "...", "reasoning": "...", "confidence": "low|moderate", "confidence_pct": 35, "signal_sources": ["..."], "falsifier": "..." }
      /* 3-5 total; bold-speculation zone, far-fetched-but-worth-stating allowed; confidence capped at moderate (HIGH IS BANNED), confidence_pct 15-55; falsifier mandatory; at least one item genuinely far-fetched */
    ],
    "attachment": {
      "anxiety":   0, "avoidance": 0,
      "style":     "secure",
      "style_confidence": 0.0,
      "framing":   "current_partner|past_partners|imagined|careful",
      "narrative": ["...", "..."],
      "in_relationships": {
        "with_close_collaborators": "...",
        "with_new_people": "...",
        "conflict_style": "...",
        "emotional_availability": "...",
        "trust_acceleration": "..."
      },
      "hypothesis": "..."                                         /* optional — 120-200 words developmental reading of this attachment formation */
    },
    "mbti_translation": {
      "code": "INFP", "name": "The Mediator",
      "confidence": "low|moderate|high",
      "confidence_pct": 0,
      "derivation": { "E/I": "...", "S/N": "...", "T/F": "...", "J/P": "..." },
      "caveats": "...",
      "contexts": {
        "inner": { "code": "ENFP", "name": "The Campaigner", "confidence": "low|moderate|high", "confidence_pct": 0, "derivation": {"E/I":"...","S/N":"...","T/F":"...","J/P":"..."} },
        "outer": { "code": "INFP", "name": "The Mediator",   "confidence": "low|moderate|high", "confidence_pct": 0, "derivation": {"E/I":"...","S/N":"...","T/F":"...","J/P":"..."} }
      },
      "hypothesis": "..."                                         /* optional — 80-150 words reading of what the code is really pointing at for this specific person */
    },
    "portrait": ["...", "...", "..."],
    "at_work": { "strengths": "...", "liabilities": "...", "preferred_team": "...", "decision_pattern": "..." },
    "contexts": [
      {"setting": "At work",          "body": "..."},
      {"setting": "In creative flow", "body": "..."},
      {"setting": "Under pressure",   "body": "..."},
      {"setting": "In disagreement",  "body": "..."}
    ],
    "synthesis": {
      "lead": "1-2 sentences — the single most load-bearing integrative finding",
      "paragraphs": ["para 1", "para 2", "para 3" /* 3-6 total, 60-120 words each, each integrates 2-3+ sections */],
      "through_line": "1-2 sentences — the root narrative thread running through everything"
    },
    "conclusion": ["...", "...", "..."],

    "pss": {
      "inner":    { "score": 0, "percentile": 0, "band": "center-clustered|average|defined|strong|very-strong",
                    "mean_extremity": 0,
                    "per_thread": [ {"key": "finishing_drive", "name": "Finishing drive", "score": 0, "z_score": 0, "extremity": 0, "percentile_pos": 0, "position_band": "mid", "direction_weight": 1} /* 14 total */ ],
                    "narrative": "..." },
      "outer":    { "score": 0, "percentile": 0, "band": "center-clustered|average|defined|strong|very-strong",
                    "mean_extremity": 0,
                    "per_thread": [ {"key": "finishing_drive", "name": "Finishing drive", "score": 0, "z_score": 0, "extremity": 0, "percentile_pos": 0, "position_band": "mid", "direction_weight": 1} /* 14 total */ ],
                    "narrative": "..." },
      "combined": { "score": 0, "percentile": 0, "band": "center-clustered|average|defined|strong|very-strong",
                    "mean_extremity": 0, "gap_extremity_mean": 0, "composite_extremity": 0,
                    "per_thread": [ {"key": "social_presence", "name": "Social presence", "score": 0, "z_score": 0, "extremity": 0, "percentile_pos": 0, "position_band": "mid", "direction_weight": 1, "gap": 0, "gap_extremity": 0, "signature_shape": "split|consistent|asymmetric|center|null"} /* 14 total */ ],
                    "narrative": "..." },
      "baseline_definition": "..."
    },
    "eri": {
      "score": 0, "percentile": 0,
      "confidence": "low|moderate|high", "confidence_pct": 0,
      "sub_factors": {
        "self_awareness":         { "score": 0, "narrative": "..." },
        "emotional_attunement":   { "score": 0, "narrative": "..." },
        "relational_navigation":  { "score": 0, "narrative": "..." },
        "self_regulation":        { "score": 0, "narrative": "..." }
      },
      "caveats": "...",
      "baseline_definition": "...",
      "narrative": "...",
      "hypothesis": "..."                                         /* optional — 100-180 words reading of calibration risk / sub-factor interaction */
    }
  }
}
```

## Example invocation

**Logs only (Path 1)** — user says "regenerate my profile":

Host steps:
1. Check `RAWEVERYTHING/processed/corpus.txt` exists. If missing, tell user to run `python run.py`.
2. Dispatch one ABTI subagent via the Agent tool with the standalone Path 1 prompt (see "Host dispatch flow").
3. Subagent reads corpus.txt (three-pass), writes `generated/profile.json`, runs render.
4. Report the output path.

**Quiz only (Path 2)** — user provides a non-empty `quiz-results.json`:

Host steps:
1. Check `quiz-results.json` exists.
2. **Check it has answer data**: `traits.raw_responses` and/or `attachment.raw_responses` must be non-empty (length > 0). If both are empty, treat the file as a stale artifact from a broken submission — do NOT dispatch the subagent against it. Re-prompt the user to retake the quiz via `run.py` so `quiz.html` can regenerate a proper file. (The current `quiz.html` refuses to produce empty JSONs, so a fresh run always yields valid data; this check is for legacy/hand-edited files.)
3. Dispatch one self-report-analyst subagent via the Agent tool with the standalone Path 2 prompt.
4. Subagent reads quiz-results.json, writes `generated/profile.json`, runs render.
5. Report the output path.

**Hybrid (Path 3)** — both inputs exist with real data:

Host steps:
1. Check both `RAWEVERYTHING/processed/corpus.txt` and `quiz-results.json` exist, and that `quiz-results.json` passes the same non-empty-content check as Path 2 (step 2 above). If the quiz is empty, fall back to Path 1 (logs only) rather than dispatching a self-report-analyst against an empty file.
2. Dispatch both subagents in parallel (two Agent tool calls in a single message) with hybrid-half prompts: abti-analyst + self-report-analyst.
3. After both return, read `generated/abti-profile.json` and `generated/self-report-profile.json`.
4. Compute `corpus_anchor_flags` — behavioral-anchoring of self-report against corpus proxies. Patch flags into `self-report-profile.json`.
5. Synthesize the cross-frame prose: tagline, 3-paragraph introduction, 4-paragraph conclusion, 2–4 divergences, instruments (abti_body + self_report_body), priority_interventions. Write to `generated/hybrid-prose.json`.
6. Run `python src/merge.py generated/abti-profile.json generated/self-report-profile.json generated/hybrid-prose.json generated/profile.json`.
7. Run `python src/render.py generated/profile.json profile.html`.
8. Report the output path.
