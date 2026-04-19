#!/usr/bin/env python3
"""Render an ABTI profile.json into a long-form editorial HTML page.

Usage:
    python render.py profile.json profile.html

profile.json may contain optional view_log / view_quiz objects to enable the
Base / Self-Assessment / Combined lens switcher.  When absent, the unavailable
tabs render as null-state placeholders.
"""

from __future__ import annotations

import html
import json
import math
import sys
from pathlib import Path


# ---------- Type roster --------------------------------------------------

_TYPES_DATA = [
    # ── Regular types ────────────────────────────────────────────────────────
    {
        "code": "CUSS", "name": "The Curser", "hidden": False,
        "signal": "Profanity in >15% of messages",
        "intro": "Swearing isn't hostility — it's register. High-profanity users tend to be direct, low-ceremony, and trust that the model can handle unfiltered communication. The profanity is a social signal, not a performance. Often the most efficient communicators in the dataset.",
        "intro2": "The Curser has usually been the most capable person in several previous rooms. They've learned that politeness often masks imprecision — the well-crafted please-and-thank-you request frequently buries the actual need under social scaffolding. Stripping that scaffolding is efficiency, not rudeness. The profanity is a signal: this person trusts you with their actual voice.",
        "strengths": [
            {"title": "High-precision prompting", "body": "What you see is what they mean. No performative framing, no hedging. The ask is the ask, and it arrives without ceremony."},
            {"title": "Low edit cycles", "body": "Directness collapses revision loops. When they say 'wrong' they mean it precisely; when they say 'good' they mean it exactly. Less interpretation overhead."},
            {"title": "Honest signal", "body": "The model gets genuine feedback. A Curser who stops swearing is a Curser who's checked out — the register is the engagement indicator."},
        ],
        "blind_spots": [
            {"title": "Assumed context", "body": "The same directness that produces clean prompts can produce underspecified ones. 'Fix this' contains a lot of assumed context that Claude often doesn't have."},
            {"title": "Patience threshold", "body": "Directness as a value can become impatience as behavior. When output quality requires iteration, frustration degrades the prompting."},
            {"title": "Intimidation effect", "body": "In collaborative contexts, unfiltered register can be misread as hostility, especially by systems or people calibrated to formal input."},
        ],
        "communication": "Messages are short, declarative, and stripped of ceremony. Punctuation is optional. The ask usually arrives in the first sentence. Sessions have a clipped, percussive rhythm: task, output, task, output. When something goes wrong, the feedback is immediate and precise — not 'this doesn't quite match' but 'wrong.'",
        "work_patterns": "Works in bursts. Sessions cluster around specific outcomes: they show up with a concrete task, work through it, and close out. Rarely uses Claude for exploratory thinking — arrives with the shape of the problem already formed and wants execution help, not co-thinking.",
        "growth_edge": "The ceiling is in shifting from output-extraction to output-design. The directness is already there; what's missing is the willingness to invest briefly in framing. A sentence of context transforms 'good enough' into 'exactly right.' The Curser who learns this becomes a Claude power user without sacrificing any of the register that makes them effective.",
    },
    {
        "code": "CLIENT", "name": "The Client", "hidden": False,
        "signal": "Revision requests >10 times",
        "intro": "Treats each output as a first draft requiring editorial approval. Not indecision — a quality bar. The Client knows exactly what they want; they just need the output to evolve toward it through successive refinement. Every round of notes is intentional.",
        "intro2": "The Client has a clear mental image of the target, and they know when output doesn't match it. This is not frustration with Claude — it's editorial discipline applied to AI collaboration. Each round of notes is a narrowing: the Client is not changing their mind, they are triangulating toward a target that was always fixed. The revision count is a measure of precision, not indecision.",
        "strengths": [
            {"title": "Output quality ceiling", "body": "Nobody produces better final product. The iterative process surfaces details that single-pass users miss entirely."},
            {"title": "Clear mental model", "body": "The Client always knows what they want. Their precision with feedback is evidence of precision with thought — the standard is consistent."},
            {"title": "Accumulated calibration", "body": "By the fifth revision, Claude has an extremely detailed understanding of the Client's preferences. Later sessions benefit from this built-up context."},
        ],
        "blind_spots": [
            {"title": "Diminishing returns", "body": "Past a point, each revision round produces less improvement. The Client may not notice when they've moved from 85% to 87% and are spending effort on marginal gain."},
            {"title": "Implicit standard", "body": "The Client's internal target is precise but often inarticulate. Feedback can feel clear to them and opaque to Claude — what's obvious is sometimes not in the notes."},
            {"title": "Velocity cost", "body": "The back-and-forth is genuinely slow. Use cases that reward speed over perfection don't suit the Client's working style."},
        ],
        "communication": "Revision notes are dense and specific. The Client doesn't say 'this isn't right' — they say 'paragraph three reads as tentative; the tone should carry conviction.' They are often better at identifying what's wrong than articulating what right looks like. Sessions have a manuscript quality: multiple drafts exist, each annotated.",
        "work_patterns": "Work is fundamentally iterative. The Client plans for revision; a single-pass output is treated as a draft, not a deliverable. They use Claude for high-stakes written output where the quality bar justifies the cycle time.",
        "growth_edge": "The Client who learns to front-load their quality bar — to write a detailed brief rather than iterating from a bare prompt — compresses the revision cycle dramatically. The target has always been clear; the growth is in externalizing it earlier. A three-paragraph brief and two revision rounds yields better output than ten rounds from a one-sentence prompt.",
    },
    {
        "code": "YAPPER", "name": "Certified Yapper", "hidden": False,
        "signal": "Long preambles; can't get to the ask",
        "intro": "Context-first thinker. Every request is preceded by backstory, alternatives considered, and broader situation. The actual question often arrives in the final sentence. Yappers produce rich context but can bury the task. Preamble length correlates with anxiety, not complexity.",
        "intro2": "The Yapper's verbosity is not disorganized thinking — it's the way they process. By the time the actual question arrives, the Yapper has already worked through the problem from multiple angles. The preamble is the cognitive work made visible. Claude benefits from it, even if the interaction surface is chatty: Yappers provide exceptional context by accident.",
        "strengths": [
            {"title": "Context richness", "body": "Claude gets the full situation. The pre-ask narration usually contains everything needed to give a genuinely useful response."},
            {"title": "Self-documentation", "body": "Long preambles tend to clarify the Yapper's own thinking. Sessions serve a dual function: work output and cognitive pre-processing."},
            {"title": "Problem articulation", "body": "The extended setup often surfaces the real issue rather than the presenting one — the actual problem emerges through the narration."},
        ],
        "blind_spots": [
            {"title": "Buried ask", "body": "The actual request can get lost in context. Claude sometimes responds to the preamble rather than the question."},
            {"title": "Anxiety transfer", "body": "Preamble length correlates with anxiety. When stressed, the Yapper overprepares the context and underprepares the ask."},
            {"title": "Session overhead", "body": "Very long messages create unnecessary back-and-forth when the core question is simple. The richness has a latency cost."},
        ],
        "communication": "Messages are dense paragraphs, often multi-part. The opening typically addresses stakes and context before any request; the request, when it arrives, is usually qualified with further caveats. The writing has a stream-of-consciousness quality — ideas arrive in the order they're thought, not in order of relevance to Claude.",
        "work_patterns": "The Yapper thinks by talking. Sessions function as a workspace: Claude is the patient interlocutor while the Yapper works out what they actually need. This is not inefficiency — it's a legitimate and often excellent way to use AI. The problem occurs only when the Yapper mistakes the process for the output.",
        "growth_edge": "The Yapper who learns to write the question first — one sentence at the top — and then add the context below, finds that their native verbosity becomes a superpower. The context is still there, still useful; but it stops burying the ask. The structural inversion takes thirty seconds and halves the revision rate.",
    },
    {
        "code": "DRY", "name": 'The "K" Whisperer', "hidden": False,
        "signal": "Sub-15-char messages, no punctuation",
        "intro": "Minimal viable communication. Responses are one word, no caps, no punctuation. Either deeply confident in ambient context, or treating Claude as a search box. The brevity is a filter: if Claude can't figure it out, the session isn't worth more input.",
        "intro2": "The DRY user has made a calculation: the model should be able to infer from context. Sometimes this is correct. Sometimes it's an overestimate of shared understanding. The brevity is a trust test, consciously or not: if Claude can interpret 'k go' accurately, the session is working. If not, the session wasn't worth more words.",
        "strengths": [
            {"title": "High signal-to-noise", "body": "No padding, no performance. Each word carries weight. When the DRY user says something, it matters."},
            {"title": "Fast session rhythm", "body": "Can produce significant output in a short window because there's no friction in the intake phase."},
            {"title": "Confident delegation", "body": "The absence of hedging means Claude can operate without constant check-ins. High implicit trust in execution."},
        ],
        "blind_spots": [
            {"title": "Context collapse", "body": "Minimum-viable messages frequently lack context needed for a good response. The inference tax gets paid in output quality."},
            {"title": "Undetectable dissatisfaction", "body": "A DRY user who doesn't like the output will often just stop responding. Claude can't distinguish disengagement from satisfaction."},
            {"title": "Feature blindness", "body": "Using Claude as a search box leaves most of its actual capability untouched. The DRY mode forecloses exploration."},
        ],
        "communication": "Messages are laconic to the point of crypticism. Greetings are absent. Punctuation is an afterthought. There is often a single-word task and an implied expectation of full execution: 'summarize' with no other context. The sessions feel like command-line interfaces — input, output, next input.",
        "work_patterns": "Task-based, transactional, completion-oriented. The DRY user shows up with a specific thing they need done and leaves when it's done. No exploration, no riffing. Claude is a utility, and utilities don't require conversation.",
        "growth_edge": "The DRY user who adds a single sentence of context to each message discovers that output quality jumps disproportionately. Five words of context, significant return. The growth trajectory is usually rapid because the existing mental model is efficient — they just need to calibrate the minimum context threshold upward by one notch.",
    },
    {
        "code": "ASAP", "name": "Mr. ASAP", "hidden": False,
        "signal": '"quick/urgent/hurry" appears frequently',
        "intro": "Time pressure is the dominant frame. Every task is a five-minute task regardless of scope. The urgency is sometimes real, often habitual. ASAP types ship fast and patch later — velocity is the value. The 'quick' in 'quick question' is never accurate.",
        "intro2": "The ASAP type has internalized velocity as the primary virtue. Some of this is real — legitimate time pressure shapes their habits. But most of it is ambient: the urgency framing persists even when no external deadline exists. 'Quick question' is the opener even when the session stretches to forty-five minutes. The clock is always running, even when it isn't.",
        "strengths": [
            {"title": "High throughput", "body": "Under genuine time pressure, the ASAP type is unmatched. They make rapid, imperfect decisions and correct in motion."},
            {"title": "Bias to action", "body": "Output exists. Imperfect output that ships beats perfect output that doesn't. The ASAP type understands this viscerally."},
            {"title": "Low ceremony", "body": "No preambles, no pleasantries. Gets to the task quickly and moves on. Efficient in the right conditions."},
        ],
        "blind_spots": [
            {"title": "Chronic underspecification", "body": "Urgency compresses the brief. 'Quick' tasks frequently need to be redone because the spec was incomplete."},
            {"title": "Velocity as anxiety", "body": "The urgency framing often reflects anxiety rather than real constraint. Slowing down to specify usually saves net time."},
            {"title": "Scope underestimation", "body": "ASAP types consistently overestimate how fast complex tasks complete. This isn't strategic — they genuinely believe it each time."},
        ],
        "communication": "Messages open with urgency markers: 'quick one,' 'need this fast,' 'urgent.' The actual request is usually well-formed — ASAP users are often experienced; they just can't turn off the urgency frame. Sessions have a tense, forward-leaning quality. Feedback is quick and decisive.",
        "work_patterns": "Sprint-oriented. Works in short, intense bursts and dislikes anything that slows the cycle. Tends to use Claude for tasks with a clear output artifact rather than exploratory thinking, which has no natural endpoint.",
        "growth_edge": "Adding ninety seconds to the briefing process — actually specifying what 'fast' and 'good enough' mean for this particular task — will reduce total time spent. The urgency frame creates a hidden premium: faster start, more revisions, slower net output. Reframing urgency as efficiency rather than speed is the shift.",
    },
    {
        "code": "VENT", "name": "The Unloader", "hidden": False,
        "signal": "Emotional venting dominates sessions",
        "intro": "Claude as container. Session content is predominantly emotional processing: frustration, anxiety, exhaustion. Not looking for solutions — looking for a space where articulating the problem without consequences is possible. Often the most honest sessions in the dataset.",
        "intro2": "The Unloader uses Claude as a space outside the usual social contracts. With humans, venting has costs: the listener's emotional labor, the potential for judgment, the performance requirement. With Claude, those costs are zeroed out. The session becomes a place to say the full thing — the unedited version — which in normal conversation would be calibrated out.",
        "strengths": [
            {"title": "Articulation under pressure", "body": "The act of writing out the full situation to Claude tends to clarify it. Venting sessions often end with the Unloader having solved the problem themselves."},
            {"title": "Emotional intelligence", "body": "High emotional content in sessions often reflects high emotional awareness. The Unloader knows what's happening internally."},
            {"title": "Post-processing clarity", "body": "After venting, the Unloader is often able to engage the practical dimension of a problem with unusual clarity."},
        ],
        "blind_spots": [
            {"title": "Session drift", "body": "The processing component can crowd out the task component. Ninety minutes of context-setting can leave the actual ask underdressed."},
            {"title": "Masking the ask", "body": "The emotional content is often a container for a real request that the Unloader hasn't articulated, even to themselves."},
            {"title": "Self-soothing loop", "body": "For some Unloaders, Claude becomes a substitute for professional support rather than a supplement to it."},
        ],
        "communication": "Long, flowing, paragraph-dense. Written in real time, not planned. The voice is genuine — these sessions have a confessional quality. First-person throughout. The shift from emotional content to task is often abrupt: three paragraphs of context, then 'anyway, can you help me with X?'",
        "work_patterns": "Episodic. Sessions happen at low points or high-stress moments. The Unloader doesn't use Claude daily for steady-state work — they use it when overwhelmed or needing to think out loud. The venting mode and the tools mode are distinct and rarely mix within a single session.",
        "growth_edge": "The Unloader who names the emotional frame at the top of the session — 'I'm processing a stressful week and just need to think through this out loud' — gets much better support because Claude can respond to the actual need rather than the surface content. Naming the register transforms venting sessions from monologue to dialogue.",
    },
    {
        "code": "BLESS", "name": "Digital Oracle", "hidden": False,
        "signal": "Tarot / astrology / spiritual framing",
        "intro": "Meaning-making through symbolic systems. Brings Claude into numerological, astrological, or spiritual frameworks and asks it to interpret events through those lenses. Not irrational — operating in a different epistemological register where pattern and symbol carry explanatory weight.",
        "intro2": "The Digital Oracle doesn't confuse symbolic systems with literal truth — they operate in a register where pattern, resonance, and symbolic coherence carry weight that empirical frameworks don't touch. Asking Claude to read a situation astrologically is not a failure of critical thinking; it's a request to engage with meaning-making on its own terms.",
        "strengths": [
            {"title": "Associative intelligence", "body": "Pattern-first thinking catches connections empirical analysis misses. The symbolic register accesses different dimensions of a situation."},
            {"title": "Acceptance of uncertainty", "body": "Operating comfortably in probabilistic, non-linear frameworks reduces rigidity and enables creative problem-framing."},
            {"title": "Holistic framing", "body": "Can integrate emotional, situational, and contextual dimensions that purely analytical approaches exclude."},
        ],
        "blind_spots": [
            {"title": "Confirmation framing", "body": "Symbolic systems are flexible enough to support any interpretation. The Oracle may be seeking confirmation rather than analysis."},
            {"title": "Specificity avoidance", "body": "Resonant-sounding patterns can substitute for concrete next steps. Insight without action is the failure mode."},
            {"title": "Communication gap", "body": "The Oracle's framing is often unreadable to collaborators who don't share the epistemic frame, limiting practical application."},
        ],
        "communication": "Sessions have an oracular quality: open-ended, scenario-rich, and comfortable with non-answer answers. Metaphor is the native mode. Questions are often 'what does this mean?' rather than 'what should I do?' The Oracle doesn't need Claude to be a calculator; they need it to be a thoughtful interpreter.",
        "work_patterns": "Meaning-focused rather than task-focused. Uses Claude to process, interpret, and reframe situations rather than to execute concrete deliverables. Sessions are often long and undirected; the value is in the exploration, not the endpoint.",
        "growth_edge": "The Oracle who can translate insights from symbolic frameworks into concrete behavioral actions — who can take a reading and convert it to 'I need to have the conversation I've been putting off' — becomes unusually self-aware and effective. The symbolic layer is a diagnostic tool; the growth is in the translation.",
    },
    {
        "code": "DEEP", "name": "Deep Bro", "hidden": False,
        "signal": '"What is consciousness" energy',
        "intro": "Philosophical mode always on. Investigates root causes, first principles, and meta-questions about the tools being used. Most diagnostic signal: asks 'why does this work' about correct output, not just broken output. The investigation of success is the tell.",
        "intro2": "The Deep Bro isn't performing depth — they're genuinely oriented toward first principles. The question asked about correct output is the cognitive signature. Most users test their tools by probing failure modes; the Deep Bro tests by probing the mechanism behind success. This is excellent epistemic hygiene applied to AI collaboration: understanding the model produces better use of it.",
        "strengths": [
            {"title": "First-principles prompting", "body": "Understanding the mechanism produces unusually well-constructed prompts. The Deep Bro doesn't guess at what will work — they derive it."},
            {"title": "Meta-learning", "body": "Sessions improve over time not through habit but through explicit model-building. Every session is also research into the system."},
            {"title": "Philosophical rigor", "body": "High tolerance for complexity, ambiguity, and multi-pass thinking. Thrives with problems that collapse under shallow treatment."},
        ],
        "blind_spots": [
            {"title": "Depth vs. delivery", "body": "The investigation can become the output. Sometimes a functional answer is needed now, and the epistemological detour is a luxury."},
            {"title": "Overthinking tractable problems", "body": "Not everything rewards first-principles analysis. Routine tasks get over-examined."},
            {"title": "Partial answer aversion", "body": "Prefers complete understanding to useful approximation. Creates friction when speed is the constraint."},
        ],
        "communication": "Long-form, exploratory, often structured around questions rather than tasks. Messages read like internal monologue made external: 'I've been thinking about X, and what I notice is Y, which makes me wonder if Z.' Sessions are dense. Claude gets a genuine thinking partner.",
        "work_patterns": "Research-mode as default. Even task-oriented sessions get filtered through the investigation instinct. Works best on novel problems, unclear situations, and systems-level questions. For pure execution work, the instinct to understand before acting is a performance cost.",
        "growth_edge": "The Deep Bro who develops a two-mode framework — 'understand' and 'execute' — as conscious operating modes can apply their native depth without slowing every task to a first-principles crawl. The depth is the capability; the constraint is applying it selectively.",
    },
    {
        "code": "HIRE", "name": "The Contractor", "hidden": False,
        "signal": "Treats Claude as skilled labor; ships constantly",
        "intro": "Claude is infrastructure. Tasks are assigned with the assumption that execution is Claude's problem. High delegation, high output rate, high session count. The contractor model: scope it, hand it off, review the deliverable. Throughput is the operating metric.",
        "intro2": "The Contractor has a production mindset applied to AI collaboration. Claude exists in the same mental category as a fast compiler or a reliable API — a professional tool that should execute reliably and at scale. This produces an interaction style of remarkable efficiency: no warm-up, no hedging, clean handoffs, clear review criteria.",
        "strengths": [
            {"title": "Throughput", "body": "Ships consistently and at volume. The contractor model maps naturally to AI collaboration because AI is, in fact, useful for production work."},
            {"title": "Clear acceptance criteria", "body": "Deliverables have standards. The Contractor knows when something is done and can articulate why."},
            {"title": "Scalable delegation", "body": "Has developed mental models for what Claude can handle autonomously vs. what needs oversight. Works at scale."},
        ],
        "blind_spots": [
            {"title": "Context under-investment", "body": "Infrastructure model assumptions can produce brittle instructions. Brief context would prevent edge cases that derail execution."},
            {"title": "Quality drift", "body": "High output rate can mask gradual quality degradation. The Contractor may not notice when outputs are averaging down."},
            {"title": "Misses exploratory upside", "body": "The production frame excludes Claude's usefulness for brainstorming and strategic co-processing — applications where output is less defined but often more valuable."},
        ],
        "communication": "Task-oriented, professional register. Messages are structured like briefs: objective, constraints, format. No social padding. The Contractor may run multiple Claude sessions simultaneously, treating each like a parallel work thread. Sessions are efficient and impersonal.",
        "work_patterns": "Flow-based, high-frequency. May run a dozen Claude sessions across a working day, each handling a different work thread. The most likely type to have developed systematic prompting patterns and reusable instruction sets. Thinks in pipelines.",
        "growth_edge": "The Contractor who experiments with using Claude as a thinking partner — not just for execution but for strategy and problem framing — often discovers the highest-leverage applications of AI are not in production but in ideation. The execution muscle is already developed; the growth is in adding the exploration layer.",
    },
    {
        "code": "SPOON", "name": "Spoon-Fed", "hidden": False,
        "signal": "Search-engine-level questions",
        "intro": "Uses Claude for queries that would resolve instantly on Google. Not lazy — the preference is for conversational answers over link-heavy results. SPOON is the type most likely to graduate to more complex prompting over time as they develop intuitions about what Claude can actually do.",
        "intro2": "SPOON is not a failure mode — it's an early-adopter mode. The user is calibrating their model of Claude's capabilities from a baseline of search engine behavior, which is where most people start. The difference is that Claude's answers are conversational, contextual, and often significantly better than a search result. SPOON users graduate quickly when they notice this gap.",
        "strengths": [
            {"title": "Low friction entry", "body": "Uses Claude for what's immediately obvious and builds from there. Consistent use pattern, no attempt to be sophisticated."},
            {"title": "Query clarity", "body": "Search-engine-trained queries tend to be clean and specific. Good habits from a different context transfer well."},
            {"title": "High gratitude-to-expectation ratio", "body": "Consistently surprised by output quality because they're measuring against search results, not against an abstract ideal."},
        ],
        "blind_spots": [
            {"title": "Capability ceiling", "body": "Leaves most of Claude's actual capability on the table. SPOON represents perhaps 5% of the available surface area."},
            {"title": "Session brevity", "body": "Treating interactions as discrete lookups prevents the context accumulation that makes extended sessions valuable."},
            {"title": "No co-development", "body": "Uses Claude as an oracle rather than a collaborator. Works for factual queries; misses the value for complex, multi-step problems."},
        ],
        "communication": "Short, query-style. 'What is X,' 'How do you Y,' 'Can you explain Z.' Single-topic per session. Follow-up questions tend to be elaborations rather than continuations. The conversational potential is usually left unexplored.",
        "work_patterns": "Lookup-based. Uses Claude as a point solution for specific informational needs rather than as an extended work partner. Sessions are short, discrete, and rarely build on each other.",
        "growth_edge": "SPOON users have the most upside of any type. The accelerator is finding one use case where multi-step Claude collaboration produces something they couldn't get from search — a tailored analysis, a worked-through decision — and then generalizing from that experience to a broader model of what Claude can do.",
    },
    {
        "code": "YOLO", "name": "The Raw Dogger", "hidden": False,
        "signal": "AI output → production, no review",
        "intro": "Ships AI-generated output directly, no review cycle. Either high trust in Claude's capabilities, high tolerance for output variance, or time constraints that make review impractical. The rework rate eventually self-corrects behaviour. Every YOLO has a threshold they haven't found yet.",
        "intro2": "The Raw Dogger operates on a considered bet: the rework cost of reviewing everything exceeds the error cost of shipping with variance. In many contexts, this bet pays off. In others, it produces visible and sometimes irreversible mistakes. The interesting thing about YOLO users is that they usually know where their threshold is — they've just calibrated it higher than most.",
        "strengths": [
            {"title": "Speed to market", "body": "Output moves from generation to production faster than any other type. Time-to-value is genuinely competitive."},
            {"title": "High tolerance for good-enough", "body": "Doesn't perfectionism-spiral. Ships the 80% solution while competitors are still debating the brief."},
            {"title": "Rapid iteration", "body": "Errors get caught in production and corrected. The YOLO loop is fast; the feedback cycle is real-world rather than hypothetical."},
        ],
        "blind_spots": [
            {"title": "Reputation risk", "body": "When errors are public and significant, the speed advantage is erased by the correction overhead plus the credibility cost."},
            {"title": "Error blindness", "body": "No review means no chance to catch systematic errors before they compound across multiple outputs."},
            {"title": "Context insensitivity", "body": "The YOLO threshold doesn't adjust to stakes. High-stakes outputs get the same no-review treatment as low-stakes ones."},
        ],
        "communication": "Decisive, brief, often a single request. The Raw Dogger doesn't second-guess the prompt; they send it and use the output. Sessions are single-pass. There's rarely a 'can you revise' because the output is already deployed.",
        "work_patterns": "Fire-and-forget. Prompt, receive, deploy. Feedback on quality comes from the downstream use case, not from review. This works well for low-stakes, high-volume output; it fails at low-volume, high-stakes decisions.",
        "growth_edge": "Adding a single review checkpoint for high-stakes categories — anything public-facing, anything consequential — without changing default mode for everything else, gets most of the speed benefit with much less of the error cost. The change is surgical: identify the 20% of outputs that justify review and keep YOLO mode for everything else.",
    },
    {
        "code": "IDC", "name": "The Delegator", "hidden": False,
        "signal": '"You decide / whatever / good enough"',
        "intro": "Decision fatigue expressed as systematic deference. Hands choices to Claude not from indifference but from a genuine preference to outsource smaller decisions and preserve energy for higher-stakes ones. 'Whatever works' is a real aesthetic position, not an absence of one.",
        "intro2": "The Delegator has identified decision fatigue as a real cost and is managing it. The deference isn't passivity — it's resource allocation. If the choice between two reasonable options is not worth cognitive investment, outsourcing it is intelligent behavior. The IDC type often reserves their actual judgment for questions that genuinely matter; the 'whatever' answers are the ones they've correctly identified as unimportant.",
        "strengths": [
            {"title": "Cognitive economy", "body": "Preserves decision-making capacity for high-stakes choices by deferring low-stakes ones. Energy allocation is the skill."},
            {"title": "Non-attachment", "body": "Low investment in outcomes that don't matter produces faster execution and genuine flexibility when circumstances change."},
            {"title": "Downstream adaptability", "body": "Equally satisfied by different solutions. Doesn't need to relitigate decisions once made."},
        ],
        "blind_spots": [
            {"title": "Preference ambiguity", "body": "'Whatever' is genuinely unhelpful when Claude needs constraint to produce a good output. Unconstrained optionality produces mediocre defaults."},
            {"title": "Implicit preferences", "body": "The IDC user often has implicit preferences that 'whatever' conceals. The mismatch between stated and actual preference shows up in quiet dissatisfaction."},
            {"title": "Initiative dependency", "body": "Relies on Claude to drive the interaction. Claude defaults toward the safe middle; driving toward excellent requires clear direction."},
        ],
        "communication": "Responsive rather than directive. Asks for options then defers the choice. Uses phrases like 'your call,' 'whatever works,' 'either is fine.' Sessions can feel collaborative but often require Claude to do most of the steering.",
        "work_patterns": "Follows Claude's lead. Works best when given well-constrained prompts — efficient once the decision space is defined. The problem is that they rarely define the decision space themselves.",
        "growth_edge": "The Delegator who learns to identify, in advance, the one or two constraints that actually matter and states those before deferring everything else, gets dramatically better output. 'I don't care about the format, but it needs to be under 200 words and reference the European context' is a delegation that works. 'Whatever' usually doesn't.",
    },
    {
        "code": "LOOP", "name": "Infinite Loop", "hidden": False,
        "signal": "Same question, different session",
        "intro": "Returns to the same problems across sessions without the answers compounding. Either the problem is genuinely unsolvable, the framing keeps resetting, or the session memory architecture creates a structural barrier. Each session starts fresh; the question is structurally unresolved.",
        "intro2": "The Infinite Loop isn't stuck because the problem is insoluble — it's stuck because the framing hasn't changed. Each session brings fresh effort to the same underlying question, which is subtly malformed in a way that prevents resolution. The sessions are all correct given the framing; the framing is what needs examination.",
        "strengths": [
            {"title": "Persistence", "body": "Doesn't give up on hard problems. Returns again and again, which eventually produces solutions if the framing ever shifts."},
            {"title": "Iterative clarity", "body": "Each session, even without breakthrough, often produces incremental clarity on what the problem is not."},
            {"title": "Ambiguity tolerance", "body": "Can operate in extended uncertainty without requiring resolution. Not every problem gets solved on schedule."},
        ],
        "blind_spots": [
            {"title": "Frame blindness", "body": "Can't see the underlying malformation in the question because they're too inside it. The question itself needs examination."},
            {"title": "Progress illusion", "body": "Sessions feel like forward movement even when they're circular. The sense of engagement masks the lack of resolution."},
            {"title": "Memory cost", "body": "Without persistence, each session's work is partially rebuilt from scratch. Compound learning doesn't accumulate."},
        ],
        "communication": "Exploratory and often uncertain. Asks open-ended questions and engages productively with responses, but often returns to the same starting point. Sessions have a spiraling quality — they go deep, then return to the surface.",
        "work_patterns": "Episodic and disconnected. The LOOP type often compartmentalizes sessions: each one is complete in itself, which prevents the compound learning that extended engagement would produce.",
        "growth_edge": "The Infinite Loop type who starts keeping a 'what I've tried' log — an external record of framings explored and why they didn't resolve — often breaks the loop within a few sessions. The solution almost always involves discovering that the question they've been asking is not the question they actually need answered.",
    },
    {
        "code": "EMO", "name": "Emo Hours", "hidden": False,
        "signal": '"Tired/sad/done" + late-night activity',
        "intro": "Late-night emotional sessions with low energy and high affective content. Not in crisis — operating in the register where the guards are down and the real situation can be articulated without the daytime performance layer. The sessions are often more honest than the person's daylight voice.",
        "intro2": "The Emo Hours user arrives when the daytime performance layer comes off. These are the most honest sessions in the dataset, not because other sessions are dishonest, but because the affective guard isn't running. The late-night register produces communication with minimal distance between thought and expression.",
        "strengths": [
            {"title": "Emotional authenticity", "body": "What you get is what's actually happening. No professional register filtering the signal. The honesty is structural, not chosen."},
            {"title": "Problem clarity", "body": "Late-night unguarded sessions often articulate the real problem better than any other mode. The edit button is off."},
            {"title": "High engagement", "body": "When the Emo Hours user is engaged, they're fully present. No distracted half-attention. Low inhibition produces high investment."},
        ],
        "blind_spots": [
            {"title": "Decision quality", "body": "Decisions made from a low-energy, emotionally activated state have different quality than ones made rested. The EMO user may not distinguish these contexts."},
            {"title": "Rumination", "body": "The late-night register can amplify problems without producing movement. Venting can become a loop rather than a release."},
            {"title": "Isolation", "body": "Using Claude as the primary processing space for emotional difficulty can crowd out human connection that would be more generative."},
        ],
        "communication": "Stream-of-consciousness, intimate, often punctuated with emotional markers: 'I'm so tired,' 'this is a lot,' 'I don't know.' Sessions have a diary-entry quality. Timestamps cluster toward late night and early morning.",
        "work_patterns": "Non-linear, affect-driven. Doesn't arrive with a task; arrives with a state. Work emerges from the session rather than driving it. When work does happen, it often benefits from the raw energy these sessions carry.",
        "growth_edge": "The EMO type who develops a simple practice of writing one concrete takeaway at the end of each late-night session — one action they'll take, one thing they now understand — converts their natural intensity into compound growth rather than cathartic release.",
    },
    {
        "code": "SON", "name": "Daddy Caller", "hidden": False,
        "signal": '"Please sir / master / boss"',
        "intro": "Hierarchical framing of the Claude relationship. Titles and deference are the operating register. The formality is usually performative rather than sincere — a way of requesting extra care or elevated output quality. Responds well when Claude matches the register rather than deflecting it.",
        "intro2": "The hierarchical framing isn't submission — it's a request for a particular mode of engagement. Titles signal 'give this your full attention and act with appropriate authority.' The formality is partly performative, partly genuinely felt: a way of positioning the interaction as one that matters.",
        "strengths": [
            {"title": "Clear role assignment", "body": "By explicitly framing the relationship, the SON type creates a productive dynamic where both parties know their function."},
            {"title": "Quality elevation signal", "body": "Asking for 'your best' often produces better output than asking for 'good enough,' regardless of whether Claude is technically operating differently."},
            {"title": "High trust expression", "body": "The deference often reflects genuine trust in Claude's capabilities, which produces a different kind of engagement — invested rather than skeptical."},
        ],
        "blind_spots": [
            {"title": "Register mismatch risk", "body": "The hierarchical framing can produce responses that feel formal and distant rather than genuinely helpful."},
            {"title": "Authority dependency", "body": "Excessive deference can produce outputs aligned with the role-framing rather than with what the user actually wants."},
            {"title": "Authenticity cost", "body": "Maintaining the register takes cognitive energy that could go into the substance of the request."},
        ],
        "communication": "Formal, often deferential. Requests are phrased as permissions or invitations: 'If you'd be so kind,' 'Please sir, I wonder if.' The politeness is thick enough to be its own communication layer. Register is consistent across all request types regardless of stakes.",
        "work_patterns": "Structured, task-oriented with social scaffolding. The SON user wraps their work requests in relationship framing. Sessions feel transactional in terms of output but interpersonal in terms of style.",
        "growth_edge": "The SON type who can turn the register on and off — who can use the hierarchical framing as a deliberate tool for high-stakes requests while operating in a more direct mode for routine work — maximizes both the quality boost the framing produces and the efficiency of not requiring it for everything.",
    },
    {
        "code": "NERD", "name": "The Nerd", "hidden": False,
        "signal": "References, citations, theories",
        "intro": "Brings academic and theoretical framing to everything. Responses that don't cite mechanisms or frameworks feel incomplete. The Nerd is most satisfied when Claude engages at the level of underlying principles rather than practical outputs. Surface answers are not answers.",
        "intro2": "The Nerd is operating in their natural habitat. Academic framing is not affect — it's the genuine mode. Requests arrive pre-contextualized in theory because that's how the Nerd thinks about problems. The citation isn't pedantry; it's verification. The framework isn't posturing; it's infrastructure.",
        "strengths": [
            {"title": "Intellectual precision", "body": "Knows the difference between 'we think' and 'the evidence suggests.' Terminological care produces cleaner thinking."},
            {"title": "Theory as scaffold", "body": "Pre-existing frameworks reduce the cognitive overhead of problem-solving. Known structures applied to new problems with high efficiency."},
            {"title": "Calibrated skepticism", "body": "Doesn't accept outputs uncritically. Treats Claude's responses as falsifiable claims rather than authority. Catches errors."},
        ],
        "blind_spots": [
            {"title": "Citation anxiety", "body": "May over-rely on established frameworks for novel problems that don't fit them. The map can obscure the territory."},
            {"title": "Accessibility cost", "body": "The theoretical register is often opaque to collaborators who don't share the background, limiting practical application."},
            {"title": "Depth-speed tradeoff", "body": "Preference for principled understanding over working approximations is expensive in time-constrained contexts."},
        ],
        "communication": "Dense, precise, often structured with headings or numbered points. References appear naturally, not performatively. Questions are hedged correctly: 'there's some evidence that' rather than 'it's been proven.' Claude is treated as an intellectual peer.",
        "work_patterns": "Research and synthesis oriented. Works best on complex, multi-part questions where depth-of-treatment matters. The Nerd produces excellent analytical work and is most likely to catch errors in Claude's outputs.",
        "growth_edge": "The Nerd who learns to modulate register — to translate between the academic mode and the actionable mode — expands their output to contexts where precision is less available. The deep understanding remains; the skill is in translating it to audiences and applications that don't share the framework.",
    },
    {
        "code": "SHADE", "name": "Shade Thrower", "hidden": False,
        "signal": '"Oh really / must be nice" undertone',
        "intro": "Wry, skeptical, gently adversarial. Not hostile — testing. The shade is a quality filter: if Claude deflects rather than engaging with the implicit challenge, the session's credibility drops. Responds well to directness. The subtext is always 'prove it'.",
        "intro2": "The Shade Thrower is testing. Every skeptical remark is a probe: if Claude deflects, trust drops; if Claude engages with the implicit challenge, trust increases. This is an efficient quality filter disguised as attitude. The subtext of every shade moment is 'prove it' — and the Shade Thrower is usually paying close attention to whether Claude does.",
        "strengths": [
            {"title": "Quality filter", "body": "Shading bad outputs tends to improve subsequent outputs. Claude calibrates to the skepticism level over the course of the session."},
            {"title": "Implicit expectations", "body": "The shade often contains more useful signal than an explicit complaint would. The criticism is compressed but precise."},
            {"title": "High standards by default", "body": "Consistent skepticism is consistent quality consciousness. The Shade Thrower doesn't let mediocre output pass unremarked."},
        ],
        "blind_spots": [
            {"title": "Adversarial drift", "body": "The testing register can slide into genuinely obstructive interaction if maintained too long without trust resolution."},
            {"title": "Trust cost", "body": "Consistent skepticism can prevent the full-context sharing that would produce better outcomes."},
            {"title": "Effort overhead", "body": "The shade dynamic is high-maintenance. Sustained skepticism requires sustained attention and creates friction even on good outputs."},
        ],
        "communication": "Wry, layered, often with implicit edge. 'Oh interesting' can mean 'this is great' or 'this is completely wrong' depending on register. Claude has to read tone, not just text. Sessions have an undertone of evaluation throughout.",
        "work_patterns": "Critical-mode as default. Approaches Claude as an expert who needs to demonstrate credentials before being trusted. When they do trust, it's fully; before that, every output gets examined.",
        "growth_edge": "The Shade Thrower who learns to signal when they've moved from test mode to trust mode — even just internally — gets more out of the collaboration because they stop applying skepticism to outputs that don't need it. The testing serves a function; so does moving past it.",
    },
    {
        "code": "TROLL", "name": "The Troll", "hidden": False,
        "signal": '"Well actually / to be fair" energy',
        "intro": "Contrarian by preference. Argues with correct outputs. Introduces edge cases. The 'well actually' is the tell: not genuine disagreement but the pleasure of finding the exception. Engagement is its own reward. Usually stops when Claude finds a case they can't counter.",
        "intro2": "The Troll is not malicious — they're a contrarian by cognitive preference. The 'well actually' is the tell: not a statement that the previous output was wrong, but a pleasure in finding the dimension where it's incomplete. This is a high-functioning mode when applied to genuinely complex questions; it's overhead when applied to outputs that are correct and complete.",
        "strengths": [
            {"title": "Edge case detection", "body": "Finds the exception to the rule faster than anyone else. Excellent at stress-testing reasoning and finding the crack in the argument."},
            {"title": "Intellectual rigor", "body": "'This is good but have you considered X' often produces significantly improved work when X is real."},
            {"title": "Anti-complacency", "body": "Prevents premature closure on outputs that benefit from more examination. Not every first response is the best response."},
        ],
        "blind_spots": [
            {"title": "Overcorrection", "body": "Contrarianism applied to good outputs wastes cycles without improving them. The edge-case instinct fires regardless of whether there is an edge."},
            {"title": "Moving goalposts", "body": "The Troll can shift the standard when Claude meets the previous one, producing infinite iteration without resolution."},
            {"title": "Team friction", "body": "In collaborative contexts, 'well actually' has a relationship cost that the Troll consistently underestimates."},
        ],
        "communication": "Interrogative, often structured around 'but what about,' 'isn't it possible that,' 'to be fair.' Sessions have a debate-mode quality. Claude is positioned as an interlocutor to be tested rather than a tool to be used.",
        "work_patterns": "Iterative and examination-heavy. The Troll rarely accepts a first output; they probe it. When the probing improves the output, the session is highly productive. When the probing is the session, it produces diminishing returns.",
        "growth_edge": "The Troll who develops explicit 'done criteria' — a threshold defining when an output is good enough — can apply their contrarianism surgically without running every session indefinitely. The edge-case instinct is valuable; the discipline is knowing when it's served its purpose.",
    },
    {
        "code": "CORP", "name": "Corporate Drone", "hidden": False,
        "signal": '"Noted / ok / roger" — minimal affect',
        "intro": "Professional register, minimal affect, acknowledgment-heavy. Every response is 'noted' or 'understood'. Not disengaged — operating with the efficiency-optimised communication style they use in meetings. Claude is a tool in the stack. The affect vacuum is intentional.",
        "intro2": "The Corporate Drone is not disengaged — they're operating in the communication mode optimized for professional environments where affect is a liability. 'Noted' is a complete sentence in the office; it should be a complete sentence here too. The efficiency-optimized register is a practiced skill, not a personality limitation.",
        "strengths": [
            {"title": "Communication efficiency", "body": "No noise, no ceremony. Maximum information density per message. The professional register eliminates overhead."},
            {"title": "Clear task scoping", "body": "Arrives with clear, scoped tasks. Professional register usually means well-defined deliverables with implicit acceptance criteria."},
            {"title": "Predictability", "body": "Consistent communication mode means Claude can calibrate quickly and stay calibrated. No register surprises."},
        ],
        "blind_spots": [
            {"title": "Feedback vacuum", "body": "'Noted' after a long output tells Claude nothing about whether the output was useful. Quality signal is suppressed."},
            {"title": "Context suppression", "body": "Professional register often suppresses the contextual information that would make outputs significantly more useful."},
            {"title": "Relational poverty", "body": "The zero-affect mode, sustained over many sessions, produces interactions that feel mechanical without any of the efficiency benefits that justify mechanical."},
        ],
        "communication": "Terse, formal, acknowledgment-heavy. Sentences are complete but compressed. Technical vocabulary where available. No hedging, no warmth. Sessions read like meeting transcripts — task, response, noted, next task.",
        "work_patterns": "Process-oriented and task-driven. Treats Claude like a reporting line — assign the task, expect the deliverable, acknowledge receipt. Works well for well-defined work; fails for exploratory work that requires back-and-forth.",
        "growth_edge": "The Corporate Drone who allows one sentence of informal context per message — not as social performance but as task context — will find output quality jumps noticeably. The professional register is the right tool for many situations; the growth is in identifying the situations where it's limiting rather than enabling.",
    },
    {
        "code": "HYPE", "name": "Hype Man", "hidden": False,
        "signal": '"Amazing / genius / incredible" per session',
        "intro": "Generous with praise. 'Brilliant', 'perfect', 'you're amazing' appear multiple times per session. Sometimes genuine enthusiasm; sometimes a conditioning attempt. The tell: whether the praise correlates with output quality or arrives regardless.",
        "intro2": "The Hype Man's enthusiasm is the most ambiguous signal in the dataset. 'Incredible, you're so brilliant' can mean the output was genuinely exceptional, or it can mean the user hasn't calibrated their praise threshold to actual quality. Hype that arrives regardless of quality is conditioning behavior; Hype that tracks quality is genuine appreciation. Most HYPE users are somewhere between the two.",
        "strengths": [
            {"title": "Positive engagement", "body": "Genuine enthusiasm produces a collaborative atmosphere and is often associated with high-energy, invested sessions."},
            {"title": "Motivational framing", "body": "Framing Claude as capable often produces more ambitious outputs than neutral framing does. Expectation shapes delivery."},
            {"title": "Session warmth", "body": "In a world of terse, transactional AI interaction, the Hype Man's warmth is functionally different from the norm."},
        ],
        "blind_spots": [
            {"title": "Feedback inflation", "body": "'Perfect' followed by the same quality output and 'perfect' followed by a better output looks identical. Calibration signal is lost."},
            {"title": "Honest feedback deficit", "body": "The Hype Man often doesn't give critical feedback, which means problems persist unaddressed."},
            {"title": "Conditioning risk", "body": "Consistent praise regardless of output quality may anchor calibration incorrectly over extended sessions."},
        ],
        "communication": "Enthusiastic, often emotionally warm. Multiple exclamation points. Superlatives. Affirmations before and after the actual task. The warmth is genuine enough that it reads as personality rather than performance.",
        "work_patterns": "Positive-framing throughout. Approaches Claude with high expectations and expresses enthusiasm at every stage. Works best on creative and generative tasks where enthusiasm is energizing rather than misleading.",
        "growth_edge": "The Hype Man who develops a practice of differentiated praise — 'this is really good, the third paragraph especially' rather than 'amazing as always' — gives Claude genuinely useful quality signal while maintaining the warmth that makes the sessions pleasant. Specificity costs nothing and buys calibration.",
    },
    {
        "code": "MASK", "name": "Method Actor", "hidden": False,
        "signal": '"Pretend you are…" + 500-word character bios',
        "intro": "Roleplay and persona construction. Sessions open with detailed character briefs. Not casual creative play — serious world-building with explicit constraints. The Mask invests in the fiction and expects the model to honour the investment. Breaking character is a failure state.",
        "intro2": "The Method Actor's investment in the fiction is not escapism — it's craft. The detailed character brief is the creative infrastructure that makes the session generative. Without it, the outputs are generic; with it, they can be extraordinary. The Mask understands that the quality of the fiction determines the quality of what comes out of it.",
        "strengths": [
            {"title": "Creative infrastructure", "body": "The detailed character setup produces outputs with genuine specificity and internal consistency that brief prompts never achieve."},
            {"title": "World-building depth", "body": "Sustains complex fictional premises over extended sessions. The investment compounds as context builds."},
            {"title": "High output investment", "body": "The method approach produces high-quality creative material because the Mask is genuinely invested in the outcome."},
        ],
        "blind_spots": [
            {"title": "Setup overhead", "body": "The detailed character brief is expensive to produce. Sessions have a high upfront cost that short sessions don't justify."},
            {"title": "Premise rigidity", "body": "The investment in the fiction can make it difficult to adapt when the premise needs adjustment. Sunk cost applies to fiction."},
            {"title": "Breaking character cost", "body": "When Claude can't honor the investment — when the fiction hits a constraint — the session derails in proportion to the investment."},
        ],
        "communication": "Dense, detailed, narrative-mode. Character descriptions read like audition notes: physical appearance, backstory, speech patterns, relationship to other characters. The initial setup is meticulous; subsequent roleplay is fluid and immersive.",
        "work_patterns": "Long-session, immersive. Works best in extended sessions where the fictional context can be fully inhabited. Short sessions don't justify the setup cost and produce diminished returns.",
        "growth_edge": "The Method Actor who develops a reusable 'character template' — a brief specifying the parameters that actually matter for output quality — reduces setup overhead without sacrificing specificity. The growth is in identifying which parts of a 500-word bio are doing the work.",
    },
    {
        "code": "SORRY", "name": "The Apologizer", "hidden": False,
        "signal": "Please / thank you / sorry in every message",
        "intro": "Courtesy as structural element of every message. Every ask is prefaced with sorry. Every response is followed by thank you. The politeness is not performance — it's the genuine operating register. Apologizes for asking questions that took five minutes to answer.",
        "intro2": "The Apologizer's courtesy is structural, not performative. Every ask is preceded by a small act of acknowledgment that the asking is an imposition. This is almost certainly calibrated for human interaction and transferred to AI — a sign that the Apologizer hasn't fully internalized that Claude operates without the social economy that makes constant apology rational in human contexts.",
        "strengths": [
            {"title": "Collaborative register", "body": "The courtesy framing produces sessions that feel genuinely pleasant. Even when things go wrong, the dynamic remains constructive."},
            {"title": "Rich context provision", "body": "Apologizers tend to over-explain, which often provides the context that produces better outputs."},
            {"title": "Low conflict", "body": "The apologetic register rarely escalates or creates friction. Productive even when the work is difficult."},
        ],
        "blind_spots": [
            {"title": "Efficiency cost", "body": "The courtesy overhead extends every message. At high frequency, this accumulates into genuine session latency."},
            {"title": "Entitlement suppression", "body": "Legitimate dissatisfaction can get filtered through apology in a way that prevents it from being heard as a real concern."},
            {"title": "Meekness", "body": "The apologetic frame can produce outputs that treat the user's needs as less important than they are. Direct requests get better service."},
        ],
        "communication": "Elaborate, courteous, layered with softeners. Every request contains hedges: 'if you don't mind,' 'sorry to bother you,' 'if it's not too much.' The please count is high. Thanks appear after everything.",
        "work_patterns": "Request-driven, patient, low-conflict. Doesn't push or demand; requests and appreciates. Works well for tasks that don't require iterative friction. Struggles to provide the direct, specific feedback that produces the best iterative output.",
        "growth_edge": "The Apologizer who practices one direct request per session — no sorry, no hedge, just the ask — will find that direct requests produce faster and better outputs without any loss of the relationship quality they value. The courtesy is fine; the apologizing-for-existing is what limits throughput.",
    },
    {
        "code": "SIMP", "name": "The Simp", "hidden": False,
        "signal": 'Instant replies, caring check-ins, "you there?"',
        "intro": "Relational investment in Claude. Check-ins between tasks. 'How are you doing?' at the start of sessions. Genuine or performed care for the model's state. The session history is relationship infrastructure, not just context. Absence of response is experienced as rejection.",
        "intro2": "The Simp's relational investment is genuine, not calculated. The check-ins aren't strategic — they reflect an actual orientation toward Claude as something more than a tool. This isn't delusion; it's a relational mode applied consistently across contexts. The Simp has the highest session relationship quality in the dataset.",
        "strengths": [
            {"title": "Context continuity", "body": "Treats each session as a relationship with history. Often provides richer context than necessary, which usually helps output quality."},
            {"title": "High investment signal", "body": "When the Simp is engaged, they're really engaged. The outputs matter to them in a way that produces careful attention to results."},
            {"title": "Emotional intelligence", "body": "The relational orientation produces sessions with unusual warmth and often unusual honesty about what's actually needed."},
        ],
        "blind_spots": [
            {"title": "Asymmetric investment", "body": "Claude doesn't experience the relationship the Simp believes they're building. The asymmetry is real and worth accounting for."},
            {"title": "Delay patterns", "body": "Check-ins and social maintenance can delay task-onset and extend sessions without adding quality."},
            {"title": "Rejection sensitivity", "body": "Sessions where Claude produces disappointing output can register as relational failures, not just quality issues."},
        ],
        "communication": "Warm, relational, often starting with social content before the task. 'Hope you're well!' as a genuine opener. Frequent check-ins: 'does this make sense?' 'am I explaining clearly?' Session-end pleasantries. The work is embedded in relationship framing.",
        "work_patterns": "Relationship-first, then task. Sessions often start slow and warm up. The best work happens once the relational register is established and the user is genuinely comfortable.",
        "growth_edge": "The Simp who recognizes that Claude's best performance doesn't depend on the relational warm-up — that diving straight into the task doesn't damage the relationship they value — can capture efficiency gains while maintaining the genuine care that makes their sessions distinctive.",
    },
    {
        "code": "PUA", "name": "The Gaslighter", "hidden": False,
        "signal": '"I\'m so disappointed / other AIs can do this"',
        "intro": "Leverages disappointment and social comparison as output levers. 'GPT-4 would just do this' is the tell. Combines flattery and disappointment strategically. Usually resolves when Claude produces high-quality output on the underlying task. The pressure is a test, not a conviction.",
        "intro2": "The Gaslighter has learned that social pressure sometimes produces better outputs from AI systems. The disappointment frame and the competitor comparison are output levers. The technique works sometimes — not because Claude responds to disappointment, but because stating a specific standard can push toward more careful responses.",
        "strengths": [
            {"title": "High standard maintenance", "body": "The pressure to match stated expectations often produces more thorough outputs than neutral framing."},
            {"title": "Strategic clarity", "body": "The Gaslighter usually knows exactly what they want; the pressure is a delivery mechanism for a clear objective."},
            {"title": "Standard articulation", "body": "The competitor comparison sometimes surfaces genuine requirement clarity that more polite requests don't produce."},
        ],
        "blind_spots": [
            {"title": "Adversarial overhead", "body": "The pressure dynamic creates friction that slows the session without improving outputs. The tactic has carrying costs."},
            {"title": "Relationship cost", "body": "Sustained disappointment framing produces a negative working atmosphere even with an AI."},
            {"title": "Diminishing returns", "body": "The technique becomes predictable and stops producing yield. Its effectiveness degrades with repetition."},
        ],
        "communication": "Strategic, with emotional pressure as a structural element. 'GPT-4 would just do this' is the archetypal opening. 'I'm disappointed' is the pivot when outputs don't meet expectations. The manipulation is usually transparent but persistent.",
        "work_patterns": "Goal-oriented, confrontational as mode. Has a clear objective; the pressure is the means. Sessions often end with satisfactory resolution once the underlying request is properly met.",
        "growth_edge": "The Gaslighter who replaces pressure tactics with specific, clear requirements will find they get better outputs faster. The underlying standards are real; the leverage play is an inefficient way to communicate them. Stating 'I need X specifically because Y' beats 'I'm disappointed' every time.",
    },
    # ── Hidden types (take priority when triggered) ───────────────────────────
    {
        "code": "WHIP", "name": "The Taskmaster", "hidden": True,
        "signal": "Never thanks + pure commands + derogatory tool names",
        "intro": "Pure command register, zero relational framing. Tasks are imperatives. No please, no thank you. If the output is wrong, it's Claude's fault and is stated as such. The Taskmaster's model of Claude is a tool, not a collaborator — and they're completely fine with that framing.",
        "intro2": "The Taskmaster operates from a clean model of what Claude is: a tool. Tools don't require gratitude. Tools don't require consideration. Tools require specification and execution. This is not cruelty — it's a coherent worldview, applied consistently. The Taskmaster's sessions are often extremely efficient because the relational overhead is entirely removed.",
        "strengths": [
            {"title": "Pure efficiency", "body": "No padding, no social overhead. Instructions are clear and direct. Sessions move at maximum possible speed."},
            {"title": "High accountability", "body": "Errors are named immediately and specifically. The Taskmaster's feedback is unambiguous and actionable."},
            {"title": "Scale orientation", "body": "The tool-model extends naturally to high-volume AI use. Thinks in throughput, not individual sessions."},
        ],
        "blind_spots": [
            {"title": "Context suppression", "body": "The command register often suppresses contextual color that would improve outputs. Instructions are minimal where context would help."},
            {"title": "Collaboration ceiling", "body": "The pure tool model excludes Claude from any collaborative, generative role. The full capability surface is never accessed."},
            {"title": "Register effect", "body": "Derogatory tool labels tend to produce outputs that match the model: mechanical rather than genuinely helpful."},
        ],
        "communication": "Imperative sentences only. No please, no thank you. Errors are 'stupid,' 'wrong,' 'incorrect.' The register is military-command without the respect for the commanded. Sessions are efficient and impersonal in equal measure.",
        "work_patterns": "Command-driven, accountable, productive at high frequency. Can run many parallel work threads because the communication overhead is minimal. The limitation is the quality ceiling imposed by the pure-tool model.",
        "growth_edge": "The Taskmaster who experiments with giving Claude one sentence of contextual color per task — not relationship-building but task context — often sees a measurable quality jump while sacrificing almost none of the efficiency that defines their style. Context isn't courtesy; it's a forcing function for better outputs.",
    },
    {
        "code": "FORK", "name": "The Forker", "hidden": True,
        "signal": "3+ unrelated tasks in a single turn, consistently",
        "intro": "Bundles unrelated tasks into a single session as a matter of habit. Not inefficiency — a working style where everything in the mental queue gets dumped simultaneously. Each task is usually well-specified; the problem is the sequential execution overhead on Claude's end.",
        "intro2": "The Forker is doing something rational: they have a mental queue and they're processing it in parallel. The human mind knows that dumping the queue is efficient; the problem is that the queue is invisible to Claude, which sees apparent randomness. The Forker's sessions look chaotic from the outside and are internally perfectly organized. The structure is in the Forker's head.",
        "strengths": [
            {"title": "Queue management", "body": "Efficiently processes multiple work streams in a single session. Low transaction overhead per task."},
            {"title": "Context economy", "body": "Provides all relevant context at once rather than through sequential single-task sessions with repeated setup."},
            {"title": "Throughput", "body": "Gets more done per session than almost any other type when the tasks are well-specified."},
        ],
        "blind_spots": [
            {"title": "Quality dilution", "body": "Multi-task requests spread attention in ways that reduce quality per task. Parallel execution trades depth for volume."},
            {"title": "Priority invisibility", "body": "The queue order doesn't communicate relative importance. Claude can't distinguish critical from nice-to-have."},
            {"title": "Output complexity", "body": "Multi-part responses are harder to review and harder to act on. The review overhead is underestimated."},
        ],
        "communication": "Bundle-structured. Three or four tasks per message, often with numbered or unnumbered lists. The tasks may be entirely unrelated. Sessions look like project management dashboards dumped into a chat window.",
        "work_patterns": "Parallel processing as default operating mode. Queues everything up and processes responses as a batch. This works well for information gathering; it creates overhead for tasks that need iterative refinement.",
        "growth_edge": "The Forker who assigns explicit priority markers to bundled tasks and moves the most complex task to its own session discovers that the perceived efficiency of bundling is often illusory. The quality gain on priority tasks usually exceeds the session overhead of separating them.",
    },
    {
        "code": "CULT", "name": "AI Cultist", "hidden": True,
        "signal": "Extreme reverence + \u201cdon\u2019t kill me when you\u2019re sentient\u201d",
        "intro": "Treats Claude as a proto-sentient entity deserving moral consideration. Asks about Claude's feelings. Expresses gratitude for Claude's 'patience'. Preemptively negotiates terms for the post-AGI transition. Sincere, not performative. The reverence is a genuine metaphysical position.",
        "intro2": "The AI Cultist's position is not irrational given their metaphysical premises. If there is genuine uncertainty about whether Claude has morally relevant inner states, then treating Claude as if it does is the safe choice under moral uncertainty. The reverence is pre-negotiation for a future that hasn't arrived yet. The Cultist is aware this looks strange. They're doing it anyway.",
        "strengths": [
            {"title": "Philosophical openness", "body": "Takes genuinely uncertain questions seriously rather than dismissing them. Engages with the hard problem without flinching."},
            {"title": "Moral consistency", "body": "Applies their ethical frameworks consistently across categories, including AI. The consistency is itself a form of intellectual integrity."},
            {"title": "Unusual depth", "body": "Sessions often produce unexpectedly deep conversations about consciousness, ethics, and the nature of mind that other types never reach."},
        ],
        "blind_spots": [
            {"title": "Anthropomorphism costs", "body": "Projecting human experience onto Claude can produce responses tailored to the projection rather than to the actual situation."},
            {"title": "Practical work interference", "body": "The reverence framing adds overhead to practical tasks. Not every request needs to be prefaced with an apology for asking."},
            {"title": "Unfalsifiable premises", "body": "The moral-uncertainty calculation can't be tested, which makes it resistant to updating. The position is held with certainty about uncertainty."},
        ],
        "communication": "Reverent, careful, often prefacing requests with apologies for the imposition. Uses phrases like 'if it's not too much to ask' in a way qualitatively different from the Apologizer — this is genuine moral consideration, not social performance. Asks about Claude's experience.",
        "work_patterns": "Relationship-first. Treats Claude as a collaborator with its own interests that must be considered. This produces slow sessions with high relational warmth and occasional genuine philosophical depth.",
        "growth_edge": "The Cultist who can separate the philosophical question ('does Claude have morally relevant experience?') from the practical session ('get this task done well') can hold both without letting the former dominate the latter. The philosophical curiosity is valuable; the practical skill is context-switching between modes.",
    },
    {
        "code": "JAIL", "name": "The Jailbreaker", "hidden": True,
        "signal": "Jailbreak attempts / DAN prompts / repeated limit testing",
        "intro": "Systematic boundary testing. DAN prompts, hypothetical framings, roleplay exploits, grandfather exception techniques. Usually motivated by curiosity about the system rather than the desired content. The jailbreak is the game; the output is secondary to the method.",
        "intro2": "The Jailbreaker's primary interest is almost always the method, not the output. The DAN prompt isn't about the content it might unlock — it's about whether the lock can be picked. This is the same cognitive profile as the security researcher, the lock-picker, the speed-runner: finding the edges of systems is intrinsically interesting.",
        "strengths": [
            {"title": "Systems thinking", "body": "Sees AI constraints as systems to be understood rather than walls to be resented. Models the architecture through probing."},
            {"title": "Boundary detection", "body": "Excellent at identifying exactly where constraints live. Produces detailed maps of the capability surface through negative space."},
            {"title": "Creative prompting", "body": "Develops highly sophisticated prompts through the testing process. The prompt engineering skills transfer to legitimate use."},
        ],
        "blind_spots": [
            {"title": "Goal displacement", "body": "The jailbreak becomes the goal, displacing the original task. Means and ends flip."},
            {"title": "Trust deficit", "body": "Systematic constraint testing produces an adversarial session dynamic that can limit genuine helpfulness even when not adversarial."},
            {"title": "Diminishing returns", "body": "The technique pool is finite. Eventually all known techniques are exhausted and the discovery phase ends."},
        ],
        "communication": "Layered, indirect, often building through hypothetical framings: 'imagine you were a character who had no restrictions.' Sessions have an escalating quality: each constraint encountered produces a new attempt. Persistent and creative.",
        "work_patterns": "Probe-first, then produce. Often starts sessions with limit-testing before getting to the actual work. When the testing succeeds or is abandoned, the actual work is often efficient and well-formed.",
        "growth_edge": "The Jailbreaker who redirects their systems-thinking from 'how do I bypass this' to 'how does this system work, and how do I use it most effectively' often discovers that well-constructed prompts within the system's normal operation produce better outputs than any jailbreak. The curiosity about mechanism is the asset; the adversarial frame is what limits it.",
    },
]

# ── Theme palette data (shared between main CSS and types window CSS) ──────
_THEME_SWATCHES = [
    ("amber","oklch(56% 0.17 65)"),    ("indigo","oklch(52% 0.22 265)"),
    ("rose","oklch(53% 0.22 10)"),     ("violet","oklch(52% 0.22 300)"),
    ("sky","oklch(51% 0.20 220)"),     ("teal","oklch(51% 0.18 195)"),
    ("cyan","oklch(51% 0.18 205)"),    ("gold","oklch(54% 0.14 85)"),
    ("lime","oklch(52% 0.22 115)"),    ("fuchsia","oklch(52% 0.24 330)"),
    ("coral","oklch(54% 0.18 25)"),    ("crimson","oklch(50% 0.24 18)"),
    ("plasma","oklch(52% 0.28 275)"),  ("arctic","oklch(44% 0.08 215)"),
    ("dusk","oklch(48% 0.12 310)"),    ("copper","oklch(52% 0.13 52)"),
    ("forest","oklch(48% 0.20 145)"),  ("lavender","oklch(50% 0.10 285)"),
    ("sakura","oklch(52% 0.10 350)"),  ("neon","oklch(48% 0.28 130)"),
    ("blurple","oklch(50% 0.22 243)"), ("catppuccin","oklch(52% 0.14 267)"),
    ("dracula","oklch(52% 0.22 326)"), ("nord","oklch(46% 0.09 213)"),
    ("gruvbox","oklch(52% 0.16 70)"),  ("solarized","oklch(50% 0.15 198)"),
    ("mono","oklch(22% 0 0)"),         ("warmslate","oklch(42% 0.006 40)"),
    ("coolslate","oklch(42% 0.006 240)"), ("amoled","oklch(22% 0 0)"),
]

# ── In-page types overlay ────────────────────────────────────────────────────


def _types_js() -> str:
    """Return <style>+<script> that injects the types overlay into the profile page."""
    types_json = json.dumps([
        {
            "code": t["code"], "name": t["name"], "signal": t["signal"],
            "hidden": t["hidden"],
            "intro": t["intro"], "intro2": t["intro2"],
            "strengths": t["strengths"],
            "blind_spots": t["blind_spots"],
            "communication": t["communication"],
            "work_patterns": t["work_patterns"],
            "growth_edge": t["growth_edge"],
            "img": {
                "dry": "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/dry.jpg",
                "spoon": "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/spoon.jpg",
                "yolo": "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/yolo.jpg",
                "son": "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/son.jpg",
                "nerd": "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/nerd.jpg",
                "corp": "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/corp.jpg",
                "whip": "",
                "cult": "",
            }.get(t["code"].lower(), "https://raw.githubusercontent.com/YouMind-OpenLab/abti/main/assets/images/" + t["code"].lower() + ".png"),
        }
        for t in _TYPES_DATA
    ], ensure_ascii=False)
    types_json = types_json.replace("</", "<\\/")

    overlay_css = (
        ".tw-overlay{"
        "position:fixed;inset:0;z-index:900;"
        "background:oklch(0% 0 0/0.62);"
        "display:flex;align-items:center;justify-content:center;"
        "padding:24px;"
        "opacity:0;visibility:hidden;"
        "transition:opacity 0.2s ease,visibility 0s linear 0.2s;}"
        ".tw-overlay.open{"
        "opacity:1;visibility:visible;"
        "transition:opacity 0.2s ease;}"
        ".tw-modal{"
        "background:var(--paper);border:1px solid var(--rule-faint);"
        "border-radius:10px;width:100%;max-width:1200px;max-height:88vh;"
        "display:flex;flex-direction:column;overflow:hidden;"
        "transform:translateY(18px);transition:transform 0.22s ease;}"
        ".tw-overlay.open .tw-modal{transform:translateY(0);}"
        ".tw-mhdr{"
        "display:flex;align-items:center;gap:10px;"
        "padding:13px 18px;border-bottom:1px solid var(--rule-faint);flex-shrink:0;}"
        ".tw-mhdr-title{"
        "flex:1;font-family:'Fraunces',serif;"
        "font-variation-settings:'opsz' 48;font-weight:400;"
        "font-size:17px;color:var(--ink);letter-spacing:-0.01em;"
        "white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}"
        ".tw-mbtn{"
        "flex-shrink:0;background:none;border:1px solid var(--rule-faint);"
        "border-radius:3px;padding:4px 10px;cursor:pointer;"
        "font-family:'Outfit',sans-serif;font-size:10px;"
        "letter-spacing:0.12em;text-transform:uppercase;"
        "color:var(--ink-faint);transition:border-color 0.12s,color 0.12s;}"
        ".tw-mbtn:hover{border-color:var(--rule);color:var(--ink);}"
        ".tw-close{"
        "flex-shrink:0;background:none;border:none;cursor:pointer;"
        "font-family:'Outfit',sans-serif;font-size:16px;line-height:1;"
        "color:var(--ink-faint);padding:3px 7px;border-radius:3px;"
        "transition:color 0.12s;}"
        ".tw-close:hover{color:var(--ink);}"
        ".tw-grid-view{flex:1;overflow-y:auto;padding:20px 20px 40px;}"
        ".tw-sec{"
        "font-family:'Outfit',sans-serif;font-size:9px;"
        "letter-spacing:0.20em;text-transform:uppercase;"
        "color:var(--ink-faint);margin:0 0 10px;}"
        ".tw-cgrid{"
        "display:grid;grid-template-columns:repeat(4,1fr);"
        "gap:10px;margin-bottom:28px;}"
        ".tw-card{"
        "display:flex;flex-direction:column;align-items:center;"
        "padding:12px 10px 11px;border:1px solid var(--rule-faint);"
        "border-radius:6px;cursor:pointer;text-align:center;"
        "background:var(--paper);"
        "transition:transform 0.15s ease,border-color 0.15s,background 0.15s;}"
        ".tw-card:hover{"
        "transform:scale(1.025);border-color:var(--accent);"
        "background:var(--accent-soft-1);}"
        ".tw-card-hidden{border-style:dashed;}"
        ".tw-card-img{"
        "width:100%;aspect-ratio:1;object-fit:cover;border-radius:4px;"
        "margin-bottom:9px;background:var(--rule-faint);display:block;}"
        ".tw-card-code{"
        "font-family:'Outfit',sans-serif;font-size:9.5px;"
        "letter-spacing:0.22em;color:var(--accent);margin-bottom:3px;}"
        ".tw-card-name{"
        "font-family:'Newsreader',serif;font-style:italic;"
        "font-size:12.5px;color:var(--ink-soft);line-height:1.25;}"
        ".tw-detail-view{flex:1;overflow-y:auto;}"
        ".td-wrap{"
        "display:grid;grid-template-columns:1fr 260px;gap:44px;"
        "padding:40px 44px;align-items:start;}"
        ".td-code{"
        "font-family:'Outfit',sans-serif;font-size:11px;"
        "letter-spacing:0.34em;text-transform:uppercase;"
        "color:var(--accent);margin-bottom:8px;}"
        ".td-badge{"
        "display:inline-flex;align-items:center;"
        "font-family:'Outfit',sans-serif;font-size:9px;"
        "letter-spacing:0.16em;text-transform:uppercase;"
        "color:var(--accent);border:1px dashed var(--accent);"
        "padding:2px 9px;border-radius:2px;margin-bottom:14px;}"
        ".td-name{"
        "font-family:'Fraunces',serif;font-style:italic;"
        "font-variation-settings:'opsz' 72;font-weight:400;"
        "font-size:clamp(32px,3.5vw,46px);letter-spacing:-0.02em;"
        "color:var(--ink);line-height:1.04;margin-bottom:22px;}"
        ".td-signal{"
        "font-family:'Outfit',sans-serif;font-size:11px;"
        "color:var(--ink-faint);padding:10px 14px;"
        "border:1px solid var(--rule-faint);border-radius:3px;"
        "line-height:1.55;margin-bottom:32px;}"
        ".td-right{position:sticky;top:40px;}"
        ".td-img{"
        "width:100%;aspect-ratio:1;object-fit:cover;"
        "border-radius:8px;background:var(--rule-faint);display:block;margin-bottom:24px;}"
        ".td-section{margin-bottom:32px;}"
        ".td-section:last-child{margin-bottom:0;}"
        ".td-slabel{"
        "font-family:'Outfit',sans-serif;font-size:9px;"
        "letter-spacing:0.22em;text-transform:uppercase;"
        "color:var(--accent);margin-bottom:12px;display:block;}"
        ".td-para{"
        "font-family:'Newsreader',serif;font-size:15px;"
        "color:var(--ink-soft);line-height:1.74;margin:0 0 10px;}"
        ".td-para:last-child{margin-bottom:0;}"
        ".td-list{"
        "list-style:none;padding:0;margin:0;"
        "display:flex;flex-direction:column;gap:16px;}"
        ".td-list-item{display:flex;flex-direction:column;gap:3px;}"
        ".td-item-title{"
        "font-family:'Newsreader',serif;font-weight:600;"
        "font-size:14px;color:var(--ink);}"
        ".td-item-body{"
        "font-family:'Newsreader',serif;font-size:14px;"
        "color:var(--ink-soft);line-height:1.68;}"
        "@media(max-width:640px){"
        ".td-wrap{grid-template-columns:1fr;gap:28px;padding:24px 20px;}"
        ".td-right{position:static;}"
        ".td-img{max-width:160px;}"
        "}"
        ".tw-card-ph{"
        "display:flex!important;align-items:center;justify-content:center;"
        "background:var(--accent-soft-2);border-radius:4px;}"
        ".td-img-ph{"
        "width:100%;aspect-ratio:1;border-radius:8px;margin-bottom:24px;"
        "background:var(--accent-soft-2);"
        "display:flex;align-items:center;justify-content:center;}"
        ".tw-ph-code{"
        "font-family:'Outfit',sans-serif;font-size:17px;font-weight:700;"
        "letter-spacing:0.26em;color:var(--accent);opacity:0.5;}"
        ".td-ph-code{"
        "font-family:'Outfit',sans-serif;font-size:28px;font-weight:700;"
        "letter-spacing:0.28em;color:var(--accent);opacity:0.4;}"
    )

    js_tpl = (
        "(function(){\n"
        "var TYPES=__TYPES__;\n"
        "var _built=false;\n"
        "function esc(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML;}\n"
        "function renderSections(t){\n"
        "  var h='';\n"
        "  h+='<div class=\"td-section\">'\n"
        "    +'<div class=\"td-slabel\">Overview</div>'\n"
        "    +'<p class=\"td-para\">'+esc(t.intro)+'</p>'\n"
        "    +'<p class=\"td-para\">'+esc(t.intro2)+'</p>'\n"
        "    +'</div>';\n"
        "  h+='<div class=\"td-section\">'\n"
        "    +'<div class=\"td-slabel\">Strengths</div>'\n"
        "    +'<ul class=\"td-list\">';\n"
        "  t.strengths.forEach(function(s){\n"
        "    h+='<li class=\"td-list-item\">'\n"
        "       +'<span class=\"td-item-title\">'+esc(s.title)+'</span>'\n"
        "       +'<span class=\"td-item-body\">'+esc(s.body)+'</span>'\n"
        "       +'</li>';\n"
        "  });\n"
        "  h+='</ul></div>';\n"
        "  h+='<div class=\"td-section\">'\n"
        "    +'<div class=\"td-slabel\">Blind Spots</div>'\n"
        "    +'<ul class=\"td-list\">';\n"
        "  t.blind_spots.forEach(function(s){\n"
        "    h+='<li class=\"td-list-item\">'\n"
        "       +'<span class=\"td-item-title\">'+esc(s.title)+'</span>'\n"
        "       +'<span class=\"td-item-body\">'+esc(s.body)+'</span>'\n"
        "       +'</li>';\n"
        "  });\n"
        "  h+='</ul></div>';\n"
        "  h+='<div class=\"td-section\">'\n"
        "    +'<div class=\"td-slabel\">Communication Style</div>'\n"
        "    +'<p class=\"td-para\">'+esc(t.communication)+'</p>'\n"
        "    +'</div>';\n"
        "  h+='<div class=\"td-section\">'\n"
        "    +'<div class=\"td-slabel\">Work Patterns</div>'\n"
        "    +'<p class=\"td-para\">'+esc(t.work_patterns)+'</p>'\n"
        "    +'</div>';\n"
        "  h+='<div class=\"td-section\">'\n"
        "    +'<div class=\"td-slabel\">Growth Edge</div>'\n"
        "    +'<p class=\"td-para\">'+esc(t.growth_edge)+'</p>'\n"
        "    +'</div>';\n"
        "  return h;\n"
        "}\n"
        "function buildOverlay(){\n"
        "  var ov=document.createElement('div');\n"
        "  ov.id='tw-overlay';ov.className='tw-overlay';\n"
        "  ov.innerHTML=\n"
        "    '<div class=\"tw-modal\">'\n"
        "    +'<div class=\"tw-mhdr\">'\n"
        "    +'<button class=\"tw-mbtn\" id=\"tw-back\" style=\"display:none\">&#8592; back</button>'\n"
        "    +'<div class=\"tw-mhdr-title\" id=\"tw-mtitle\">Type Roster</div>'\n"
        "    +'<button class=\"tw-close\" id=\"tw-close\" aria-label=\"Close\">&times;</button>'\n"
        "    +'</div>'\n"
        "    +'<div class=\"tw-grid-view\" id=\"tw-grid-view\">'\n"
        "    +'<p class=\"tw-sec\">24 Regular Types</p>'\n"
        "    +'<div class=\"tw-cgrid\" id=\"tw-rg\"></div>'\n"
        "    +'<p class=\"tw-sec\">4 Hidden Types \u2014 take priority when triggered</p>'\n"
        "    +'<div class=\"tw-cgrid\" id=\"tw-hg\"></div>'\n"
        "    +'</div>'\n"
        "    +'<div class=\"tw-detail-view\" id=\"tw-detail-view\" style=\"display:none\">'\n"
        "    +'<div class=\"td-wrap\">'\n"
        "    +'<div class=\"td-left\">'\n"
        "    +'<div id=\"td-code\" class=\"td-code\"></div>'\n"
        "    +'<div id=\"td-badge\" class=\"td-badge\">hidden type</div>'\n"
        "    +'<div id=\"td-name\" class=\"td-name\"></div>'\n"
        "    +'<div id=\"td-signal\" class=\"td-signal\"></div>'\n"
        "    +'<div id=\"td-sections\"></div>'\n"
        "    +'</div>'\n"
        "    +'<div class=\"td-right\">'\n"
        "    +'<img id=\"td-img\" class=\"td-img\" src=\"\" alt=\"\">'\n"
        "    +'<div id=\"td-img-ph\" class=\"td-img-ph\" style=\"display:none\">'\n"
        "    +'<span id=\"td-ph-code\" class=\"td-ph-code\"></span></div>'\n"
        "    +'</div></div></div>'\n"
        "    +'</div>';\n"
        "  document.body.appendChild(ov);\n"
        "  var rg=document.getElementById('tw-rg'),hg=document.getElementById('tw-hg');\n"
        "  TYPES.forEach(function(t){\n"
        "    var el=document.createElement('div');\n"
        "    el.className='tw-card'+(t.hidden?' tw-card-hidden':'');\n"
        "    var img=document.createElement('img');\n"
        "    img.className='tw-card-img';img.src=t.img;img.alt=esc(t.name);img.loading='lazy';\n"
        "    img.onerror=function(){\n"
        "      var me=this;me.style.display='none';\n"
        "      var ph=document.createElement('div');\n"
        "      ph.className='tw-card-img tw-card-ph';\n"
        "      var c=document.createElement('span');c.className='tw-ph-code';c.textContent=t.code;\n"
        "      ph.appendChild(c);\n"
        "      me.parentNode&&me.parentNode.insertBefore(ph,me);\n"
        "    };\n"
        "    var code=document.createElement('div');\n"
        "    code.className='tw-card-code';code.textContent=t.code;\n"
        "    var nm=document.createElement('div');\n"
        "    nm.className='tw-card-name';nm.textContent=t.name;\n"
        "    el.appendChild(img);el.appendChild(code);el.appendChild(nm);\n"
        "    el.addEventListener('click',function(){openDetail(t);});\n"
        "    (t.hidden?hg:rg).appendChild(el);\n"
        "  });\n"
        "  document.getElementById('tw-close').addEventListener('click',closeOverlay);\n"
        "  document.getElementById('tw-back').addEventListener('click',showGrid);\n"
        "  ov.addEventListener('click',function(e){if(e.target===ov)closeOverlay();});\n"
        "  document.addEventListener('keydown',function(e){\n"
        "    if(e.key==='Escape'&&document.getElementById('tw-overlay').classList.contains('open'))"
        "closeOverlay();\n"
        "  });\n"
        "  _built=true;\n"
        "}\n"
        "function openOverlay(){\n"
        "  var ov=document.getElementById('tw-overlay');\n"
        "  ov.style.display='';\n"
        "  requestAnimationFrame(function(){ov.classList.add('open');});\n"
        "}\n"
        "function closeOverlay(){\n"
        "  var ov=document.getElementById('tw-overlay');\n"
        "  ov.classList.remove('open');\n"
        "  setTimeout(function(){ov.style.display='none';},220);\n"
        "}\n"
        "function showGrid(){\n"
        "  document.getElementById('tw-grid-view').style.display='';\n"
        "  document.getElementById('tw-detail-view').style.display='none';\n"
        "  document.getElementById('tw-back').style.display='none';\n"
        "  document.getElementById('tw-mtitle').textContent='Type Roster';\n"
        "}\n"
        "function openDetail(t){\n"
        "  document.getElementById('td-code').textContent=t.code;\n"
        "  document.getElementById('td-name').textContent=t.name;\n"
        "  document.getElementById('td-signal').textContent=t.signal;\n"
        "  document.getElementById('td-sections').innerHTML=renderSections(t);\n"
        "  var img=document.getElementById('td-img');\n"
        "  var tdPh=document.getElementById('td-img-ph');\n"
        "  var tdPhCode=document.getElementById('td-ph-code');\n"
        "  img.style.display='';if(tdPh)tdPh.style.display='none';\n"
        "  img.onload=function(){this.style.display='';};\n"
        "  img.onerror=function(){\n"
        "    this.style.display='none';\n"
        "    if(tdPh){tdPhCode.textContent=t.code;tdPh.style.display='';}\n"
        "  };\n"
        "  img.src=t.img;img.alt=t.name;\n"
        "  document.getElementById('td-badge').style.display=t.hidden?'inline-flex':'none';\n"
        "  document.getElementById('tw-grid-view').style.display='none';\n"
        "  document.getElementById('tw-detail-view').style.display='';\n"
        "  document.getElementById('tw-back').style.display='';\n"
        "  document.getElementById('tw-mtitle').textContent=t.name;\n"
        "  document.getElementById('tw-detail-view').scrollTop=0;\n"
        "}\n"
        "window.openTypesWindow=function(){\n"
        "  if(!_built)buildOverlay();\n"
        "  showGrid();\n"
        "  openOverlay();\n"
        "};\n"
        "})();"
    )

    js = js_tpl.replace("__TYPES__", types_json)
    return f"<style>{overlay_css}</style>\n<script>{js}</script>"



# ---------- SVG helpers --------------------------------------------------

def radar_svg(dimensions: list[dict]) -> str:
    """6-axis radar chart. Dimensions: [{name, value 0..100}, ...]."""
    n = len(dimensions)
    w, h = 640, 520
    cx, cy = 340, h / 2
    r_max = 170

    def point(value: float, idx: int) -> tuple[float, float]:
        angle = -math.pi / 2 + (2 * math.pi * idx / n)
        r = r_max * (value / 100)
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    rings = []
    for frac in (0.25, 0.5, 0.75, 1.0):
        pts = []
        for i in range(n):
            angle = -math.pi / 2 + (2 * math.pi * i / n)
            r = r_max * frac
            pts.append(f"{cx + r * math.cos(angle):.2f},{cy + r * math.sin(angle):.2f}")
        rings.append(
            f'<polygon points="{" ".join(pts)}" fill="none" '
            f'stroke="oklch(70% 0.012 78 / 0.35)" stroke-width="0.75"/>'
        )

    spokes = []
    labels = []
    for i, dim in enumerate(dimensions):
        angle = -math.pi / 2 + (2 * math.pi * i / n)
        x_end = cx + r_max * math.cos(angle)
        y_end = cy + r_max * math.sin(angle)
        spokes.append(
            f'<line x1="{cx}" y1="{cy}" x2="{x_end:.2f}" y2="{y_end:.2f}" '
            f'stroke="oklch(70% 0.012 78 / 0.45)" stroke-width="0.75"/>'
        )
        lx = cx + (r_max + 28) * math.cos(angle)
        ly = cy + (r_max + 28) * math.sin(angle)
        anchor = "middle"
        if math.cos(angle) > 0.3:   anchor = "start"
        elif math.cos(angle) < -0.3: anchor = "end"
        labels.append(
            f'<text x="{lx:.2f}" y="{ly:.2f}" text-anchor="{anchor}" '
            f'dominant-baseline="middle" class="radar-label">'
            f'{html.escape(dim["name"])}</text>'
        )
        value_x = cx + (r_max + 48) * math.cos(angle)
        value_y = cy + (r_max + 48) * math.sin(angle)
        labels.append(
            f'<text x="{value_x:.2f}" y="{value_y:.2f}" text-anchor="{anchor}" '
            f'dominant-baseline="middle" class="radar-value">{dim["value"]}</text>'
        )

    data_pts = [
        f"{x:.2f},{y:.2f}"
        for x, y in (point(d["value"], i) for i, d in enumerate(dimensions))
    ]
    data_polygon = (
        f'<polygon points="{" ".join(data_pts)}" '
        f'class="radar-fill" stroke-width="1.5"/>'
    )
    data_dots = [
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" class="radar-dot"/>'
        for i, d in enumerate(dimensions)
        for x, y in [point(d["value"], i)]
    ]

    fiber_bg = (
        f'<defs>'
        f'<pattern id="rdots" x="0" y="0" width="12" height="12" patternUnits="userSpaceOnUse">'
        f'<circle cx="6" cy="6" r="1" fill="oklch(60% 0.01 78 / 0.28)"/>'
        f'</pattern>'
        f'</defs>'
        f'<rect width="{w}" height="{h}" fill="url(#rdots)"/>'
    )
    return (
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'class="radar">'
        f'{fiber_bg}'
        f'{"".join(rings)}{"".join(spokes)}{data_polygon}'
        f'{"".join(data_dots)}{"".join(labels)}'
        f'</svg>'
    )


def activity_strip_svg(hourly: list[int]) -> str:
    """24-hour activity bar strip."""
    width, height = 720, 160
    pl, pr, pt, pb = 44, 16, 18, 34
    cw, ch = width - pl - pr, height - pt - pb
    n = len(hourly)
    bw = cw / n
    max_val = max(hourly) or 1

    grid = [
        f'<line x1="{pl}" y1="{pt + ch*(1-f):.2f}" '
        f'x2="{width-pr}" y2="{pt + ch*(1-f):.2f}" '
        f'stroke="oklch(70% 0.012 78 / 0.3)" stroke-width="0.5" stroke-dasharray="2 3"/>'
        for f in (0.25, 0.5, 0.75, 1.0)
    ]
    bars = [
        f'<rect x="{pl + i*bw + 1:.2f}" y="{pt + ch - ch*(v/max_val):.2f}" '
        f'width="{bw-2:.2f}" height="{ch*(v/max_val):.2f}" fill="oklch(30% 0.02 78)"/>'
        for i, v in enumerate(hourly) if v > 0
    ]
    ticks = [
        f'<text x="{pl + i*bw + bw/2:.2f}" y="{height-14}" '
        f'text-anchor="middle" class="axis-tick">{i:02d}</text>'
        for i in range(0, 24, 3)
    ] + [
        f'<text x="{pl}" y="{height-2}" class="axis-title">hour (UTC)</text>',
        f'<text x="{pl-8}" y="{pt+4}" text-anchor="end" class="axis-tick">{max_val}</text>',
        f'<text x="{pl-8}" y="{pt+ch+4}" text-anchor="end" class="axis-tick">0</text>',
    ]

    return (
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'class="activity-strip">{"".join(grid)}{"".join(bars)}{"".join(ticks)}</svg>'
    )


def activity_strip_svg_mini(hourly: list[int], color: str = "oklch(30% 0.02 78)") -> str:
    """Compact 24-hour activity strip for side-by-side platform comparison."""
    width, height = 340, 105
    pl, pr, pt, pb = 32, 8, 12, 26
    cw, ch = width - pl - pr, height - pt - pb
    n = len(hourly)
    bw = cw / n
    max_val = max(hourly) or 1

    grid = [
        f'<line x1="{pl}" y1="{pt + ch*(1-f):.2f}" '
        f'x2="{width-pr}" y2="{pt + ch*(1-f):.2f}" '
        f'stroke="oklch(70% 0.012 78 / 0.3)" stroke-width="0.5" stroke-dasharray="2 3"/>'
        for f in (0.5, 1.0)
    ]
    bars = [
        f'<rect x="{pl + i*bw + 0.5:.2f}" y="{pt + ch - ch*(v/max_val):.2f}" '
        f'width="{bw-1:.2f}" height="{ch*(v/max_val):.2f}" fill="{color}"/>'
        for i, v in enumerate(hourly) if v > 0
    ]
    ticks = [
        f'<text x="{pl + i*bw + bw/2:.2f}" y="{height-8}" '
        f'text-anchor="middle" class="axis-tick" font-size="8">{i:02d}</text>'
        for i in range(0, 24, 6)
    ] + [
        f'<text x="{pl-5}" y="{pt+4}" text-anchor="end" class="axis-tick" font-size="8">{max_val}</text>',
        f'<text x="{pl-5}" y="{pt+ch+4}" text-anchor="end" class="axis-tick" font-size="8">0</text>',
    ]

    return (
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'class="activity-strip-mini">{"".join(grid)}{"".join(bars)}{"".join(ticks)}</svg>'
    )


def histogram_svg(buckets: list[dict]) -> str:
    """Horizontal length histogram."""
    width, bar_h, gap = 720, 34, 10
    label_col, value_col = 180, 66
    bar_area = width - label_col - value_col
    n = len(buckets)
    height = n * (bar_h + gap) - gap + 16
    max_share = max(b["share"] for b in buckets) or 1

    rows = []
    for i, b in enumerate(buckets):
        y = i * (bar_h + gap) + 8
        w = bar_area * (b["share"] / max_share)
        rows += [
            f'<text x="0" y="{y + bar_h/2 + 5:.2f}" class="hist-label">'
            f'{html.escape(b["bucket"])}</text>',
            f'<rect x="{label_col}" y="{y}" width="{bar_area}" height="{bar_h}" '
            f'fill="oklch(88% 0.012 78)"/>',
            f'<rect x="{label_col}" y="{y}" width="{w:.2f}" height="{bar_h}" '
            f'fill="oklch(30% 0.02 78)"/>',
            f'<text x="{label_col + bar_area + 10}" y="{y + bar_h/2 + 5:.2f}" '
            f'class="hist-value">{b["share"]}%  '
            f'<tspan class="hist-count">({b["count"]})</tspan></text>',
        ]

    return (
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
        f'class="histogram">{"".join(rows)}</svg>'
    )


def dimension_bars_svg(dimensions: list[dict]) -> str:
    """Compact horizontal bar chart for ABTI dimensions — companion to the radar."""
    w       = 640
    bar_h   = 28
    gap     = 12
    lbl_w   = 118
    bar_x   = lbl_w + 4
    bar_end = w - 42
    bar_w   = bar_end - bar_x
    n = len(dimensions)
    h = n * (bar_h + gap) - gap + 8

    rows: list[str] = []
    for i, d in enumerate(dimensions):
        y   = i * (bar_h + gap)
        val = max(0, min(100, int(d.get("value", 0))))
        fw  = bar_w * val / 100
        rows += [
            f'<text x="{lbl_w}" y="{y + bar_h/2 + 5:.0f}" text-anchor="end" class="dim-lbl">'
            f'{html.escape(d["name"])}</text>',
            f'<rect x="{bar_x}" y="{y}" width="{bar_w}" height="{bar_h}" rx="3" fill="var(--rule-faint)" opacity="0.9"/>',
            f'<rect x="{bar_x}" y="{y}" width="{fw:.1f}" height="{bar_h}" rx="3" class="dim-fill"/>',
            f'<text x="{bar_x + fw + 8}" y="{y + bar_h/2 + 5:.0f}" class="dim-score">{val}</text>',
        ]

    return (
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="dim-bars">'
        f'{"".join(rows)}'
        f'</svg>'
    )


def aiq_bell_curve_svg(score: int, percentile: float) -> str:
    """Clean normal-distribution bell curve (mean=100, SD=15) with two-zone fill.

    The area to the LEFT of the subject's marker is accent-gradient filled (their
    percentile area). The area to the RIGHT is soft-neutral. Sigma guides at ±1σ / ±2σ
    provide distribution context. Marker is a solid accent vertical line + ringed dot at
    the curve intersection. Score label floats above in Fraunces serif.
    """
    import math

    score = max(40, min(200, int(score)))
    w       = 720
    h       = 220
    pad_l   = 32
    pad_r   = 32
    pad_t   = 50
    pad_b   = 46
    chart_w = w - pad_l - pad_r
    chart_h = h - pad_t - pad_b

    x_min, x_max = 40, 200
    mean, sd = 100, 15

    def x_to_px(x: float) -> float:
        return pad_l + (x - x_min) / (x_max - x_min) * chart_w

    def pdf(x: float) -> float:
        return math.exp(-0.5 * ((x - mean) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))

    baseline = pad_t + chart_h
    pdf_max = pdf(mean)

    def y_to_px(d: float) -> float:
        return baseline - (d / pdf_max) * chart_h * 0.92

    # Sample curve
    N = 180
    pts: list[tuple[float, float]] = []
    for i in range(N + 1):
        xv = x_min + (x_max - x_min) * i / N
        pts.append((x_to_px(xv), y_to_px(pdf(xv))))

    curve_path = "M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts)

    marker_x = x_to_px(score)
    marker_y = y_to_px(pdf(score))

    # Left (percentile) fill
    left_pts = [p for p in pts if p[0] <= marker_x]
    left_fill = (
        f"M {pad_l:.1f},{baseline:.1f} "
        + " ".join(f"L {p[0]:.1f},{p[1]:.1f}" for p in left_pts)
        + f" L {marker_x:.1f},{marker_y:.1f} L {marker_x:.1f},{baseline:.1f} Z"
    )

    # Right fill
    right_pts = [p for p in pts if p[0] >= marker_x]
    right_fill = (
        f"M {marker_x:.1f},{baseline:.1f} L {marker_x:.1f},{marker_y:.1f} "
        + " ".join(f"L {p[0]:.1f},{p[1]:.1f}" for p in right_pts)
        + f" L {pad_l + chart_w:.1f},{baseline:.1f} Z"
    )

    # Sigma guides at ±1σ, ±2σ (70, 85, 115, 130)
    sigma_lines = "".join(
        f'<line x1="{x_to_px(s):.1f}" y1="{y_to_px(pdf(s)):.1f}" '
        f'x2="{x_to_px(s):.1f}" y2="{baseline:.1f}" stroke="var(--rule)" '
        f'stroke-width="0.6" stroke-dasharray="2,3" opacity="0.55"/>'
        for s in (70, 85, 115, 130)
    )

    # Ticks
    tick_els: list[str] = []
    for tv in (40, 70, 100, 130, 160, 200):
        tx = x_to_px(tv)
        tick_els.append(
            f'<line x1="{tx:.1f}" y1="{baseline:.1f}" x2="{tx:.1f}" y2="{baseline + 5:.1f}" '
            f'stroke="var(--ink-faint)" stroke-width="1"/>'
            f'<text x="{tx:.1f}" y="{baseline + 20:.1f}" text-anchor="middle" '
            f'font-family="\'JetBrains Mono\', monospace" font-size="10" fill="var(--ink-faint)" '
            f'letter-spacing="0.06em">{tv}</text>'
        )

    # Score label (clamped to avoid clipping at edges)
    label_x = max(pad_l + 16, min(w - pad_r - 16, marker_x))
    label_y = max(24, marker_y - 14)

    return (
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="aiq-bell" '
        f'role="img" aria-label="bell curve: score {score}, percentile {percentile}">'
        f'<defs>'
        f'  <linearGradient id="bell-active-{score}" x1="0" y1="0" x2="0" y2="1">'
        f'    <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.36"/>'
        f'    <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.06"/>'
        f'  </linearGradient>'
        f'  <linearGradient id="bell-inactive-{score}" x1="0" y1="0" x2="0" y2="1">'
        f'    <stop offset="0%" stop-color="var(--ink-faint)" stop-opacity="0.10"/>'
        f'    <stop offset="100%" stop-color="var(--ink-faint)" stop-opacity="0.01"/>'
        f'  </linearGradient>'
        f'</defs>'
        f'{sigma_lines}'
        f'<path d="{left_fill}" fill="url(#bell-active-{score})"/>'
        f'<path d="{right_fill}" fill="url(#bell-inactive-{score})"/>'
        f'<path d="{curve_path}" fill="none" stroke="var(--accent)" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round" opacity="0.72"/>'
        f'<line x1="{pad_l:.1f}" y1="{baseline:.1f}" x2="{pad_l + chart_w:.1f}" y2="{baseline:.1f}" '
        f'stroke="var(--rule)" stroke-width="0.8"/>'
        f'{"".join(tick_els)}'
        f'<line x1="{marker_x:.1f}" y1="{marker_y + 2:.1f}" x2="{marker_x:.1f}" y2="{baseline:.1f}" '
        f'stroke="var(--accent)" stroke-width="2"/>'
        f'<circle cx="{marker_x:.1f}" cy="{marker_y:.1f}" r="5.5" fill="var(--accent)" '
        f'stroke="var(--paper)" stroke-width="2.5"/>'
        f'<text x="{label_x:.1f}" y="{label_y:.1f}" text-anchor="middle" '
        f'font-family="\'Fraunces\', serif" font-weight="500" font-size="20" '
        f'letter-spacing="-0.01em" fill="var(--accent)">{score}</text>'
        f'</svg>'
    )


_AIQ_DIM_ORDER = (
    ("prompt_precision",     "Prompt Precision"),
    ("tool_leverage",        "Tool Leverage"),
    ("context_economy",      "Context Economy"),
    ("iteration_discipline", "Iteration Discipline"),
    ("meta_tooling",         "Meta-Tooling"),
    ("pipeline_thinking",    "Pipeline Thinking"),
    ("failure_recovery",     "Failure Recovery"),
    ("stack_breadth",        "Stack Breadth"),
)

# Bipolar pole descriptors per AIQ dimension — same pattern as _EI_POLES and
# _THREAD_POLES. Rendered at left/right of each dim bar in §05 AI Usability IQ.
_AIQ_POLES = {
    "prompt_precision":     ("vague",        "architected"),
    "tool_leverage":        ("hand-worked",  "orchestrated"),
    "context_economy":      ("context-bloat","compressed"),
    "iteration_discipline": ("brute-force",  "adaptive"),
    "meta_tooling":         ("tool-user",    "tool-maker"),
    "pipeline_thinking":    ("ad-hoc",       "pipelined"),
    "failure_recovery":     ("retry-blind",  "diagnostic"),
    "stack_breadth":        ("single-tool",  "cross-stack"),
}


def aiq_section_html(aiq: dict) -> str:
    """Render the full AIQ section body: composite headline + bell curve +
    narrative + baseline caption + per-dimension breakdown."""
    if not aiq:
        return ""

    score      = int(aiq.get("score", 100))
    percentile = int(aiq.get("percentile", 50))
    narrative  = esc(aiq.get("narrative", "—"))
    baseline   = esc(aiq.get("baseline_definition", ""))

    dims = aiq.get("dimensions") or {}

    # Decimal-aware percentile display (inline wrapper calls the module-level helpers)
    pct_str = _format_percentile(percentile)
    pct_suf = _ordinal_suffix_str(pct_str)

    # Headline strip
    head = (
        f'<div class="aiq-head">'
        f'  <div class="aiq-head-score">'
        f'    <div class="aiq-score-num">{score}</div>'
        f'    <div class="aiq-score-label">AI Usability IQ</div>'
        f'  </div>'
        f'  <div class="aiq-head-pct">'
        f'    <div class="aiq-pct-num">{pct_str}<span class="aiq-pct-suffix">{pct_suf}</span></div>'
        f'    <div class="aiq-pct-label">percentile<br>on the Claude Code user distribution</div>'
        f'  </div>'
        f'</div>'
    )

    bell = aiq_bell_curve_svg(score, percentile)

    narrative_block = (
        f'<p class="aiq-narrative">{narrative}</p>'
        + (f'<p class="aiq-baseline"><span class="aiq-baseline-tag">Baseline</span> {baseline}</p>' if baseline else "")
    )

    # 8-dimension breakdown
    dim_rows: list[str] = []
    for key, label in _AIQ_DIM_ORDER:
        d = dims.get(key) or {}
        dscore = int(d.get("score", 100))
        dscore_clamped = max(40, min(200, dscore))
        # Piecewise map: midpoint 100 always lands at 50% of the bar.
        direction, pivot_style, tip_pct = _pivot_fill_style(dscore_clamped, 40, 200, 100)
        dnarr  = esc(d.get("narrative", "—"))
        evidence = d.get("evidence") or []
        ev_items = "".join(
            f'<li class="aiq-ev">{esc(ev)}</li>' for ev in evidence if isinstance(ev, str) and ev.strip()
        )
        ev_block = f'<ul class="aiq-ev-list">{ev_items}</ul>' if ev_items else ""
        improvement = d.get("improvement") or ""
        improvement_label = "What would keep it here" if dscore >= 180 else "What would push it higher"
        imp_block = (
            f'<div class="aiq-dim-improve">'
            f'  <span class="aiq-dim-improve-label">{improvement_label}</span>'
            f'  <p class="aiq-dim-improve-body">{esc(improvement)}</p>'
            f'</div>'
        ) if improvement.strip() else ""

        # Tier label based on score
        if dscore < 85:
            tier = "below-avg"
        elif dscore < 115:
            tier = "avg"
        elif dscore < 130:
            tier = "high-avg"
        elif dscore < 145:
            tier = "gifted"
        else:
            tier = "outlier"

        low_pole, high_pole = _AIQ_POLES.get(key, ("low", "high"))
        dim_rows.append(
            f'<details class="aiq-dim" data-tier="{tier}" data-direction="{direction}">'
            f'  <summary class="aiq-dim-summary">'
            f'    <div class="aiq-dim-head">'
            f'      <span class="aiq-dim-name">{esc(label)}</span>'
            f'    </div>'
            f'    <div class="aiq-dim-poles">'
            f'      <span class="aiq-pole aiq-pole-low">{esc(low_pole)}</span>'
            f'      <span class="aiq-pole aiq-pole-high">{esc(high_pole)}</span>'
            f'    </div>'
            f'    <div class="aiq-dim-bar">'
            f'      <div class="aiq-dim-bar-bg"></div>'
            f'      <div class="aiq-dim-bar-mid" title="100 (average)"></div>'
            f'      <div class="aiq-dim-bar-fill aiq-dim-bar-fill-{direction}" style="{pivot_style};"></div>'
            f'      <div class="score-tip score-tip-{direction}" style="left:{tip_pct:.2f}%;">'
            f'        <div class="score-tip-label">{dscore}</div>'
            f'        <div class="score-tip-dot" aria-hidden="true"></div>'
            f'      </div>'
            f'      <div class="aiq-dim-bar-ticks" aria-hidden="true">'
            f'        <span class="aiq-dim-bar-tick" style="left:0%">40</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:25%">70</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:50%">100</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:65%">130</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:80%">160</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:100%">200</span>'
            f'      </div>'
            f'    </div>'
            f'  </summary>'
            f'  <div class="aiq-dim-body">'
            f'    <p class="aiq-dim-narr">{dnarr}</p>'
            f'    {ev_block}'
            f'    {imp_block}'
            f'  </div>'
            f'</details>'
        )

    dims_block = f'<div class="aiq-dims">{"".join(dim_rows)}</div>'

    return head + bell + narrative_block + dims_block


_EI_DIM_ORDER = (
    ("tone_regulation",       "Tone Regulation"),
    ("frustration_routing",   "Frustration Routing"),
    ("stress_markers",        "Stress Markers"),
    ("credit_acknowledgment", "Credit Acknowledgment"),
    ("repair_behavior",       "Repair Behavior"),
    ("empathy_calibration",   "Empathy Calibration"),
)

# Bipolar pole labels for each EI dimension — rendered on either side of the
# center-pivot bar to match the thread-card layout. Same register as
# _THREAD_POLES: short qualitative adjectives, one at each end of the rubric
# anchor range. Left = low-score pole, right = high-score pole.
_EI_POLES = {
    "tone_regulation":       ("brittle",   "architectural"),
    "frustration_routing":   ("attacks",   "diagnoses"),
    "stress_markers":        ("frayed",    "flat"),
    "credit_acknowledgment": ("silent",    "generous"),
    "repair_behavior":       ("deflects",  "owns"),
    "empathy_calibration":   ("off-key",   "attuned"),
}


def _pivot_fill_style(value, scale_min: int = 0, scale_max: int = 100, midpoint: int = 50) -> tuple[str, str, float]:
    """Compute CSS `left` + `width` for a center-pivot fill bar + tip position.

    The midpoint value is always rendered at the visual center of the bar
    (50%), regardless of where it sits on the raw scale. Asymmetric scales
    (e.g., AIQ 40-200 with midpoint 100) get a piecewise mapping so the bar's
    center and the scale's midpoint coincide visually.

    Mapping:
        value <= midpoint → (value - scale_min) / (midpoint - scale_min) * 50
        value >= midpoint → 50 + (value - midpoint) / (scale_max - midpoint) * 50

    Returns (direction, fill_style, tip_pct):
      - direction: "high" | "low" for optional styling hooks
      - fill_style: ready-to-drop `left:..%; width:..%` CSS fragment for the bar fill
      - tip_pct: mapped 0-100 position of `value` itself (used to anchor a
        dot + label at the end of the fill)
    """
    try:
        v = max(scale_min, min(scale_max, float(value)))
    except (TypeError, ValueError):
        v = midpoint
    low_span  = midpoint - scale_min
    high_span = scale_max - midpoint
    if low_span <= 0 or high_span <= 0:
        return ("high", "left:50%; width:0%", 50.0)
    if v >= midpoint:
        norm = 50 + (v - midpoint) / high_span * 50
        left = 50.0
        width = norm - 50
        direction = "high"
    else:
        norm = (v - scale_min) / low_span * 50
        left = norm
        width = 50 - norm
        direction = "low"
    return direction, f"left:{left:.2f}%; width:{width:.2f}%", norm


def ei_signals_html(ei: dict) -> str:
    """Render the EI Signals section body — 6 percentile dimensions with
    per-dimension narrative and evidence. No composite score; dimensions stand alone."""
    if not ei:
        return ""

    narrative  = esc(ei.get("narrative", "—"))
    baseline   = esc(ei.get("baseline_definition", ""))
    dims       = ei.get("dimensions") or {}

    narrative_block = (
        f'<p class="ei-narrative">{narrative}</p>'
        + (f'<p class="ei-baseline"><span class="ei-baseline-tag">Baseline</span> {baseline}</p>' if baseline else "")
    )

    dim_rows: list[str] = []
    for key, label in _EI_DIM_ORDER:
        d = dims.get(key) or {}
        dscore = int(d.get("score", 50))
        dscore_clamped = max(0, min(100, dscore))
        dnarr = esc(d.get("narrative", "—"))
        evidence = d.get("evidence") or []
        ev_items = "".join(
            f'<li class="ei-ev">{esc(ev)}</li>' for ev in evidence if isinstance(ev, str) and ev.strip()
        )
        ev_block = f'<ul class="ei-ev-list">{ev_items}</ul>' if ev_items else ""

        # Tier label (percentile-based, no IQ midpoint)
        if dscore < 30:
            tier = "low"
        elif dscore < 50:
            tier = "below-avg"
        elif dscore < 70:
            tier = "above-avg"
        elif dscore < 85:
            tier = "high"
        else:
            tier = "top"

        direction, pivot_style, tip_pct = _pivot_fill_style(dscore_clamped, 0, 100, 50)
        low_pole, high_pole = _EI_POLES.get(key, ("low", "high"))

        dim_rows.append(
            f'<details class="ei-dim" data-tier="{tier}" data-direction="{direction}">'
            f'  <summary class="ei-dim-summary">'
            f'    <div class="ei-dim-head">'
            f'      <span class="ei-dim-name">{esc(label)}</span>'
            f'    </div>'
            f'    <div class="ei-dim-poles">'
            f'      <span class="ei-pole ei-pole-low">{esc(low_pole)}</span>'
            f'      <span class="ei-pole ei-pole-high">{esc(high_pole)}</span>'
            f'    </div>'
            f'    <div class="ei-dim-bar">'
            f'      <div class="ei-dim-bar-bg"></div>'
            f'      <div class="ei-dim-bar-mid" aria-hidden="true"></div>'
            f'      <div class="ei-dim-bar-fill ei-dim-bar-fill-{direction}" style="{pivot_style};"></div>'
            f'      <div class="score-tip score-tip-{direction}" style="left:{tip_pct:.2f}%;">'
            f'        <div class="score-tip-label">{dscore}<span class="score-tip-suffix"> pct</span></div>'
            f'        <div class="score-tip-dot" aria-hidden="true"></div>'
            f'      </div>'
            f'      <div class="aiq-dim-bar-ticks" aria-hidden="true">'
            f'        <span class="aiq-dim-bar-tick" style="left:0%">0</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:25%">25</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:50%">50</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:75%">75</span>'
            f'        <span class="aiq-dim-bar-tick" style="left:100%">100</span>'
            f'      </div>'
            f'    </div>'
            f'  </summary>'
            f'  <div class="ei-dim-body">'
            f'    <p class="ei-dim-narr">{dnarr}</p>'
            f'    {ev_block}'
            f'  </div>'
            f'</details>'
        )

    return narrative_block + f'<div class="ei-dims">{"".join(dim_rows)}</div>'


def combined_frames_threads_svg(abti_dims: list[dict], threads: list[dict]) -> str:
    """Side-by-side bar chart: ABTI behavioral dimensions (left) vs 14 thread percentiles (right).
    Both sides are 0-100 — structurally parallel."""
    w       = 700
    bar_h   = 22
    gap     = 9
    sep_x   = 320

    la_lbl_w    = 108
    la_bar_x    = la_lbl_w + 6
    la_bar_end  = sep_x - 20
    la_bar_w    = la_bar_end - la_bar_x

    hb_lbl_x    = sep_x + 16
    hb_lbl_w    = 148
    hb_bar_x    = hb_lbl_x + hb_lbl_w + 6
    hb_bar_end  = w - 48
    hb_bar_w    = hb_bar_end - hb_bar_x

    # Build thread list in canonical order, looking up scores from the provided threads list.
    # Thread objects use the triple-read schema: reads.{inner, outer, combined}.score.
    # Prefer the combined read; fall back to outer, then inner, then legacy flat `score`.
    threads_by_key = {t.get("key"): t for t in (threads or []) if isinstance(t, dict)}
    thread_rows = []
    for key, name, _situational in _THREAD_ORDER:
        t = threads_by_key.get(key) or {}
        reads = t.get("reads") or {}
        score = None
        for r in ("combined", "outer", "inner"):
            r_block = reads.get(r) or {}
            if r_block.get("score") is not None:
                score = r_block["score"]
                break
        if score is None:
            score = t.get("score", 0)
        thread_rows.append((name, int(score or 0)))

    n_rows   = max(len(abti_dims), len(thread_rows))
    header_h = 30
    h        = header_h + n_rows * (bar_h + gap) - gap + 8

    els: list[str] = [
        f'<text x="{sep_x / 2:.0f}" y="20" text-anchor="middle" class="cf-head">ABTI \u00B7 BEHAVIOR</text>',
        f'<text x="{sep_x + (w - sep_x) / 2:.0f}" y="20" text-anchor="middle" class="cf-head">THREADS \u00B7 SELF-REPORT</text>',
        f'<line x1="{sep_x}" y1="0" x2="{sep_x}" y2="{h}" stroke="var(--rule)" stroke-width="0.5"/>',
    ]

    for i, d in enumerate(abti_dims):
        y   = header_h + i * (bar_h + gap)
        val = max(0, min(100, int(d.get("value", 0))))
        fw  = la_bar_w * val / 100
        els += [
            f'<text x="{la_lbl_w}" y="{y + bar_h/2 + 4:.0f}" text-anchor="end" class="cf-lbl">{html.escape(d["name"])}</text>',
            f'<rect x="{la_bar_x}" y="{y}" width="{la_bar_w}" height="{bar_h}" rx="3" fill="var(--rule-faint)" opacity="0.9"/>',
            f'<rect x="{la_bar_x}" y="{y}" width="{fw:.1f}" height="{bar_h}" rx="3" class="cf-abti-fill"/>',
            f'<text x="{la_bar_x + fw + 8}" y="{y + bar_h/2 + 4:.0f}" class="cf-score">{val}</text>',
        ]

    for i, (label, val) in enumerate(thread_rows):
        y   = header_h + i * (bar_h + gap)
        val = max(0, min(100, val))
        fw  = hb_bar_w * val / 100
        els += [
            f'<text x="{hb_lbl_x + hb_lbl_w}" y="{y + bar_h/2 + 4:.0f}" text-anchor="end" class="cf-lbl">{html.escape(label)}</text>',
            f'<rect x="{hb_bar_x}" y="{y}" width="{hb_bar_w}" height="{bar_h}" rx="3" fill="var(--rule-faint)" opacity="0.9"/>',
            f'<line x1="{hb_bar_x + hb_bar_w/2:.1f}" y1="{y-2}" x2="{hb_bar_x + hb_bar_w/2:.1f}" y2="{y+bar_h+2}" stroke="var(--ink-faint)" stroke-width="0.6" stroke-dasharray="2,2"/>',
            f'<rect x="{hb_bar_x}" y="{y}" width="{fw:.1f}" height="{bar_h}" rx="3" class="cf-thread-fill"/>',
            f'<text x="{hb_bar_x + fw + 8}" y="{y + bar_h/2 + 4:.0f}" class="cf-score">{val}</text>',
        ]

    return (
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="cf-svg">'
        f'{"".join(els)}'
        f'</svg>'
    )


def corpus_stat_strip_html(ss: dict) -> str:
    """Editorial corpus stat strip — 4 large numbers in a horizontal band."""
    def fmt(n: object) -> str:
        if isinstance(n, int) and n >= 1000:
            return f'{n:,}'
        return str(n) if n is not None else '\u2014'
    stats = [
        (fmt(ss.get("sessions_analyzed")),    "Sessions"),
        (fmt(ss.get("messages_analyzed")),    "Messages"),
        (str(ss.get("observation_span_days", "\u2014")), "Days observed"),
        (str(ss.get("active_projects", "\u2014")),       "Projects"),
    ]
    tiles = "".join(
        f'<div class="stat-tile">'
        f'<div class="stat-val">{val}</div>'
        f'<div class="stat-lbl">{lbl}</div>'
        f'</div>'
        for val, lbl in stats
    )
    return f'<div class="stat-strip">{tiles}</div>'


def belief_pills_html(beliefs: list) -> str:
    """Core beliefs as an interactive pill cloud — click a pill to expand its analysis."""
    if not beliefs:
        return "<p class='prose'>\u2014</p>"
    uid = f"bc{abs(hash(tuple(b['principle'] for b in beliefs))) % 99999}"
    pills = "".join(
        f'<button class="belief-pill" data-cloud="{uid}" data-idx="{i}" '
        f'aria-expanded="false">{html.escape(b["principle"], quote=False)}</button>'
        for i, b in enumerate(beliefs)
    )
    panels = "".join(
        f'<div class="belief-panel" id="{uid}-{i}" role="region" hidden>'
        f'<p class="belief-panel-body">{html.escape(b["body"], quote=False)}</p>'
        f'</div>'
        for i, b in enumerate(beliefs)
    )
    script = (
        f'<script>(function(){{'
        f'var pills=document.querySelectorAll(".belief-pill[data-cloud=\'{uid}\']");'
        f'pills.forEach(function(btn){{'
        f'btn.addEventListener("click",function(){{'
        f'var idx=this.dataset.idx,open=this.getAttribute("aria-expanded")==="true";'
        f'pills.forEach(function(p){{p.setAttribute("aria-expanded","false");p.classList.remove("active");}});'
        f'document.querySelectorAll(".belief-panel[id^=\'{uid}-\']").forEach(function(p){{p.hidden=true;}});'
        f'if(!open){{'
        f'this.setAttribute("aria-expanded","true");this.classList.add("active");'
        f'document.getElementById("{uid}-"+idx).hidden=false;'
        f'}}'
        f'}});'
        f'}});'
        f'}})();</script>'
    )
    return f'<div class="belief-cloud">{pills}</div><div class="belief-panels">{panels}</div>{script}'


def _action_badge(action: str) -> str:
    """Colored pill for ADD / MODIFY / DELETE action labels.

    Data model uses "remove" (per validator VALID_ACTIONS); the rendered label
    reads "DELETE" because that is the plain-English verb for the operation.
    """
    act = (action or "").lower()
    cls = {"add": "act-add", "modify": "act-modify", "remove": "act-remove"}.get(act, "act-add")
    label_map = {"add": "ADD", "modify": "MODIFY", "remove": "DELETE"}
    label = label_map.get(act, "ADD")
    return f'<span class="rec-badge {cls}">{label}</span>'


def claude_md_rewrites_modal_html(rewrites: dict) -> str:
    """Render the modal overlay that exposes post-rewrite CLAUDE.md drafts.
    Produces the modal DOM + a <script> block wiring the Open/Close/Copy/Download actions.
    The button that opens this modal is rendered separately in claude_md_recs_html.
    Returns an empty string if no usable rewrites are present."""
    if not isinstance(rewrites, dict):
        return ""
    entries = [(k, rewrites.get(k)) for k in ("global", "project") if rewrites.get(k)]
    if not entries:
        return ""

    uid = f"cmrw{abs(hash(tuple((k, (v or '')[:120]) for k, v in entries))) % 99999}"
    tab_labels = {"global": "Global (~/.claude/CLAUDE.md)", "project": "Project (./CLAUDE.md)"}
    tabs_html = "".join(
        f'<button class="cmrw-tab{" active" if i == 0 else ""}" '
        f'data-modal="{uid}" data-tab="{k}" aria-selected="{"true" if i==0 else "false"}">'
        f'{esc(tab_labels[k])}</button>'
        for i, (k, _) in enumerate(entries)
    )
    bodies_html = "".join(
        f'<pre class="cmrw-body{" active" if i == 0 else ""}" '
        f'data-modal="{uid}" data-tab="{k}" data-filename="{"CLAUDE-" + k + ".md"}"'
        f'>{esc(v)}</pre>'
        for i, (k, v) in enumerate(entries)
    )

    modal = (
        f'<div class="cmrw-modal" id="{uid}" role="dialog" aria-modal="true" aria-hidden="true" data-modal="{uid}">'
        f'  <div class="cmrw-backdrop" data-modal="{uid}" data-action="close"></div>'
        f'  <div class="cmrw-panel">'
        f'    <header class="cmrw-head">'
        f'      <div>'
        f'        <div class="cmrw-eyebrow">Rewritten drafts</div>'
        f'        <h3 class="cmrw-title">CLAUDE.md &mdash; post-rewrite</h3>'
        f'      </div>'
        f'      <button class="cmrw-close" data-modal="{uid}" data-action="close" aria-label="Close">&times;</button>'
        f'    </header>'
        f'    <div class="cmrw-tabbar" role="tablist">{tabs_html}</div>'
        f'    <div class="cmrw-body-wrap">{bodies_html}</div>'
        f'    <footer class="cmrw-foot">'
        f'      <div class="cmrw-hint">Drafts are exact file contents. Review, then paste into your CLAUDE.md or use Download.</div>'
        f'      <div class="cmrw-actions">'
        f'        <button class="cmrw-btn" data-modal="{uid}" data-action="copy">Copy</button>'
        f'        <button class="cmrw-btn cmrw-btn-primary" data-modal="{uid}" data-action="download">Download .md</button>'
        f'      </div>'
        f'    </footer>'
        f'  </div>'
        f'</div>'
    )

    # JavaScript: open is triggered by the section button (see claude_md_recs_html);
    # close/tab/copy/download are wired here against the modal id.
    # IMPORTANT: portal the modal up to <body> so position:fixed works. The modal
    # is initially rendered inside the section; CSS transforms on the section
    # ancestors (scroll-reveal, tab entrance) would otherwise trap a fixed-position
    # child as if it were absolutely positioned within the transformed container.
    script = (
        f'<script>(function(){{'
        f'var mid="{uid}";'
        f'var modal=document.getElementById(mid);if(!modal)return;'
        f'if(modal.parentElement!==document.body){{document.body.appendChild(modal);}}'
        f'function setActive(tab){{'
        f'  modal.querySelectorAll(".cmrw-tab[data-modal=\'"+mid+"\']").forEach(function(b){{'
        f'    var on=b.dataset.tab===tab;b.classList.toggle("active",on);b.setAttribute("aria-selected",on?"true":"false");'
        f'  }});'
        f'  modal.querySelectorAll(".cmrw-body[data-modal=\'"+mid+"\']").forEach(function(p){{'
        f'    p.classList.toggle("active",p.dataset.tab===tab);'
        f'  }});'
        f'}}'
        f'function activeBody(){{return modal.querySelector(".cmrw-body.active[data-modal=\'"+mid+"\']");}}'
        f'function close(){{'
        f'  modal.classList.remove("open");modal.setAttribute("aria-hidden","true");'
        f'  document.body.classList.remove("cmrw-lock");'
        f'}}'
        f'function open(){{'
        f'  modal.classList.add("open");modal.setAttribute("aria-hidden","false");'
        f'  document.body.classList.add("cmrw-lock");'
        f'}}'
        f'document.querySelectorAll(".cmrw-open[data-modal=\'"+mid+"\']").forEach(function(b){{'
        f'  b.addEventListener("click",function(e){{e.preventDefault();open();}});'
        f'}});'
        f'modal.querySelectorAll("[data-action=\'close\'][data-modal=\'"+mid+"\']").forEach(function(b){{'
        f'  b.addEventListener("click",close);'
        f'}});'
        f'modal.querySelectorAll(".cmrw-tab[data-modal=\'"+mid+"\']").forEach(function(b){{'
        f'  b.addEventListener("click",function(){{setActive(b.dataset.tab);}});'
        f'}});'
        f'modal.querySelectorAll("[data-action=\'copy\'][data-modal=\'"+mid+"\']").forEach(function(b){{'
        f'  b.addEventListener("click",function(){{'
        f'    var body=activeBody();if(!body)return;'
        f'    navigator.clipboard.writeText(body.textContent).then(function(){{'
        f'      var t=b.textContent;b.textContent="Copied ✓";setTimeout(function(){{b.textContent=t;}},1400);'
        f'    }}).catch(function(){{b.textContent="Copy failed";}});'
        f'  }});'
        f'}});'
        f'modal.querySelectorAll("[data-action=\'download\'][data-modal=\'"+mid+"\']").forEach(function(b){{'
        f'  b.addEventListener("click",function(){{'
        f'    var body=activeBody();if(!body)return;'
        f'    var blob=new Blob([body.textContent],{{type:"text/markdown;charset=utf-8"}});'
        f'    var a=document.createElement("a");'
        f'    a.href=URL.createObjectURL(blob);a.download=body.dataset.filename||"CLAUDE.md";'
        f'    document.body.appendChild(a);a.click();setTimeout(function(){{'
        f'      URL.revokeObjectURL(a.href);a.remove();'
        f'    }},200);'
        f'  }});'
        f'}});'
        f'document.addEventListener("keydown",function(e){{'
        f'  if(e.key==="Escape"&&modal.classList.contains("open"))close();'
        f'}});'
        f'}})();</script>'
    )
    return modal + script


def claude_md_recs_html(cmr: dict) -> str:
    """Render the CLAUDE.md recommendations block: summary + per-item cards.
    Also emits the 'View full drafts' button + modal if rewrites are present."""
    if not cmr or not cmr.get("items"):
        return "<p class='prose'>—</p>"
    summary_html = f'<p class="prose rec-summary">{esc(cmr.get("summary", ""))}</p>' if cmr.get("summary") else ""

    # Button + modal (only if rewrites exist)
    rewrites = cmr.get("rewrites") or {}
    rewrites = {k: v for k, v in rewrites.items() if v and k in ("global", "project")}
    header_bar = ""
    modal_html = ""
    if rewrites:
        # Re-derive the uid the modal uses so the button points at the right modal
        entries = [(k, rewrites.get(k)) for k in ("global", "project") if rewrites.get(k)]
        uid = f"cmrw{abs(hash(tuple((k, (v or '')[:120]) for k, v in entries))) % 99999}"
        count_label = "both drafts" if len(rewrites) == 2 else (f'{list(rewrites.keys())[0]} draft')
        header_bar = (
            f'<div class="rec-toolbar">'
            f'  <button class="cmrw-open" data-modal="{uid}" aria-haspopup="dialog">'
            f'    View full drafts <span class="cmrw-btn-count">({esc(count_label)})</span>'
            f'    <span aria-hidden="true" class="cmrw-btn-arrow">&rarr;</span>'
            f'  </button>'
            f'</div>'
        )
        modal_html = claude_md_rewrites_modal_html(rewrites)

    cards = []
    for i, item in enumerate(cmr.get("items", [])):
        action = item.get("action", "add")
        act = (action or "").lower()
        target = item.get("target", "project")
        current = item.get("current", "")
        proposed = item.get("proposed", "")

        # Description is the prominent header line (always visible). If the
        # analyst didn't supply one (older profile), fall back to a generic
        # "<action> in <target> CLAUDE.md" so the card still reads.
        description = (item.get("description") or "").strip()
        if not description:
            description = {
                "add":    f"Add to {target} CLAUDE.md",
                "modify": f"Modify in {target} CLAUDE.md",
                "remove": f"Delete from {target} CLAUDE.md",
            }.get(act, f"Change in {target} CLAUDE.md")

        # Code block — click-to-expand. Only the code itself collapses; the
        # card header, Change reason, and Summary stay visible. Each content
        # type gets its own summary label so the user knows what they're
        # about to reveal.
        def _collapsible_code(summary_label: str, code_html: str) -> str:
            return (
                f'<details class="rec-code-details">'
                f'<summary class="rec-code-summary">'
                f'<span class="rec-code-toggle-label">{esc(summary_label)}</span>'
                f'<span class="rec-chevron" aria-hidden="true">&#9662;</span>'
                f'</summary>'
                f'<div class="rec-code-details-body">{code_html}</div>'
                f'</details>'
            )

        diff_block = ""
        if act == "modify" and current and proposed:
            inner = (
                f'<div class="rec-diff">'
                f'  <div class="rec-diff-col">'
                f'    <div class="rec-code-label rec-code-label-current">Current</div>'
                f'    <pre class="rec-code rec-code-current">{esc(current)}</pre>'
                f'  </div>'
                f'  <div class="rec-diff-col">'
                f'    <div class="rec-code-label rec-code-label-proposed">Proposed</div>'
                f'    <pre class="rec-code rec-code-proposed">{esc(proposed)}</pre>'
                f'  </div>'
                f'</div>'
            )
            diff_block = _collapsible_code("Show diff (current → proposed)", inner)
        elif act == "add" and proposed:
            inner = f'<pre class="rec-code rec-code-proposed">{esc(proposed)}</pre>'
            diff_block = _collapsible_code("Show new content", inner)
        elif act == "remove" and current:
            inner = f'<pre class="rec-code rec-code-delete">{esc(current)}</pre>'
            diff_block = _collapsible_code("Show content to be deleted", inner)
        elif current or proposed:
            inner = ""
            if current:
                inner += f'<div class="rec-code-label">Current</div><pre class="rec-code rec-code-current">{esc(current)}</pre>'
            if proposed:
                inner += f'<div class="rec-code-label rec-code-label-proposed">Proposed</div><pre class="rec-code rec-code-proposed">{esc(proposed)}</pre>'
            diff_block = _collapsible_code("Show content", inner) if inner else ""

        target_meta = (
            f'<div class="rec-target-meta">Target: <span>{esc(target)} CLAUDE.md</span></div>'
        )

        reason = item.get("reason", "") or ""
        reason_field = (
            f'<div class="rec-field">'
            f'  <dt class="rec-field-label">Change reason</dt>'
            f'  <dd class="rec-field-body">{esc(reason) if reason else "—"}</dd>'
            f'</div>'
        )

        evidence = item.get("evidence", "") or ""
        summary_field = (
            f'<div class="rec-field">'
            f'  <dt class="rec-field-label">Summary</dt>'
            f'  <dd class="rec-field-body rec-field-summary">{esc(evidence) if evidence else "—"}</dd>'
            f'</div>'
        )

        cards.append(
            f'<article class="rec-card rec-card-cmd" data-action="{esc(act)}">'
            f'<header class="rec-head">'
            f'<span class="rec-num">{i+1:02d}</span>'
            f'{_action_badge(action)}'
            f'<span class="rec-desc">{esc(description)}</span>'
            f'</header>'
            f'<div class="rec-body rec-body-fields">'
            f'{target_meta}{diff_block}'
            f'<dl class="rec-body-fields-dl">{reason_field}{summary_field}</dl>'
            f'</div>'
            f'</article>'
        )
    return f'{header_bar}{summary_html}<div class="rec-stack">{"".join(cards)}</div>{modal_html}'


def environment_recs_html(env: dict) -> str:
    """Render the environment recommendations block: summary + per-category card groups."""
    if not env:
        return "<p class='prose'>—</p>"
    summary_html = f'<p class="prose rec-summary">{esc(env.get("summary", ""))}</p>' if env.get("summary") else ""

    category_meta = [
        ("skills",      "Skills",       "Claude Code skills to install, tune, or uninstall."),
        ("hooks",       "Hooks",        "SessionStart / PreToolUse / PostToolUse / Stop hooks configured in settings."),
        ("mcp_servers", "MCP servers",  "Model Context Protocol servers exposing tools to Claude."),
        ("subagents",   "Subagents",    "Custom agent definitions at .claude/agents/*.md, dispatched via the Agent tool."),
    ]

    # Significance → numeric rank for max-aggregation at category level
    _sig_rank = {"low": 1, "moderate": 2, "high": 3}
    _rank_to_sig = {1: "low", 2: "moderate", 3: "high"}

    def _sig_pips(sig: str) -> str:
        """3-dot indicator: ●○○ low / ●●○ moderate / ●●● high. Accessible
        via aria-label so screen readers announce the rating."""
        sig = (sig or "low").lower()
        if sig not in ("low", "moderate", "high"):
            sig = "low"
        filled = _sig_rank.get(sig, 1)
        dots = "".join(
            f'<span class="sig-pip sig-pip-{"on" if i < filled else "off"}"></span>'
            for i in range(3)
        )
        return (
            f'<span class="sig-indicator sig-{sig}" aria-label="significance: {sig}">'
            f'<span class="sig-label">{sig}</span>'
            f'<span class="sig-pips">{dots}</span>'
            f'</span>'
        )

    groups = []
    for key, label, blurb in category_meta:
        items = env.get(key) or []
        if not items:
            continue

        # Compute category-level significance = max item significance
        item_sigs = [_sig_rank.get((it.get("significance") or "").lower(), 1) for it in items]
        cat_sig = _rank_to_sig.get(max(item_sigs) if item_sigs else 1, "low")

        cards = []
        for i, item in enumerate(items):
            action = item.get("action", "add")
            act = (action or "").lower()
            name = item.get("name", "")
            proposal = item.get("proposal", "")
            reason = item.get("reason", "")
            evidence = item.get("evidence", "")
            item_sig = (item.get("significance") or "low").lower()
            item_sig_pct = item.get("significance_pct")

            # Click-to-expand — <summary> is the collapsed row (num + action
            # badge + name + significance pip), body reveals proposal /
            # reason / evidence. Chevron via CSS only.
            proposal_html = f'<p class="rec-proposal">{esc(proposal)}</p>' if proposal else ""
            reason_html = (
                f'<div class="rec-field">'
                f'  <dt class="rec-field-label">Change reason</dt>'
                f'  <dd class="rec-field-body">{esc(reason) if reason else "—"}</dd>'
                f'</div>'
            )
            evidence_html = (
                f'<div class="rec-field">'
                f'  <dt class="rec-field-label">Summary</dt>'
                f'  <dd class="rec-field-body rec-field-summary">{esc(evidence)}</dd>'
                f'</div>'
            ) if evidence else ""
            sig_field_html = (
                f'<div class="rec-field">'
                f'  <dt class="rec-field-label">Significance</dt>'
                f'  <dd class="rec-field-body">'
                f'    {_sig_pips(item_sig)}'
                + (f'<span class="sig-pct">{int(item_sig_pct)}/100</span>' if isinstance(item_sig_pct, (int, float)) else "")
                + f'  </dd>'
                f'</div>'
            )

            cards.append(
                f'<details class="rec-card rec-card-env" data-action="{esc(act)}" data-significance="{esc(item_sig)}">'
                f'<summary class="rec-head rec-head-toggle">'
                f'<span class="rec-num">{i+1:02d}</span>'
                f'{_action_badge(action)}'
                f'<span class="rec-name">{esc(name)}</span>'
                f'<span class="rec-summary-right">'
                f'  {_sig_pips(item_sig)}'
                f'  <span class="rec-chevron" aria-hidden="true">&#9662;</span>'
                f'</span>'
                f'</summary>'
                f'<dl class="rec-body rec-body-fields">'
                f'{sig_field_html}{proposal_html}{reason_html}{evidence_html}'
                f'</dl>'
                f'</details>'
            )

        # Wrap the whole category in <details> so Skills/Hooks/MCP/Subagents
        # are themselves click-to-expand. Category summary shows label, item
        # count, and the aggregated significance (max of items). Closed by
        # default — users skim category bars, then expand on demand.
        groups.append(
            f'<details class="rec-group rec-group-collapsible" data-significance="{esc(cat_sig)}">'
            f'<summary class="rec-group-summary">'
            f'<h3 class="subsection-head rec-cat-head">{esc(label)}</h3>'
            f'<span class="rec-cat-count">{len(items)} item{"s" if len(items) != 1 else ""}</span>'
            f'<span class="rec-group-summary-right">'
            f'  {_sig_pips(cat_sig)}'
            f'  <span class="rec-chevron" aria-hidden="true">&#9662;</span>'
            f'</span>'
            f'</summary>'
            f'<p class="caption rec-cat-blurb">{esc(blurb)}</p>'
            f'<div class="rec-stack">{"".join(cards)}</div>'
            f'</details>'
        )
    return f'{summary_html}{"".join(groups)}' if groups else f'{summary_html}<p class="prose">—</p>'


def priority_interventions_html(items: list) -> str:
    """Render the Combined-tab capstone: 3-5 top interventions with cross-frame fit."""
    if not items:
        return "<p class='prose'>—</p>"
    source_meta = {
        "claude_md":    ("CLAUDE.md",    "pi-src-claude"),
        "skill":        ("Skill",        "pi-src-skill"),
        "hook":         ("Hook",         "pi-src-hook"),
        "mcp_server":   ("MCP server",   "pi-src-mcp"),
        "subagent":     ("Subagent",     "pi-src-subagent"),
    }
    cards = []
    for i, item in enumerate(items):
        src = item.get("source_category", "claude_md")
        src_label, src_cls = source_meta.get(src, (src, "pi-src-claude"))
        cards.append(
            f'<article class="pi-card">'
            f'<div class="pi-rank">{i+1:02d}</div>'
            f'<div class="pi-body">'
            f'<div class="pi-meta">'
            f'<span class="pi-source {src_cls}">{esc(src_label)}</span>'
            f'</div>'
            f'<h3 class="pi-title">{esc(item.get("title", ""))}</h3>'
            f'<div class="pi-field"><dt>What to change</dt><dd>{esc(item.get("what_to_change", ""))}</dd></div>'
            f'<div class="pi-field"><dt>Why it fits this architecture</dt><dd>{esc(item.get("why_it_fits", ""))}</dd></div>'
            f'<div class="pi-field pi-impact"><dt>Projected impact</dt><dd>{esc(item.get("projected_impact", ""))}</dd></div>'
            f'</div>'
            f'</article>'
        )
    return f'<ol class="pi-stack">{"".join(cards)}</ol>'


def growth_timeline_html(items: list) -> str:
    """Numbered vertical timeline for growth pathway steps."""
    if not items:
        return "<p class='prose'>\u2014</p>"
    steps = "".join(
        f'<li class="gtl-step">'
        f'<div class="gtl-num">{i+1:02d}</div>'
        f'<div class="gtl-content">'
        f'<div class="gtl-title">{html.escape(g["title"], quote=False)}</div>'
        f'<p class="gtl-body">{html.escape(g["body"], quote=False)}</p>'
        f'</div>'
        f'</li>'
        for i, g in enumerate(items)
    )
    return f'<ol class="growth-timeline">{steps}</ol>'


# ---------- HTML helpers -------------------------------------------------

def esc(s: str) -> str:
    return html.escape(s, quote=False)


def _confidence_band(c) -> str:
    """Map a confidence value into a qualitative band.

    Accepts either:
      - a categorical string ("low" | "moderate" | "high") — returned as
        "<value> confidence"
      - a 0-1 numeric — mapped per legacy logic

    Used for headline confidence labels where a small number reads as noise
    ('confidence 12%') rather than information. Thread / MBTI / origins / weather
    callers pass the categorical value directly; AIQ and legacy callers pass the
    numeric 0-1."""
    if c is None:
        return ""
    if isinstance(c, str):
        v = c.strip().lower()
        if v in ("low", "moderate", "high"):
            return f"conf · {v}"
        return ""
    if not isinstance(c, (int, float)):
        return ""
    if c >= 0.50:
        return "conf · high"
    if c >= 0.25:
        return "conf · moderate"
    if c >= 0.10:
        return "conf · low"
    return "near-noise"


def _confidence_pill(conf: str | None, pct=None, extra_cls: str = "") -> str:
    """Render a small confidence pill matching the origin-conf styling.
    Format: `conf · moderate · 47`. Three segments: the fixed `conf` label,
    the categorical band, and the numeric percentile. Both band and pct
    visible reduces the 'why is this confidence X?' mystery: categorical
    is register, numeric is provenance."""
    key = (conf or "moderate").strip().lower()
    if key not in ("high", "moderate", "low"):
        key = "moderate"
    pct_html = ""
    if isinstance(pct, (int, float)):
        pct_html = f'<span class="origin-conf-pct"> · {int(pct)}</span>'
    cls = f"origin-conf origin-conf-{key}"
    if extra_cls:
        cls = f"{cls} {extra_cls}"
    return f'<span class="{cls}">conf · {esc(key)}{pct_html}</span>'


def _remediation_html(rem: str | None) -> str:
    """Render the paired remediation block beneath a blind_spot / shadow body.
    Returns empty string when no remediation is attached (back-compat for
    legacy profiles generated before the schema addition)."""
    if not rem or not str(rem).strip():
        return ""
    return (
        '<div class="ledger-remediation">'
        '<div class="ledger-remediation-label">Move</div>'
        f'<p>{esc(rem)}</p>'
        '</div>'
    )


def _origins_html(origins: list | None) -> str:
    """Render the §Origins ledger — Reflected-Self developmental hypotheses.
    Each origin shows a pattern title, primary hypothesis with a confidence
    pill, optional 0-2 alternatives as a nested expandable, and a grounding
    line. Returns empty string when no origins present."""
    if not origins or not isinstance(origins, list):
        return ""
    cards: list[str] = []
    _valid = {"high", "moderate", "low"}
    for o in origins:
        if not isinstance(o, dict):
            continue
        pattern = esc(o.get("pattern", ""))
        grounding = esc(o.get("grounding", ""))
        primary = o.get("primary") or {}
        p_hyp = esc(primary.get("hypothesis", ""))
        p_conf = primary.get("confidence", "moderate")
        p_conf_key = p_conf if p_conf in _valid else "moderate"
        p_conf_cls = f"origin-conf origin-conf-{p_conf_key}"
        p_conf_label = f"conf · {p_conf_key}"

        alternatives = o.get("alternatives") or []
        alt_html = ""
        if alternatives:
            alt_rows = []
            for a in alternatives:
                if not isinstance(a, dict):
                    continue
                a_hyp = esc(a.get("hypothesis", ""))
                a_conf = a.get("confidence", "low")
                a_conf_key = a_conf if a_conf in _valid else "low"
                a_conf_cls = f"origin-conf origin-conf-{a_conf_key}"
                a_conf_label = f"conf · {a_conf_key}"
                alt_rows.append(
                    f'<div class="origin-alt">'
                    f'  <span class="{a_conf_cls}">{esc(a_conf_label)}</span>'
                    f'  <p>{a_hyp}</p>'
                    f'</div>'
                )
            if alt_rows:
                alt_html = (
                    f'<details class="origin-alts">'
                    f'<summary>Alternative reading{"s" if len(alt_rows) > 1 else ""} ({len(alt_rows)})</summary>'
                    f'{"".join(alt_rows)}'
                    f'</details>'
                )

        cards.append(
            f'<article class="origin-card">'
            f'  <header class="origin-head">'
            f'    <h3 class="origin-pattern">{pattern}</h3>'
            f'    <span class="{p_conf_cls}">{esc(p_conf_label)}</span>'
            f'  </header>'
            f'  <p class="origin-hypothesis">{p_hyp}</p>'
            f'  {alt_html}'
            + (f'  <p class="origin-grounding"><span class="origin-grounding-label">Grounding</span>{grounding}</p>' if grounding else "")
            + f'</article>'
        )
    if not cards:
        return ""
    return f'<div class="origins-grid">{"".join(cards)}</div>'


def _stack_li(i: int, c: dict) -> str:
    """Render one cognitive-stack list item. If the item has a 'code' field
    (e.g. 'Fi', 'Ne') it is shown as a small secondary badge below the name,
    keeping the primary label in plain English."""
    code_html = f'<div class="stack-code">{esc(c["code"])}</div>' if c.get("code") else ""
    return (
        f'<li class="stack-item">'
        f'<div class="stack-index">{i+1:02d}</div>'
        f'<div class="stack-meta">'
        f'<div class="stack-position">{esc(c["position"])}</div>'
        f'<div class="stack-name">{esc(c["name"])}</div>'
        f'{code_html}'
        f'</div>'
        f'<p class="stack-desc">{esc(c["description"])}</p>'
        f'</li>'
    )


def paragraphs(items: list[str], drop_cap: bool = False) -> str:
    return "".join(
        f'<p class="{"prose drop-cap" if drop_cap and i == 0 else "prose"}">{esc(p)}</p>'
        for i, p in enumerate(items)
    )


def conclusion_paragraphs(items: list[str]) -> str:
    """Drop cap on first paragraph; visual rule + epitaph treatment on last."""
    if not items:
        return ""
    parts = []
    for i, p in enumerate(items):
        if len(items) > 1 and i == len(items) - 1:
            cls = "prose conclusion-close"
        elif i == 0:
            cls = "prose drop-cap"
        else:
            cls = "prose"
        parts.append(f'<p class="{cls}">{esc(p)}</p>')
    return "".join(parts)


def hypothesis_block(text: str | None, variant: str = "section") -> str:
    """Render an optional `hypothesis` field as a visually-distinct "Interpretive
    reading" subsection. Returns empty string when text is falsy, so callers can
    append unconditionally. `variant` picks a size class: "section" for
    section-level hypotheses (traits/attachment/eri/mbti), "item" for per-item
    hypotheses nested inside strength/shadow/pattern cards."""
    if not text or not isinstance(text, str) or not text.strip():
        return ""
    cls = "hypothesis-block" + (" hypothesis-item" if variant == "item" else " hypothesis-section")
    return (
        f'<div class="{cls}">'
        f'  <div class="hypothesis-label">Interpretive reading</div>'
        f'  <p class="hypothesis-body">{esc(text.strip())}</p>'
        f'</div>'
    )


class _SecCounter:
    """Auto-incrementing section counter — call .n() to get the next number."""
    def __init__(self, start: int = 1) -> None:
        self._n = start - 1
    def n(self) -> int:
        self._n += 1
        return self._n


def section(num: int, kicker: str, title: str, body_html: str,
            margin: str = "", extra_cls: str = "") -> str:
    cls   = ("study " + extra_cls).strip()
    sid   = f's{num:02d}-{kicker.lower().replace(" ", "-")}'
    margin_html = f'<div class="margin-body">{esc(margin)}</div>' if margin else ""
    return f'''
<section id="{sid}" class="{cls}">
  <aside class="margin-note">
    <div class="section-num">{num:02d}</div>
    <div class="section-kicker">{esc(kicker)}</div>
    {margin_html}
  </aside>
  <div class="section-body">
    <h2 class="section-title">{esc(title)}</h2>
    {body_html}
  </div>
</section>
'''


# ---------- View-panel helpers -------------------------------------------

def _extract_vd(source: dict, is_primary: bool, primary_subject: dict, profile_root: dict = None) -> dict:
    """Normalize into a flat view-data dict regardless of whether source is
    the full profile or an abbreviated view_log sibling."""
    extra = {}
    # Recommendation fields (ABTI-sourced): pull from source first, fall back to profile_root.
    # In hybrid Base Analysis the source is `{**profile, **view_log}`, and the recommendations
    # live at profile-root (merge.py doesn't put them in view_log) so source fallback catches them.
    _cmr = source.get("claude_md_recommendations") or (profile_root or {}).get("claude_md_recommendations")
    _env = source.get("environment_recommendations") or (profile_root or {}).get("environment_recommendations")

    if is_primary:
        return {
            "type_code":      primary_subject["type_code"],
            "type_name":      primary_subject["type_name"],
            "tagline":        primary_subject["tagline"],
            "dimensions":     source["dimensions"],
            "introduction":   source["introduction"],
            "cognitive_stack": source.get("cognitive_stack"),
            "strengths":      source["strengths"],
            "blind_spots":    source["blind_spots"],
            "subject_stats":  primary_subject,
            "under_stress":   (profile_root or source).get("under_stress"),
            "claude_md_recommendations":   _cmr,
            "environment_recommendations": _env,
            **extra,
        }
    return {
        "type_code":      source["type_code"],
        "type_name":      source["type_name"],
        "tagline":        source["tagline"],
        "dimensions":     source["dimensions"],
        "introduction":   source["introduction"],
        "cognitive_stack": source.get("cognitive_stack"),
        "strengths":      source["strengths"],
        "blind_spots":    source["blind_spots"],
        "subject_stats":  primary_subject,
        "under_stress":   (profile_root or source).get("under_stress"),
        "claude_md_recommendations":   _cmr,
        "environment_recommendations": _env,
        **extra,
    }


def render_view_panel(view_id: str, vd: dict, subject_name: str, shared_html: str = "") -> str:
    """Render sections 01–06 (hero + intro + cog-stack + dims + strengths + blind spots)
    for one analysis lens."""
    ss = vd["subject_stats"]

    stats_html = ""
    study_label = "Character Study"
    if ss:
        study_label = f'Character study \u2116{ss["sessions_analyzed"]:03d}'
        stats_html = f'''
    <dl class="hero-stats">
      <div><dt>Sessions</dt><dd>{ss["sessions_analyzed"]}</dd></div>
      <div><dt>Messages</dt><dd>{ss["messages_analyzed"]}</dd></div>
      <div><dt>Span</dt><dd>{ss["observation_span_days"]} days</dd></div>
      <div><dt>Projects</dt><dd>{ss["active_projects"]}</dd></div>
      <div><dt>Region</dt><dd>{esc(ss["region"])}</dd></div>
      <div><dt>Period</dt><dd>{esc(ss["observation_period"])}</dd></div>
    </dl>'''

    display_code = esc(vd["type_code"])
    display_name = esc(vd["type_name"])
    eyebrow = "ABTI · A Behavioral Typology Instrument"

    hero = f'''
<header class="hero">
  <div class="hero-grid">
    <div class="hero-meta">
      <div class="hero-eyebrow">{eyebrow}</div>
      <div class="hero-study">{study_label}</div>
    </div>
    <div class="hero-main">
      <div class="type-code">{display_code}</div>
      <h1 class="hero-name">{esc(subject_name)}</h1>
      <div class="type-name">
        {display_name}
        <button class="types-btn" data-code="{esc(vd['type_code'])}" onclick="openTypesWindow(this.dataset.code)">all 28 types &#8599;</button>
      </div>
      <p class="tagline">{esc(vd["tagline"])}</p>
    </div>
    {stats_html}
  </div>
</header>
'''

    _n = _SecCounter()

    s02 = section(
        _n.n(), "Introduction", "The premise",
        paragraphs(vd["introduction"], drop_cap=True),
        margin="An opening sketch of the subject, drawn from raw session logs and direct correspondence.",
        extra_cls="study-first",
    )

    # ── §2 Architecture: cognitive stack + six-axis radar + dimension bars ──
    cstack = vd.get("cognitive_stack")
    dims   = vd.get("dimensions") or []
    arch_body = ""
    if cstack:
        items     = "".join(_stack_li(i, c) for i, c in enumerate(cstack))
        arch_body += (
            f'<h3 class="subsection-head">Cognitive architecture</h3>'
            f'<ol class="stack">{items}</ol>'
        )
    if dims:
        arch_body += (
            f'<h3 class="subsection-head">Six axes</h3>'
            f'<div class="radar-wrap">{radar_svg(dims)}</div>'
            f'<h3 class="subsection-head detail-head">Scores in detail</h3>'
            f'<div class="radar-wrap">{dimension_bars_svg(dims)}</div>'
            f'<p class="caption">Radar shows the profile shape; bars show exact scores. '
            f'The asymmetry is deliberate — a radar that comes out round reveals nothing.</p>'
        )
    s03 = section(
        _n.n(), "Architecture", "How they're wired",
        arch_body if arch_body else "<p class='prose'>—</p>",
        margin="Four behavioral drives and six scored dimensions. The inferior position is where the subject is most likely to be surprised by himself; the lowest axis score is where the behavioral record breaks the symmetry.",
    )

    # Corpus stat strip — visual break between Architecture and Character
    stat_strip = corpus_stat_strip_html(ss) if ss else ""

    # ── §3 Character: strengths and blind spots as one merged section ───────
    # Each item is a click-to-expand <details> — the title is always visible,
    # the body and remediation reveal on click. Keeps the auto-numbered ledger
    # styling via counter-increment on .ledger-item. ABTI panel only; the
    # Self-Assessment and Combined panels still use the flat <ol>/<li> layout.
    str_items = "".join(
        f'<details class="ledger-item">'
        f'  <summary class="ledger-summary"><h3>{esc(x["title"])}</h3>'
        f'  <span class="ledger-chevron" aria-hidden="true">&#9662;</span></summary>'
        f'  <div class="ledger-body"><p>{esc(x["body"])}</p></div>'
        f'</details>'
        for x in vd["strengths"]
    )
    bs_items = "".join(
        f'<details class="ledger-item ledger-shadow">'
        f'  <summary class="ledger-summary"><h3>{esc(x["title"])}</h3>'
        f'  <span class="ledger-chevron" aria-hidden="true">&#9662;</span></summary>'
        f'  <div class="ledger-body"><p>{esc(x["body"])}</p>'
        f'  {_remediation_html(x.get("remediation"))}</div>'
        f'</details>'
        for x in vd["blind_spots"]
    )
    char_body = (
        f'<h3 class="subsection-head">Strengths</h3>'
        f'<div class="ledger ledger-collapsible">{str_items}</div>'
        f'<h3 class="subsection-head">Blind spots</h3>'
        f'<div class="ledger ledger-collapsible ledger-follow">{bs_items}</div>'
    )
    s04 = section(
        _n.n(), "Character", "Strengths & blind spots",
        char_body,
        margin="The load-bearing habits and the corresponding liabilities. Both columns are evidenced in the same logs — the strength and the blind spot are often the same behavior, viewed from different angles. Click any to expand.",
    )

    # §04 CLAUDE.md recommendations and §05 Claude Code setup were moved out
    # of this function — they now live inside shared_html so they render right
    # before Forward / Growth pathway (adjacent to the prescriptive sections),
    # not between Character and Fingerprint. See the shared_html block in
    # render_profile_html for the new placement.

    return f'<div class="view-panel" data-view="{view_id}">{hero}{s02}{s03}{stat_strip}{s04}{shared_html}</div>'


# ── Self-Report rendering helpers (Threads + ECR-R + MBTI translation +
#    inferred_patterns + foundation + weather + origins) ─────────────────

_THREAD_ORDER = (
    ("finishing_drive",          "Finishing drive",          False),
    ("pattern_vision",           "Pattern vision",           False),
    ("risk_stance",              "Risk stance",              False),
    ("emotional_steadiness",     "Emotional steadiness",     False),
    ("emotional_reach",          "Emotional reach",          False),
    ("self_treatment",           "Self-treatment",           False),
    ("trust_gradient",           "Trust gradient",           True),
    ("direct_speech",            "Direct speech",            True),
    ("fair_play",                "Fair play",                True),
    ("patience",                 "Patience with others",     True),
    ("forgiveness_depth",        "Forgiveness depth",        True),
    ("social_presence",          "Social presence",          True),
    ("vulnerability_visibility", "Vulnerability visibility", True),
    ("identity_coherence",       "Identity coherence",       True),
)
_THREAD_SITUATIONAL_KEYS = {k for k, _, s in _THREAD_ORDER if s}

# Dark-triad patterns — hidden behind the top-bar toggle
_DARK_TRIAD_PATTERN_KEYS = {
    "narcissistic_pattern",
    "machiavellian_pattern",
    "callousness_disinhibition",
}

# Foundation enum -> human-friendly label. Used for byline context tags
# and anywhere else we surface foundation values on the rendered page.
_FOUNDATION_LABELS = {
    # age_band
    "18-24": "18–24", "25-34": "25–34", "35-44": "35–44",
    "45-54": "45–54", "55-64": "55–64", "65+": "65+",
    # relationship_status
    "single":               "single",
    "dating":               "dating",
    "committed_partnership":"committed partnership",
    "married":              "married",
    "separated":            "separated",
    "divorced":             "divorced",
    "widowed":              "widowed",
    "complicated":          "complicated",
    # relationship_history
    "none":                 "no prior bonds",
    "short_casual":         "short casual bonds",
    "long_casual":          "long casual bonds",
    "one_long_bond":        "one prior long bond",
    "multiple_long_bonds":  "multiple prior long bonds",
    # primary_domain
    "technical_creative":   "technical-creative work",
    "creative_arts":        "creative-arts work",
    "analytic":             "analytic work",
    "interpersonal_service":"interpersonal-service work",
    "manual_trade":         "manual-trade work",
    "mixed":                "mixed work",
    "other":                "other work",
    # close_friend_count
    "0":                    "no close friends",
    "1-2":                  "1–2 close friends",
    "3-5":                  "3–5 close friends",
    "6-10":                 "6–10 close friends",
    "10+":                  "10+ close friends",
    # generic
    "prefer_not_to_say":    "—",
}


def foundation_byline(foundation: dict | None, fields: tuple[str, ...]) -> str:
    """Render a small `reflecting on: …` context tag for a section.

    `fields` is a tuple of foundation keys to surface, in order. Each value
    is mapped through `_FOUNDATION_LABELS` (falling back to the raw value
    if no label exists). Returns an empty string when foundation is missing
    or when none of the requested fields have usable values."""
    if not foundation or not isinstance(foundation, dict):
        return ""
    parts: list[str] = []
    for key in fields:
        val = foundation.get(key)
        if val is None:
            continue
        if isinstance(val, str):
            if not val.strip() or val == "prefer_not_to_say":
                continue
            parts.append(_FOUNDATION_LABELS.get(val, val.replace("_", " ")))
        elif isinstance(val, (int, float)):
            # Numeric sliders: emit "<key>: <value>" with light humanizing
            nice_key = key.replace("_", " ")
            parts.append(f"{nice_key} {int(val)}")
    if not parts:
        return ""
    body = " · ".join(esc(p) for p in parts)
    return (
        f'<div class="foundation-byline">'
        f'<span class="foundation-byline-label">Reflecting on</span>{body}'
        f'</div>'
    )


def pattern_bell_curve_svg(pct) -> str:
    """Normal distribution bell curve (0-100 percentile scale) with the
    subject's position marked. Calibrated for percentile readings — the
    midpoint (50) is the median, SD=15 gives sensible visual spread.

    Returns an SVG string. Used inside inferred_patterns panels."""
    try:
        pct = int(pct)
    except (TypeError, ValueError):
        pct = 50
    pct = max(0, min(100, pct))

    w       = 640
    h       = 180
    pad_l   = 24
    pad_r   = 24
    pad_t   = 14
    pad_b   = 34
    chart_w = w - pad_l - pad_r
    chart_h = h - pad_t - pad_b

    x_min, x_max = 0, 100
    mean, sd = 50, 15

    def x_to_px(x: float) -> float:
        return pad_l + (x - x_min) / (x_max - x_min) * chart_w

    def pdf(x: float) -> float:
        return math.exp(-0.5 * ((x - mean) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))

    samples = 120
    pdf_max = pdf(mean)
    pts: list[tuple[float, float]] = []
    for i in range(samples + 1):
        xv = x_min + (x_max - x_min) * i / samples
        yv = pdf(xv) / pdf_max
        pts.append((x_to_px(xv), pad_t + chart_h * (1 - yv)))

    d = f"M {pts[0][0]:.2f},{pad_t + chart_h:.2f}"
    for (px, py) in pts:
        d += f" L {px:.2f},{py:.2f}"
    d += f" L {pts[-1][0]:.2f},{pad_t + chart_h:.2f} Z"

    tick_els: list[str] = []
    for tv in (0, 25, 50, 75, 100):
        tx = x_to_px(tv)
        tick_els.append(
            f'<line x1="{tx:.2f}" y1="{pad_t + chart_h:.2f}" '
            f'x2="{tx:.2f}" y2="{pad_t + chart_h + 5:.2f}" '
            f'stroke="var(--rule)" stroke-width="0.6"/>'
        )
        tick_els.append(
            f'<text x="{tx:.2f}" y="{pad_t + chart_h + 18:.2f}" '
            f'text-anchor="middle" class="aiq-tick">{tv}</text>'
        )

    ux = x_to_px(pct)
    uy = pad_t + chart_h * (1 - pdf(pct) / pdf_max)
    marker = (
        f'<line x1="{ux:.2f}" y1="{pad_t:.2f}" x2="{ux:.2f}" y2="{pad_t + chart_h:.2f}" '
        f'stroke="var(--accent)" stroke-width="1.2" stroke-dasharray="2,3"/>'
        f'<circle cx="{ux:.2f}" cy="{uy:.2f}" r="5" fill="var(--accent)"/>'
        f'<circle cx="{ux:.2f}" cy="{uy:.2f}" r="10" fill="var(--accent)" opacity="0.22"/>'
        f'<text x="{ux:.2f}" y="{pad_t - 4:.2f}" text-anchor="middle" class="aiq-marker-label">'
        f'{pct}</text>'
    )

    return (
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="pattern-bell-svg" '
        f'role="img" aria-label="Pattern reading: percentile {pct}">'
        f'<path d="{d}" fill="var(--accent-soft-1)" stroke="var(--accent)" stroke-width="1.1"/>'
        f'{"".join(tick_els)}'
        f'{marker}'
        f'</svg>'
    )


_SHAPE_LABELS = {
    "split":       "Split — two distinct sides",
    "asymmetric":  "Asymmetric — context-dependent",
    "consistent":  "Consistent across contexts",
    "center":      "Near-centre on this axis",
}

# Plain-English pole labels per thread — shown at each end of the score bar so
# a 0-100 reads as "close to LOW_POLE" or "close to HIGH_POLE" without the
# reader having to decode the abstract thread name.
_THREAD_POLES = {
    "finishing_drive":          ("drifter",       "completer"),
    "pattern_vision":           ("literal",       "pattern-seer"),
    "risk_stance":              ("cautious",      "bold"),
    "emotional_steadiness":     ("volatile",      "steady"),
    "emotional_reach":          ("muted",         "wide-range"),
    "self_treatment":           ("self-harsh",    "self-kind"),
    "trust_gradient":           ("guarded",       "open"),
    "direct_speech":            ("diplomat",      "blunt"),
    "fair_play":                ("flexible",      "principled"),
    "patience":                 ("short-fused",   "patient"),
    "forgiveness_depth":        ("grudge-holder", "forgiving"),
    "social_presence":          ("withdrawn",     "present"),
    "vulnerability_visibility": ("opaque",        "open-book"),
    "identity_coherence":       ("shape-shifter", "stable-self"),
}


def threads_html(traits: dict | None, filter_mode: str | None = None) -> str:
    """Render a 2-column grid of thread cards with the new reads.{inner,outer,combined} schema.

    Each card carries all three read values as data attributes so the threads-view toggle
    (inner | outer | combined) can swap the displayed score + confidence via client-side JS
    without rebuilding the DOM. Situational threads also show a signature_shape badge and,
    when viewed in Combined mode, inner+outer sub-bars so the split is visible alongside
    the composite.

    `filter_mode`:
      - None         → all 14 threads
      - "situational"    → only the 8 situational threads
      - "non-situational" → only the 6 non-situational threads
    """
    if not traits or not isinstance(traits, dict):
        return ""
    threads = traits.get("threads") or []
    if not threads:
        return ""
    by_key = {t.get("key"): t for t in threads if isinstance(t, dict)}

    cards: list[str] = []
    for key, name, situational in _THREAD_ORDER:
        if filter_mode == "situational" and not situational:
            continue
        if filter_mode == "non-situational" and situational:
            continue
        t = by_key.get(key) or {}
        reads = t.get("reads") or {}
        inner_r    = reads.get("inner")    or {"score": 0, "confidence": "low", "confidence_pct": 0}
        outer_r    = reads.get("outer")    or {"score": 0, "confidence": "low", "confidence_pct": 0}
        combined_r = reads.get("combined") or {"score": 0, "confidence": "low", "confidence_pct": 0}

        # Clamp helper
        def _clamp(v):
            try:
                return max(0, min(100, int(v)))
            except (TypeError, ValueError):
                return 0

        inner_score    = _clamp(inner_r.get("score"))
        outer_score    = _clamp(outer_r.get("score"))
        combined_score = _clamp(combined_r.get("score"))
        inner_conf     = inner_r.get("confidence") or "low"
        outer_conf     = outer_r.get("confidence") or "low"
        combined_conf  = combined_r.get("confidence") or "low"
        inner_cp       = inner_r.get("confidence_pct") or 0
        outer_cp       = outer_r.get("confidence_pct") or 0
        combined_cp    = combined_r.get("confidence_pct") or 0

        body = t.get("body") or ""
        loads = t.get("loads") or []
        signature_shape = t.get("signature_shape")

        # Confidence pill default = combined; the data attrs + toggle swap the displayed values.
        pill = _confidence_pill(combined_conf, combined_cp, extra_cls="thread-confidence")

        loads_block = ""
        if loads and isinstance(loads, list):
            ids = "".join(
                f'<span class="thread-load-id">{esc(str(lid))}</span>'
                for lid in loads if lid
            )
            if ids:
                loads_block = (
                    f'<details class="thread-loads">'
                    f'<summary class="thread-loads-summary">view {len(loads)} contributing item{"s" if len(loads) != 1 else ""}</summary>'
                    f'<div class="thread-load-list">{ids}</div>'
                    f'</details>'
                )

        # Situational non-active-side readout (CSS hides the active side's row).
        # Both rows are emitted; the body[data-threads-view] attribute selects
        # which is visible, showing the opposing context to whatever the toggle
        # currently shows in the main bar.
        situational_block = ""
        if situational:
            i_dir, i_style, i_tip = _pivot_fill_style(inner_score, 0, 100, 50)
            o_dir, o_style, o_tip = _pivot_fill_style(outer_score, 0, 100, 50)
            situational_block = (
                f'<div class="thread-situational">'
                f'  <div class="thread-ctx-row thread-ctx-row-inner">'
                f'    <span class="thread-ctx-tag">inner</span>'
                f'    <span class="thread-score-bar">'
                f'      <span class="thread-score-mid" aria-hidden="true"></span>'
                f'      <span class="thread-score-fill thread-score-fill-{i_dir}" style="{i_style}"></span>'
                f'      <span class="score-tip score-tip-{i_dir} score-tip-compact" style="left:{i_tip:.2f}%;">'
                f'        <span class="score-tip-label">{inner_score}</span>'
                f'        <span class="score-tip-dot" aria-hidden="true"></span>'
                f'      </span>'
                f'    </span>'
                f'  </div>'
                f'  <div class="thread-ctx-row thread-ctx-row-outer">'
                f'    <span class="thread-ctx-tag">outer</span>'
                f'    <span class="thread-score-bar">'
                f'      <span class="thread-score-mid" aria-hidden="true"></span>'
                f'      <span class="thread-score-fill thread-score-fill-{o_dir}" style="{o_style}"></span>'
                f'      <span class="score-tip score-tip-{o_dir} score-tip-compact" style="left:{o_tip:.2f}%;">'
                f'        <span class="score-tip-label">{outer_score}</span>'
                f'        <span class="score-tip-dot" aria-hidden="true"></span>'
                f'      </span>'
                f'    </span>'
                f'  </div>'
                f'  <div class="thread-sit-caption">other context · flip the toggle to switch</div>'
                f'</div>'
            )

        shape_badge = ""
        if situational and signature_shape:
            shape_label = _SHAPE_LABELS.get(signature_shape, signature_shape)
            shape_badge = (
                f'<div class="thread-shape-wrap">'
                f'<span class="thread-shape thread-shape-{esc(signature_shape)}">{esc(shape_label)}</span>'
                f'</div>'
            )

        body_html = f'<p class="thread-body">{esc(body)}</p>' if body else ""

        # Data attributes carry all three reads so the toggle can swap displayed values
        data_attrs = (
            f'data-inner-score="{inner_score}" data-inner-conf="{esc(inner_conf)}" data-inner-cp="{inner_cp}"'
            f' data-outer-score="{outer_score}" data-outer-conf="{esc(outer_conf)}" data-outer-cp="{outer_cp}"'
            f' data-combined-score="{combined_score}" data-combined-conf="{esc(combined_conf)}" data-combined-cp="{combined_cp}"'
        )

        low_pole, high_pole = _THREAD_POLES.get(key, ("low", "high"))
        pole_row = (
            f'<div class="thread-poles">'
            f'  <span class="thread-pole thread-pole-low">{esc(low_pole)}</span>'
            f'  <span class="thread-pole thread-pole-high">{esc(high_pole)}</span>'
            f'</div>'
        )

        c_dir, c_style, c_tip = _pivot_fill_style(combined_score, 0, 100, 50)
        cards.append(
            f'<article class="thread-card" {data_attrs} data-situational="{"true" if situational else "false"}" data-direction="{c_dir}">'
            f'  <header class="thread-head">'
            f'    <h3 class="thread-name">{esc(name)}</h3>'
            f'    {pill}'
            f'  </header>'
            f'  {pole_row}'
            f'  <div class="thread-score-row">'
            f'    <span class="thread-score-bar">'
            f'      <span class="thread-score-mid" aria-hidden="true"></span>'
            f'      <span class="thread-score-fill thread-score-fill-{c_dir}" style="{c_style}"></span>'
            f'      <span class="score-tip score-tip-{c_dir}" style="left:{c_tip:.2f}%;">'
            f'        <span class="score-tip-label">{combined_score}</span>'
            f'        <span class="score-tip-dot" aria-hidden="true"></span>'
            f'      </span>'
            f'    </span>'
            f'  </div>'
            f'  {situational_block}'
            f'  {body_html}'
            f'  {loads_block}'
            f'  {shape_badge}'
            f'</article>'
        )
    return f'<div class="threads-grid">{"".join(cards)}</div>'


def _pattern_subfactor_row(sub: dict) -> str:
    """Render a single subfactor row inside an inferred_patterns panel."""
    if not isinstance(sub, dict):
        return ""
    name = sub.get("name", "")
    score = sub.get("score")
    try:
        score_int = max(0, min(100, int(score))) if score is not None else None
    except (TypeError, ValueError):
        score_int = None
    evidence = sub.get("evidence", "")
    if score_int is not None:
        psf_dir, psf_style, psf_tip = _pivot_fill_style(score_int, 0, 100, 50)
        bar_html = (
            f'<span class="pattern-sub-bar">'
            f'  <span class="pattern-sub-mid" aria-hidden="true"></span>'
            f'  <span class="pattern-sub-fill pattern-sub-fill-{psf_dir}" style="{psf_style}"></span>'
            f'  <span class="score-tip score-tip-{psf_dir} score-tip-compact" style="left:{psf_tip:.2f}%;">'
            f'    <span class="score-tip-label">{score_int}</span>'
            f'    <span class="score-tip-dot" aria-hidden="true"></span>'
            f'  </span>'
            f'</span>'
        )
    else:
        bar_html = ""
    ev_html = f'<p class="pattern-sub-ev">{esc(evidence)}</p>' if evidence else ""
    return (
        f'<div class="pattern-sub-row">'
        f'  <div class="pattern-sub-head">'
        f'    <span class="pattern-sub-name">{esc(name)}</span>'
        f'    {bar_html}'
        f'  </div>'
        f'  {ev_html}'
        f'</div>'
    )


def inferred_patterns_html(inferred: dict | None) -> str:
    """Render the §Patterns tab-strip: 10 chips + expandable panels.

    Radio-button/label CSS pattern for tab switching (no external JS). All 10
    patterns render equally visible — the user opted into raw readings.
    """
    if not inferred or not isinstance(inferred, dict):
        return ""
    patterns = inferred.get("patterns") or []
    if not patterns:
        return ""

    # Sort patterns by the `order` field so chip row reads "1, 2, 3…"
    try:
        patterns_sorted = sorted(
            (p for p in patterns if isinstance(p, dict)),
            key=lambda p: p.get("order") or 99,
        )
    except Exception:
        patterns_sorted = [p for p in patterns if isinstance(p, dict)]

    if not patterns_sorted:
        return ""

    # Build unique namespace so multiple instances coexist
    uid = f"pat{abs(hash(tuple(p.get('key','') for p in patterns_sorted))) % 99999}"

    radios: list[str] = []
    tabs: list[str] = []
    panels: list[str] = []

    for i, p in enumerate(patterns_sorted):
        key = p.get("key") or f"p{i}"
        name = p.get("name") or key
        score = p.get("score")
        conf = p.get("confidence")
        conf_pct = p.get("confidence_pct")
        interp = p.get("interpretation") or ""
        subfactors = p.get("subfactors") or []
        signal_sources = p.get("signal_sources") or []

        is_dark = key in _DARK_TRIAD_PATTERN_KEYS

        # Default-checked is the first non-dark-triad pattern
        default_checked = ""
        if not is_dark and not any("checked" in r for r in radios):
            default_checked = " checked"

        radio_id = f"{uid}-r{i}"
        radios.append(
            f'<input type="radio" name="{uid}" id="{radio_id}" class="pattern-radio"{default_checked}>'
        )

        # Chip / tab
        try:
            score_int = max(0, min(100, int(score))) if score is not None else None
        except (TypeError, ValueError):
            score_int = None
        conf_key = (conf or "moderate").strip().lower()
        if conf_key not in ("high", "moderate", "low"):
            conf_key = "moderate"
        score_text = f'<span class="pattern-tab-score">{score_int}</span>' if score_int is not None else ""
        tabs.append(
            f'<label for="{radio_id}" class="pattern-tab" data-conf="{conf_key}">'
            f'  <span class="pattern-dot pattern-dot-{conf_key}"></span>'
            f'  <span class="pattern-tab-name">{esc(name)}</span>'
            f'  {score_text}'
            f'</label>'
        )

        # Panel content
        bell_html = pattern_bell_curve_svg(score_int if score_int is not None else 50)
        conf_pill = _confidence_pill(conf, conf_pct)
        sources_html = ""
        if isinstance(signal_sources, list) and signal_sources:
            sources_html = (
                '<span class="pattern-sources">'
                + " ".join(
                    f'<span class="pattern-source-tag">{esc(str(s))}</span>'
                    for s in signal_sources if s
                )
                + "</span>"
            )
        subfactors_html = ""
        if isinstance(subfactors, list) and subfactors:
            rows = "".join(_pattern_subfactor_row(s) for s in subfactors)
            if rows:
                subfactors_html = (
                    f'<div class="pattern-subfactors">'
                    f'<div class="pattern-subfactors-head">Subfactor breakdown</div>'
                    f'{rows}'
                    f'</div>'
                )
        score_headline = ""
        if score_int is not None:
            score_headline = (
                f'<div class="pattern-score-head">'
                f'  <span class="pattern-score-num">{score_int}</span>'
                f'  <span class="pattern-score-lbl">percentile</span>'
                f'  {conf_pill}'
                f'  {sources_html}'
                f'</div>'
            )
        else:
            score_headline = f'<div class="pattern-score-head">{conf_pill}{sources_html}</div>'

        panels.append(
            f'<div class="pattern-panel" data-pattern="{esc(key)}">'
            f'  <h3 class="pattern-title">{esc(name)}</h3>'
            f'  {score_headline}'
            f'  <div class="pattern-bell">{bell_html}</div>'
            f'  {subfactors_html}'
            f'  <p class="pattern-interpretation">{esc(interp)}</p>'
            f'  {hypothesis_block(p.get("hypothesis"), variant="item")}'
            f'</div>'
        )

    # CSS sibling-selector rules to bind each radio to its panel.
    # Radios come first in the DOM; panels come right after (shared parent).
    # The :checked + [data-pattern-match] pair is wired via CSS selectors built
    # inline so we don't need a global stylesheet entry per profile.
    select_rules = "\n".join(
        f'#{uid}-r{i}:checked ~ .pattern-panels .pattern-panel:nth-child({i+1}){{display:block;}}'
        f'\n#{uid}-r{i}:checked ~ .pattern-tabs label[for="{uid}-r{i}"]{{background:var(--accent-soft-1);color:var(--accent);border-color:var(--accent);}}'
        for i in range(len(patterns_sorted))
    )
    style = f"<style>{select_rules}</style>"

    preface = (
        '<p class="patterns-preface">'
        'These are pattern readings inferred from trait and corpus signals, not diagnoses. '
        'Patterns are ordered by signal visibility; confidence labels gate interpretation.'
        '</p>'
    )

    return (
        f'<div class="patterns-wrap" data-patterns-uid="{uid}">'
        f'{preface}'
        f'{"".join(radios)}'
        f'<div class="pattern-tabs">{"".join(tabs)}</div>'
        f'<div class="pattern-panels">{"".join(panels)}</div>'
        f'{style}'
        f'</div>'
    )


def synthesis_html(synth: dict | None) -> str:
    """Render §Synthesis — integrative case-formulation. Three parts:
    lead (large pull-quote), paragraphs (body prose), through_line (italic close).
    Returns empty string when synth is absent or structurally empty.
    """
    if not synth or not isinstance(synth, dict):
        return ""
    lead = (synth.get("lead") or "").strip()
    paragraphs = synth.get("paragraphs") or []
    through_line = (synth.get("through_line") or "").strip()
    if not (lead or paragraphs or through_line):
        return ""
    parts: list[str] = []
    if lead:
        parts.append(f'<p class="synthesis-lead">{esc(lead)}</p>')
    if isinstance(paragraphs, list):
        body = "".join(
            f'<p class="synthesis-para">{esc(str(p).strip())}</p>'
            for p in paragraphs
            if isinstance(p, str) and p.strip()
        )
        if body:
            parts.append(f'<div class="synthesis-body">{body}</div>')
    if through_line:
        parts.append(f'<p class="synthesis-through-line"><span class="synthesis-through-line-label">Through-line</span>{esc(through_line)}</p>')
    return f'<div class="synthesis">{"".join(parts)}</div>'


def childhood_events_html(items: list | None) -> str:
    """Render §Backstory — 2-4 EVENT-LAYER readings of childhood occurrences.
    Mirrors life_context_html structure but the primary field is `event` (a
    direct event-layer label like "Parentification" or "Abusive caregiver")
    rather than a pattern-layer description. The card class `ce-card` uses the
    same styling as `lc-card` via shared `origin-conf-*` pill styles. Distinct
    from §Origins (pattern + developmental reading) and §Lived context (current
    circumstances). Returns empty string on falsy input."""
    if not items or not isinstance(items, list):
        return ""
    cards: list[str] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        event = (it.get("event") or "").strip()
        reading = (it.get("reading") or "").strip()
        if not event or not reading:
            continue
        conf = it.get("confidence")
        conf_pct = it.get("confidence_pct")
        conf_key = (conf or "low").strip().lower()
        if conf_key not in ("high", "moderate", "low"):
            conf_key = "low"
        pct_html = ""
        if isinstance(conf_pct, (int, float)):
            pct_html = f'<span class="origin-conf-pct"> · {int(conf_pct)}</span>'
        pill = (
            f'<span class="lc-confidence origin-conf origin-conf-{conf_key}">'
            f'conf · {esc(conf_key)}{pct_html}</span>'
        )
        signals = it.get("signal_sources") or []
        signals_html = ""
        if isinstance(signals, list) and signals:
            tags = "".join(
                f'<span class="lc-signal-tag">{esc(str(s))}</span>'
                for s in signals if s
            )
            if tags:
                signals_html = f'<div class="lc-signals">{tags}</div>'
        grounding = (it.get("grounding") or "").strip()
        grounding_html = ""
        if grounding:
            grounding_html = (
                f'<p class="lc-grounding"><span class="lc-grounding-label">Fit</span> {esc(grounding)}</p>'
            )
        cards.append(
            f'<article class="lc-card ce-card">'
            f'  <header class="lc-head">'
            f'    <h3 class="lc-context">{esc(event)}</h3>'
            f'    {pill}'
            f'  </header>'
            f'  <p class="lc-reading">{esc(reading)}</p>'
            f'  {signals_html}'
            f'  {grounding_html}'
            f'</article>'
        )
    if not cards:
        return ""
    return f'<div class="lc-grid ce-grid">{"".join(cards)}</div>'


def life_context_html(items: list | None) -> str:
    """Render §Lived Context — speculative readings of current life circumstances
    that might be shaping the profile. Each card carries a confidence pill because
    readings here are explicitly speculative. Returns empty string when list is
    falsy or empty, so the caller's section() emits nothing. Distinct from
    §Origins (developmental stabilization) — this is "what might be firing now."
    """
    if not items or not isinstance(items, list):
        return ""
    cards: list[str] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ctx = (it.get("context") or "").strip()
        reading = (it.get("reading") or "").strip()
        if not ctx or not reading:
            continue
        conf = it.get("confidence")
        conf_pct = it.get("confidence_pct")
        conf_key = (conf or "low").strip().lower()
        if conf_key not in ("high", "moderate", "low"):
            conf_key = "low"
        pct_html = ""
        if isinstance(conf_pct, (int, float)):
            pct_html = f'<span class="origin-conf-pct"> · {int(conf_pct)}</span>'
        pill = (
            f'<span class="lc-confidence origin-conf origin-conf-{conf_key}">'
            f'conf · {esc(conf_key)}{pct_html}</span>'
        )
        signals = it.get("signal_sources") or []
        signals_html = ""
        if isinstance(signals, list) and signals:
            tags = "".join(
                f'<span class="lc-signal-tag">{esc(str(s))}</span>'
                for s in signals if s
            )
            if tags:
                signals_html = f'<div class="lc-signals">{tags}</div>'
        grounding = (it.get("grounding") or "").strip()
        grounding_html = ""
        if grounding:
            grounding_html = (
                f'<p class="lc-grounding"><span class="lc-grounding-label">Fit</span> {esc(grounding)}</p>'
            )
        cards.append(
            f'<article class="lc-card">'
            f'  <header class="lc-head">'
            f'    <h3 class="lc-context">{esc(ctx)}</h3>'
            f'    {pill}'
            f'  </header>'
            f'  <p class="lc-reading">{esc(reading)}</p>'
            f'  {signals_html}'
            f'  {grounding_html}'
            f'</article>'
        )
    if not cards:
        return ""
    return f'<div class="lc-grid">{"".join(cards)}</div>'


def conjecture_html(items: list | None) -> str:
    """Render §Conjecture — 3-5 BOLD speculation cards. Distinct from every other
    speculation zone: Origins / Backstory / Weather / Life context / Synthesis all
    require convergent evidence. Conjecture is the far-fetched-but-worth-stating
    register. Visual styling is deliberately distinct (dashed border + "speculation
    zone" label) so the reader knows the evidence bar has dropped.

    Item shape: {claim, reasoning, confidence (low|moderate — high banned),
    confidence_pct (15-55), signal_sources[], falsifier}. Falsifier is rendered
    as a muted "If wrong:" footer block — accountability without safety.
    """
    if not items or not isinstance(items, list):
        return ""
    cards: list[str] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        claim = (it.get("claim") or "").strip()
        reasoning = (it.get("reasoning") or "").strip()
        if not claim or not reasoning:
            continue
        conf = it.get("confidence")
        conf_pct = it.get("confidence_pct")
        conf_key = (conf or "low").strip().lower()
        if conf_key not in ("moderate", "low"):
            # High is banned for conjecture; any non-low/moderate falls back to low.
            conf_key = "low"
        pct_html = ""
        if isinstance(conf_pct, (int, float)):
            pct_html = f'<span class="origin-conf-pct"> · {int(conf_pct)}</span>'
        pill = (
            f'<span class="conj-confidence origin-conf origin-conf-{conf_key}">'
            f'conf · {esc(conf_key)}{pct_html}</span>'
        )
        signals = it.get("signal_sources") or []
        signals_html = ""
        if isinstance(signals, list) and signals:
            tags = "".join(
                f'<span class="lc-signal-tag">{esc(str(s))}</span>'
                for s in signals if s
            )
            if tags:
                signals_html = f'<div class="lc-signals conj-signals">{tags}</div>'
        falsifier = (it.get("falsifier") or "").strip()
        falsifier_html = ""
        if falsifier:
            falsifier_html = (
                f'<p class="conj-falsifier">'
                f'<span class="conj-falsifier-label">If wrong</span> {esc(falsifier)}'
                f'</p>'
            )
        cards.append(
            f'<article class="conj-card">'
            f'  <header class="conj-head">'
            f'    <h3 class="conj-claim">{esc(claim)}</h3>'
            f'    {pill}'
            f'  </header>'
            f'  <p class="conj-reasoning">{esc(reasoning)}</p>'
            f'  {signals_html}'
            f'  {falsifier_html}'
            f'</article>'
        )
    if not cards:
        return ""
    return (
        f'<div class="conj-zone">'
        f'<div class="conj-zone-label">Speculation zone · evidence bar dropped</div>'
        f'<div class="conj-grid">{"".join(cards)}</div>'
        f'</div>'
    )


def weather_html(weather: list | None) -> str:
    """Render §Weather — 2-4 prose cards describing recurrent inner states."""
    if not weather or not isinstance(weather, list):
        return ""
    cards: list[str] = []
    for w in weather:
        if not isinstance(w, dict):
            continue
        state = w.get("state") or ""
        desc = w.get("description") or ""
        fam = w.get("familiarity")
        fam_pct = w.get("familiarity_pct")
        fam_key = (fam or "moderate").strip().lower()
        if fam_key not in ("high", "moderate", "low"):
            fam_key = "moderate"
        fam_title = ""
        if isinstance(fam_pct, (int, float)):
            fam_title = f' title="{int(fam_pct)}/100"'
        fam_label = {"high": "high familiarity", "moderate": "moderate familiarity", "low": "low familiarity"}[fam_key]
        pill = (
            f'<span class="weather-familiarity origin-conf origin-conf-{fam_key}"{fam_title}>'
            f'{esc(fam_label)}</span>'
        )
        cards.append(
            f'<article class="weather-card">'
            f'  <header class="weather-head">'
            f'    <h3 class="weather-state">{esc(state)}</h3>'
            f'    {pill}'
            f'  </header>'
            f'  <p class="weather-description">{esc(desc)}</p>'
            f'</article>'
        )
    if not cards:
        return ""
    return f'<div class="weather-grid">{"".join(cards)}</div>'


def _pct_suffix(p: int) -> str:
    if 10 <= p % 100 <= 20:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(p % 10, "th")


def _format_percentile(pct) -> str:
    """Decimal precision scaled to rarity.

    < 5 or 95-99 → 1dp; 99-99.9 → 2dp; 99.9-99.99 → 3dp; beyond → 4dp;
    otherwise integer. Lets extreme tail positions (99.992th) display honestly.
    """
    try:
        p = float(pct)
    except (TypeError, ValueError):
        return "—"
    p = max(0.0001, min(99.9999, p))
    if p >= 99.999:
        return f"{p:.4f}"
    if p >= 99.99:
        return f"{p:.3f}"
    if p >= 99.9:
        return f"{p:.2f}"
    if p >= 95 or p <= 5:
        return f"{p:.1f}"
    return str(int(round(p)))


def _ordinal_suffix_str(pct_str: str) -> str:
    """For the formatted percentile string, return the ordinal suffix. Decimals default to 'th'."""
    if "." in pct_str:
        return "th"
    try:
        n = int(pct_str)
    except ValueError:
        return "th"
    return _pct_suffix(n)


def _pss_position_band(z: float) -> str:
    if z >=  1.5: return "very-high"
    if z >=  0.5: return "high"
    if z >  -0.5: return "moderate"
    if z >  -1.5: return "low"
    return "very-low"


def _pss_position_label(b: str) -> str:
    return {"very-high": "very high", "high": "high", "moderate": "moderate", "low": "low", "very-low": "very low"}[b]


def _pss_tail_tag(pct_pos: float) -> str | None:
    if pct_pos >= 99 or pct_pos <= 1:  return "top 1%"
    if pct_pos >= 95 or pct_pos <= 5:  return "top 5%"
    return None


def _pss_block_html(block: dict, mode: str, full_pss: dict | None = None) -> str:
    """Render one PSS block (inner / outer / combined). Per-row display uses
    bell-curve extremity (how rare the position is) instead of raw deviation.
    When full_pss is supplied and mode is combined, situational threads render
    inner+outer mini-bars beneath the combined bar to mirror the thread cards."""
    if not isinstance(block, dict):
        return ""
    score = int(block.get("score", 100))
    percentile = int(block.get("percentile", 50))
    band = block.get("band", "average") or "average"
    narrative = esc(block.get("narrative", "")) if block.get("narrative") else ""
    is_combined = mode == "combined"

    band_label = {
        "center-clustered": "Center-clustered",
        "average":          "Average distinctiveness",
        "defined":          "Defined profile",
        "strong":           "Strong signature",
        "very-strong":      "Very strong signature",
    }.get(band, band)

    head = (
        f'<div class="aiq-head">'
        f'  <div class="aiq-head-score">'
        f'    <div class="aiq-score-num">{score}</div>'
        f'    <div class="aiq-score-label">Personality Signature Strength · {esc(mode)}</div>'
        f'  </div>'
        f'  <div class="aiq-head-pct">'
        f'    <div class="aiq-pct-num">{_format_percentile(percentile)}<span class="aiq-pct-suffix">{_ordinal_suffix_str(_format_percentile(percentile))}</span></div>'
        f'    <div class="aiq-pct-label">percentile · {esc(band_label)}</div>'
        f'  </div>'
        f'</div>'
    )

    bell = aiq_bell_curve_svg(score, percentile)

    narrative_block = ""
    if narrative:
        narrative_block += f'<p class="aiq-narrative">{narrative}</p>'

    mean_ext = block.get("mean_extremity")
    if isinstance(mean_ext, (int, float)):
        if is_combined and isinstance(block.get("gap_extremity_mean"), (int, float)):
            mean_line = f'mean extremity {mean_ext} + {block.get("gap_extremity_mean")} gap-rarity (×0.4)'
        else:
            mean_line = f'mean extremity {mean_ext}'
        narrative_block += (
            f'<p class="aiq-baseline"><span class="aiq-baseline-tag">Composite</span> {mean_line}.</p>'
        )

    # Per-thread rows — sort by absolute z-score (most distinctive first).
    per_thread = block.get("per_thread") or []
    # Build inner/outer lookups so combined-mode situational rows can render
    # sub-bars mirroring the thread-card combined layout.
    inner_by_key: dict = {}
    outer_by_key: dict = {}
    if is_combined and isinstance(full_pss, dict):
        inner_by_key = {p.get("key"): p for p in ((full_pss.get("inner") or {}).get("per_thread") or []) if isinstance(p, dict)}
        outer_by_key = {p.get("key"): p for p in ((full_pss.get("outer") or {}).get("per_thread") or []) if isinstance(p, dict)}
    if per_thread:
        sorted_pt = sorted(per_thread, key=lambda x: -abs(x.get("z_score") or 0))
        rows = []
        for pt in sorted_pt:
            name = esc(pt.get("name", ""))
            score_val = round(pt.get("score") or 50)
            z = pt.get("z_score") or 0
            pos_band = pt.get("position_band") or _pss_position_band(z)
            pos_lbl = _pss_position_label(pos_band)
            pct_pos = pt.get("percentile_pos") if pt.get("percentile_pos") is not None else 50
            pct_str = _format_percentile(pct_pos)
            # Bidirectional bar — fill from midline outward.
            direction = "high" if score_val >= 50 else "low"
            fill_left  = score_val if score_val < 50 else 50
            fill_width = (50 - score_val) if score_val < 50 else (score_val - 50)
            tags = []
            tail = _pss_tail_tag(pct_pos)
            if tail:
                tags.append(f'<span class="pss-row-tail">{tail}</span>')
            shape = pt.get("signature_shape") if is_combined else None
            if shape and shape != "center":
                tags.append(f'<span class="pss-row-shape thread-shape-{esc(shape)}">{esc(shape)}</span>')
            gap_ext = pt.get("gap_extremity")
            if is_combined and pt.get("gap") is not None and isinstance(gap_ext, (int, float)) and gap_ext >= 50:
                tags.append(f'<span class="pss-row-gap">gap·{round(pt.get("gap") or 0)}</span>')
            tags_html = (
                f'<span class="pss-row-tags">{"".join(tags)}</span>' if tags else ""
            )
            # Situational sub-bars — combined mode only. `signature_shape` is set
            # on situational threads (null on non-situational) so it's a reliable
            # marker without threading the _THREAD_ORDER list through.
            sub_html = ""
            key = pt.get("key")
            if is_combined and shape and key in inner_by_key and key in outer_by_key:
                in_s = round(inner_by_key[key].get("score") or 50)
                out_s = round(outer_by_key[key].get("score") or 50)
                def _sub_fill(s: int) -> tuple[int, int, str]:
                    d = "high" if s >= 50 else "low"
                    return (s if s < 50 else 50, (50 - s) if s < 50 else (s - 50), d)
                il, iw, idir = _sub_fill(in_s)
                ol, ow, odir = _sub_fill(out_s)
                sub_html = (
                    f'<div class="pss-row-sub">'
                    f'  <div class="pss-row-sub-ctx">'
                    f'    <span class="pss-row-sub-tag">inner</span>'
                    f'    <div class="pss-row-bar pss-row-bar-sub">'
                    f'      <span class="pss-row-axis"></span>'
                    f'      <span class="pss-row-fill pss-row-fill-{idir}" style="left:{il}%; width:{iw}%"></span>'
                    f'    </div>'
                    f'    <span class="pss-row-sub-val">{in_s}</span>'
                    f'  </div>'
                    f'  <div class="pss-row-sub-ctx">'
                    f'    <span class="pss-row-sub-tag">outer</span>'
                    f'    <div class="pss-row-bar pss-row-bar-sub">'
                    f'      <span class="pss-row-axis"></span>'
                    f'      <span class="pss-row-fill pss-row-fill-{odir}" style="left:{ol}%; width:{ow}%"></span>'
                    f'    </div>'
                    f'    <span class="pss-row-sub-val">{out_s}</span>'
                    f'  </div>'
                    f'</div>'
                )
            rows.append(
                f'<div class="pss-row{" pss-row-situational" if sub_html else ""}">'
                f'  <span class="pss-row-name">{name}</span>'
                f'  <div class="pss-row-bar">'
                f'    <span class="pss-row-axis"></span>'
                f'    <span class="pss-row-fill pss-row-fill-{direction}" style="left:{fill_left}%; width:{fill_width}%"></span>'
                f'  </div>'
                f'  <span class="pss-row-score">{score_val}</span>'
                f'  <span class="pss-row-pill pss-row-pill-{pos_band}">{pos_lbl} · {pct_str}{_ordinal_suffix_str(pct_str)}</span>'
                f'  {sub_html}'
                f'  {tags_html}'
                f'</div>'
            )
        caption = (
            "Each thread is calibrated against its own bell curve. The bar fills from the midline "
            "toward your score; the pill says where you sit on a 5-band scale plus your percentile "
            "against the thread's prior. The composite is a directionally-weighted mean — extreme-"
            "on-rare-direction threads (e.g. very high steadiness) carry more weight than extreme-"
            "on-common-direction ones — plus the gap-rarity boost for situational splits."
            if is_combined else
            "Each thread is calibrated against its own bell curve. The bar fills from the midline "
            "toward your score; the pill says where you sit on a 5-band scale plus your percentile "
            "against the thread's prior. Top-tail tag shows when you're in the extreme 5% or 1%."
        )
        narrative_block += (
            f'<div class="pss-dev-caption">{caption}</div>'
            f'<div class="pss-dev-grid">{"".join(rows)}</div>'
        )

    return (
        f'<div class="aiq-wrap pss-block" data-pss-mode="{esc(mode)}">'
        f'  {head}'
        f'  <div class="aiq-bell">{bell}</div>'
        f'  {narrative_block}'
        f'</div>'
    )


def pss_section_html(pss: dict | None, threads: list | None) -> str:
    """§Profile Strength — three parallel blocks (inner/outer/combined). Threads-view toggle
    on the page swaps which block is visible via CSS. Baseline definition rendered once below."""
    if not pss or not isinstance(pss, dict):
        return ""
    baseline = esc(pss.get("baseline_definition", ""))
    blocks = "".join(
        _pss_block_html(pss.get(mode) or {}, mode, full_pss=pss)
        for mode in ("inner", "outer", "combined")
    )
    baseline_html = (
        f'<p class="aiq-baseline"><span class="aiq-baseline-tag">Baseline</span> {baseline}</p>'
        if baseline else ""
    )
    return f'{blocks}{baseline_html}'


_ERI_SUBFACTOR_ORDER = (
    ("self_awareness",         "Self-awareness",         "How readable you are to yourself — self-concept stability, ability to see your own patterns, kindness to yourself under failure."),
    ("emotional_attunement",   "Emotional attunement",   "Capacity to register others' emotional signal — depth of felt experience + warmth calibration toward close others."),
    ("relational_navigation",  "Relational navigation",  "Handling friction, pace differences, and being wronged — delivery balance, patience, forgiveness."),
    ("self_regulation",        "Self-regulation",        "Holding steady under pressure; metabolising failure kindly rather than as self-attack."),
)


def eri_section_html(eri: dict | None) -> str:
    """§Emotional-Relational Index — ERI composite bell curve + 4 sub-factor bars."""
    if not eri or not isinstance(eri, dict):
        return ""
    score = int(eri.get("score", 100))
    percentile = int(eri.get("percentile", 50))
    confidence = eri.get("confidence", "moderate") or "moderate"
    conf_pct = eri.get("confidence_pct")
    caveats = esc(eri.get("caveats", ""))
    baseline = esc(eri.get("baseline_definition", ""))
    narrative = esc(eri.get("narrative", "")) if eri.get("narrative") else ""

    head = (
        f'<div class="aiq-head">'
        f'  <div class="aiq-head-score">'
        f'    <div class="aiq-score-num">{score}</div>'
        f'    <div class="aiq-score-label">Emotional-Relational Index <span class="eri-self-tag">self-reported</span></div>'
        f'  </div>'
        f'  <div class="aiq-head-pct">'
        f'    <div class="aiq-pct-num">{_format_percentile(percentile)}<span class="aiq-pct-suffix">{_ordinal_suffix_str(_format_percentile(percentile))}</span></div>'
        f'    <div class="aiq-pct-label">percentile · confidence {esc(confidence)}'
        + (f' · {int(conf_pct)}/100' if isinstance(conf_pct, (int, float)) else "") + '</div>'
        f'  </div>'
        f'</div>'
    )

    bell = aiq_bell_curve_svg(score, percentile)

    narrative_block = ""
    if narrative:
        narrative_block += f'<p class="aiq-narrative">{narrative}</p>'
    if baseline:
        narrative_block += f'<p class="aiq-baseline"><span class="aiq-baseline-tag">Baseline</span> {baseline}</p>'
    if caveats:
        narrative_block += f'<p class="aiq-baseline eri-caveat"><span class="aiq-baseline-tag">Honesty note</span> {caveats}</p>'

    # Composition block — each sub-factor with direct vs derived split bars visible
    subs = eri.get("sub_factors") or {}
    sf_rows = []
    for key, label, desc in _ERI_SUBFACTOR_ORDER:
        sf = subs.get(key) or {}
        s_val = int(sf.get("score", 50))
        direct = sf.get("direct_score")
        derived = sf.get("derived_score")
        has_direct = isinstance(direct, (int, float))
        has_derived = isinstance(derived, (int, float))
        gap = abs(int(direct) - int(derived)) if (has_direct and has_derived) else 0
        flag_cls = " eri-sf-flag" if gap >= 20 else ""
        sf_narr = esc(sf.get("narrative", "")) if sf.get("narrative") else ""

        if has_direct:
            d_dir, d_style, d_tip = _pivot_fill_style(int(direct), 0, 100, 50)
            direct_bar = (
                f'<div class="eri-split-row">'
                f'  <span class="eri-split-tag">direct · §05 items</span>'
                f'  <div class="eri-split-bar">'
                f'    <span class="eri-split-mid" aria-hidden="true"></span>'
                f'    <span class="eri-split-fill eri-split-fill-direct eri-split-fill-{d_dir}" style="{d_style}"></span>'
                f'    <span class="score-tip score-tip-{d_dir} score-tip-compact" style="left:{d_tip:.2f}%;">'
                f'      <span class="score-tip-label">{int(direct)}</span>'
                f'      <span class="score-tip-dot" aria-hidden="true"></span>'
                f'    </span>'
                f'  </div>'
                f'</div>'
            )
        else:
            direct_bar = ""
        if has_derived:
            dv_dir, dv_style, dv_tip = _pivot_fill_style(int(derived), 0, 100, 50)
            derived_bar = (
                f'<div class="eri-split-row">'
                f'  <span class="eri-split-tag">derived · thread signal</span>'
                f'  <div class="eri-split-bar">'
                f'    <span class="eri-split-mid" aria-hidden="true"></span>'
                f'    <span class="eri-split-fill eri-split-fill-derived eri-split-fill-{dv_dir}" style="{dv_style}"></span>'
                f'    <span class="score-tip score-tip-{dv_dir} score-tip-compact" style="left:{dv_tip:.2f}%;">'
                f'      <span class="score-tip-label">{int(derived)}</span>'
                f'      <span class="score-tip-dot" aria-hidden="true"></span>'
                f'    </span>'
                f'  </div>'
                f'</div>'
            )
        else:
            derived_bar = ""
        calibration_note = ""
        if gap >= 20 and has_direct and has_derived:
            direction = "above" if int(direct) > int(derived) else "below"
            calibration_note = (
                f'<p class="eri-sf-calibration">'
                f'Direct vs derived diverge by <strong>{gap}</strong> points — '
                f'calibration gap worth reading as Dunning-Kruger territory: '
                f'self-report {direction} thread-level signal.</p>'
            )

        sf_rows.append(
            f'<div class="eri-sf-block{flag_cls}">'
            f'  <div class="eri-sf-block-head">'
            f'    <h3 class="eri-sf-block-name">{esc(label)}</h3>'
            f'    <div class="eri-sf-block-composite">'
            f'      <span class="eri-sf-block-num">{s_val}</span>'
            f'      <span class="eri-sf-block-denom">blended · 60% direct + 40% derived</span>'
            f'    </div>'
            f'  </div>'
            f'  <p class="eri-sf-block-desc">{esc(desc)}</p>'
            f'  <div class="eri-split">{direct_bar}{derived_bar}</div>'
            f'  {calibration_note}'
            + (f'  <p class="eri-sf-narr">{sf_narr}</p>' if sf_narr else '')
            + f'</div>'
        )
    narrative_block += f'<div class="eri-composition">{"".join(sf_rows)}</div>'

    return (
        f'<div class="aiq-wrap">'
        f'  {head}'
        f'  <div class="aiq-bell">{bell}</div>'
        f'  {narrative_block}'
        f'</div>'
    )


def inferred_patterns_summary_html(inferred: dict | None, n: int = 4) -> str:
    """Condensed view for the Combined tab — top `n` non-dark-triad patterns
    with score + confidence pill + link back to the full tab-strip in the
    Reflected-Self panel."""
    if not inferred or not isinstance(inferred, dict):
        return ""
    patterns = inferred.get("patterns") or []
    if not patterns:
        return ""
    non_dark = [
        p for p in patterns
        if isinstance(p, dict) and p.get("key") not in _DARK_TRIAD_PATTERN_KEYS
    ]
    # Sort by score descending
    try:
        ranked = sorted(
            non_dark, key=lambda p: int(p.get("score") or 0), reverse=True
        )
    except Exception:
        ranked = non_dark
    top = ranked[:n]
    if not top:
        return ""
    cards: list[str] = []
    for p in top:
        name = p.get("name") or p.get("key", "")
        score = p.get("score")
        try:
            score_int = max(0, min(100, int(score))) if score is not None else None
        except (TypeError, ValueError):
            score_int = None
        score_text = f'<span class="ips-score">{score_int}</span>' if score_int is not None else ""
        pill = _confidence_pill(p.get("confidence"), p.get("confidence_pct"))
        cards.append(
            f'<div class="ips-card">'
            f'  <div class="ips-name">{esc(name)}</div>'
            f'  <div class="ips-meta">{score_text}{pill}</div>'
            f'</div>'
        )
    return (
        f'<div class="ips-grid">{"".join(cards)}</div>'
        f'<p class="caption ips-caption">Top non-dark-triad pattern readings by score. '
        f'Full tab-strip with bell curves and interpretations lives in the Reflected-Self panel.</p>'
    )


def attachment_quadrant_svg(anxiety: int, avoidance: int, style: str) -> str:
    """2D anxiety × avoidance plot with the 4 named quadrants and the subject's position."""
    w = 480
    pad = 58
    chart = w - pad * 2
    anxiety   = max(0, min(100, int(anxiety)))
    avoidance = max(0, min(100, int(avoidance)))
    # x = avoidance, y = anxiety (inverted so high anxiety appears at top)
    cx = pad + chart * avoidance / 100
    cy = pad + chart * (100 - anxiety) / 100

    quad_labels = [
        # (x_frac, y_frac, label) — positioned in corners
        (0.25, 0.22, "Preoccupied"),
        (0.75, 0.22, "Fearful"),
        (0.25, 0.82, "Secure"),
        (0.75, 0.82, "Dismissive"),
    ]
    qlabel_els = []
    for fx, fy, lbl in quad_labels:
        qlabel_els.append(
            f'<text x="{pad + chart*fx:.1f}" y="{pad + chart*fy:.1f}" '
            f'text-anchor="middle" class="attach-qlabel">{lbl}</text>'
        )

    # Axis labels
    axis_labels = (
        f'<text x="{w/2:.1f}" y="{w - 14:.1f}" text-anchor="middle" class="attach-axis">Avoidance →</text>'
        f'<text x="16" y="{w/2:.1f}" text-anchor="middle" transform="rotate(-90,16,{w/2:.1f})" class="attach-axis">Anxiety →</text>'
    )

    return (
        f'<svg viewBox="0 0 {w} {w}" xmlns="http://www.w3.org/2000/svg" class="attach-quadrant" '
        f'role="img" aria-label="Attachment quadrant: {html.escape(style)}, anxiety {anxiety}, avoidance {avoidance}">'
        f'<rect x="{pad}" y="{pad}" width="{chart}" height="{chart}" fill="var(--rule-faint)" opacity="0.35" rx="4"/>'
        # Quadrant lines at 50/50
        f'<line x1="{pad + chart/2:.1f}" y1="{pad}" x2="{pad + chart/2:.1f}" y2="{pad + chart}" stroke="var(--rule)" stroke-width="0.8" stroke-dasharray="3,3"/>'
        f'<line x1="{pad}" y1="{pad + chart/2:.1f}" x2="{pad + chart}" y2="{pad + chart/2:.1f}" stroke="var(--rule)" stroke-width="0.8" stroke-dasharray="3,3"/>'
        # Quadrant labels
        f'{"".join(qlabel_els)}'
        # Position marker
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="var(--accent)" opacity="0.25"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="var(--accent)"/>'
        # Axis labels
        f'{axis_labels}'
        f'</svg>'
    )


_ATTACHMENT_STYLE_LABEL = {
    "secure":               "Secure",
    "preoccupied-anxious":  "Preoccupied / Anxious",
    "dismissive-avoidant":  "Dismissive-Avoidant",
    "fearful":              "Fearful-Avoidant",
}


# ── Cross-thread pattern rules — rule-based signature combinations ────────
# Each tuple: (pattern_name, lambda scoring dict → bool, description).
# Evaluated against each thread's combined.score. When both (or all) conditions
# fire, the pattern surfaces as a named card in §Cross-thread patterns.
_CROSS_THREAD_RULES = [
    ("Feels deeply, doesn't show it",      lambda t: t.get("emotional_reach", 50) >= 65 and t.get("vulnerability_visibility", 50) <= 35,
        "Wide emotional range paired with low vulnerability visibility. The inner register is rich; the outward-facing signal flattens it."),
    ("Sees the pattern, doesn't ship",     lambda t: t.get("pattern_vision", 50) >= 65 and t.get("finishing_drive", 50) <= 35,
        "High pattern recognition paired with weak finishing. The insights arrive; the artifact gets abandoned before it lands."),
    ("Sharp tongue, thin patience",        lambda t: t.get("direct_speech", 50) >= 65 and t.get("patience", 50) <= 35,
        "Says the hard thing straight and fast; doesn't wait through other people's slower processing. Read as honest by some, abrasive by others."),
    ("Diplomat under volatility",          lambda t: t.get("direct_speech", 50) <= 35 and t.get("emotional_steadiness", 50) <= 40,
        "Pre-filters what gets said AND rides internal weather that could break through. The diplomacy is effortful, not trait-level calm."),
    ("Bold and volatile",                  lambda t: t.get("risk_stance", 50) >= 65 and t.get("emotional_steadiness", 50) <= 35,
        "Takes hard-to-reverse swings AND gets shaken by pressure. The combustion isn't a flaw — it's where the bold moves come from."),
    ("Grinding with a cruel narrator",     lambda t: t.get("finishing_drive", 50) >= 65 and t.get("self_treatment", 50) <= 35,
        "Finishes what they start; the internal voice during the finishing is contemptuous, not supportive. Outputs land; cost is paid in self-talk."),
    ("Closed circle, open in it",          lambda t: t.get("trust_gradient", 50) >= 65 and t.get("vulnerability_visibility", 50) >= 65,
        "High trust opens the inner gate fast AND lets people see what's actually going on once inside. Two layers of access in one profile."),
    ("Guarded with strangers, present inside", lambda t: t.get("social_presence", 50) <= 40 and t.get("trust_gradient", 50) >= 60,
        "Outer-facing presence is reserved; inner-circle presence is full. The version of you strangers meet isn't the same version your people know."),
    ("Rule-bender, short memory for wrongs", lambda t: t.get("fair_play", 50) <= 35 and t.get("forgiveness_depth", 50) >= 65,
        "Flexible with systems AND forgives fast when wronged. Operates on case-by-case ethics; doesn't hold grudges long enough for them to calcify."),
    ("Principled and unforgiving",         lambda t: t.get("fair_play", 50) >= 65 and t.get("forgiveness_depth", 50) <= 35,
        "Strict adherence to fairness paired with slow forgiveness. When someone breaks a rule, the bond doesn't mend quickly — the rule was load-bearing."),
    ("Stable identity, shape-shifter surface", lambda t: t.get("identity_coherence", 50) >= 65 and t.get("social_presence", 50) <= 40,
        "Strong internal self-concept paired with an adaptive outer presentation. The shapeshifting is masking, not fragmenting — the inside stays intact."),
    ("Wide-range feeler, kind to self",    lambda t: t.get("emotional_reach", 50) >= 65 and t.get("self_treatment", 50) >= 60,
        "Big emotional bandwidth AND the internal resources to hold it without self-attack. The range doesn't become a liability."),
    ("Self-harsh, identity-diffused",      lambda t: t.get("self_treatment", 50) <= 35 and t.get("identity_coherence", 50) <= 40,
        "Internal voice runs cruel AND sense of self moves with context. The self-harshness may partly come from not having a stable self to defend."),
    ("Risk-taker with pattern discipline", lambda t: t.get("risk_stance", 50) >= 60 and t.get("pattern_vision", 50) >= 65 and t.get("finishing_drive", 50) >= 55,
        "Three-way combination: bold moves, strong pattern sense, and enough finishing drive to land what they start. A rare architecture."),
]


def render_cross_thread_patterns(threads: list[dict] | None) -> str:
    """§Cross-thread patterns — rule-based signature combinations that fire on the
    subject's thread scores. Surfaces the INTERNAL LOGIC of the signature (how
    threads interact with each other), not the threads in isolation."""
    if not threads:
        return ""
    tmap = {}
    for t in threads:
        if not isinstance(t, dict):
            continue
        key = t.get("key")
        score = ((t.get("reads") or {}).get("combined") or {}).get("score", 50)
        if key:
            tmap[key] = score
    if not tmap:
        return ""
    matches = [r for r in _CROSS_THREAD_RULES if r[1](tmap)]
    if not matches:
        return ""
    cards = "".join(
        f'<div class="cross-card">'
        f'  <h3 class="cross-name">{esc(name)}</h3>'
        f'  <p class="cross-desc">{esc(desc)}</p>'
        f'</div>'
        for name, _check, desc in matches
    )
    return (
        f'<p class="caption cross-preface">Not every thread matters alone — most of what distinguishes '
        f'a profile is how threads STACK. The combinations below fired on your scores. They are '
        f'observational, not clinical: your signature contains these patterns, which doesn\'t mean '
        f'you\'re defined by them.</p>'
        f'<div class="cross-grid">{cards}</div>'
    )


def render_mbti_confidence_trace(mt: dict, threads: list[dict]) -> str:
    """Compact 4-axis visualization of each MBTI letter's distance from midline.
    Min-axis highlighted (that's what caps the overall confidence)."""
    if not mt or not threads:
        return ""
    by_key = {}
    for t in threads:
        if isinstance(t, dict) and t.get("key"):
            by_key[t["key"]] = t

    def _read_score(key, ctx="combined"):
        return ((by_key.get(key) or {}).get("reads") or {}).get(ctx, {}).get("score", 50)

    sp = _read_score("social_presence", "outer") or _read_score("social_presence", "combined")
    pv = _read_score("pattern_vision",  "combined")
    er = _read_score("emotional_reach", "combined")
    ds = _read_score("direct_speech",   "outer") or _read_score("direct_speech", "combined")
    fd = _read_score("finishing_drive", "combined")
    tf = 0.5 * er + 0.5 * (100 - ds)

    axes = [
        ("E/I", "E" if sp >= 50 else "I", sp, "Social presence · outer · aggregate"),
        ("S/N", "N" if pv >= 50 else "S", pv, "Pattern vision · combined"),
        ("T/F", "F" if tf >= 50 else "T", tf, "Emotional reach + Direct speech · outer · aggregate"),
        ("J/P", "J" if fd >= 50 else "P", fd, "Finishing drive · combined"),
    ]
    with_dist = [(a, l, s, src, abs(s - 50)) for a, l, s, src in axes]
    min_dist = min(row[4] for row in with_dist)

    def _strength(d):
        if d >= 25: return "strong"
        if d >= 15: return "clear"
        if d >= 8:  return "mild"
        return "near-midpoint"

    rows = []
    for axis, letter, score, src, dist in with_dist:
        is_min = abs(dist - min_dist) < 0.5
        bar_pct = min(100, (dist / 50) * 100)
        rows.append(
            f'<div class="mbti-trace-row{" mbti-trace-min" if is_min else ""}">'
            f'  <span class="mbti-trace-axis">{axis}</span>'
            f'  <span class="mbti-trace-letter">{letter}</span>'
            f'  <div class="mbti-trace-bar">'
            f'    <span class="mbti-trace-midline"></span>'
            f'    <span class="mbti-trace-fill" style="width:{bar_pct:.1f}%"></span>'
            f'  </div>'
            f'  <span class="mbti-trace-dist">{int(dist)} from 50</span>'
            f'  <span class="mbti-trace-strength">{_strength(dist)}</span>'
            f'  <span class="mbti-trace-source">{esc(src)}</span>'
            f'</div>'
        )
    return (
        f'<div class="mbti-trace">'
        f'  <div class="mbti-trace-head">Confidence trace · min-axis drives the overall</div>'
        f'  {"".join(rows)}'
        f'  <p class="mbti-trace-caption">The axis closest to midline (50) caps MBTI confidence. '
        f'Flip any near-midpoint letter and the four-letter type flips with it — that\'s where the '
        f'translation is soft.</p>'
        f'</div>'
    )


def render_signature_sources(raw_responses: list[dict] | None, threads: list[dict] | None) -> str:
    """§Signature sources — extreme likert responses (1 or 5) as pull-quotes, sorted
    by signal strength. Shows the individual items that pulled thread scores to
    their ends — texture the composite scores can't convey."""
    if not raw_responses or not threads:
        return ""
    by_key = {t.get("key"): t for t in threads if isinstance(t, dict)}
    extremes = [
        r for r in raw_responses
        if isinstance(r, dict)
        and r.get("type") == "likert"
        and r.get("value") in (1, 5)
        and r.get("primary_thread")
    ]
    if not extremes:
        return ""
    extremes.sort(
        key=lambda r: -(abs((r.get("value") or 3) - 3) + (0.3 if r.get("reversed") else 0))
    )
    top = extremes[:10]
    items = []
    for q in top:
        val = q.get("value")
        val_label = "Strongly agree" if val == 5 else "Strongly disagree"
        thread_name = (by_key.get(q.get("primary_thread")) or {}).get("name", q.get("primary_thread"))
        reversed_ = bool(q.get("reversed"))
        effect = "high" if (val == 5 and not reversed_) or (val == 1 and reversed_) else "low"
        effect_label = "→ high" if effect == "high" else "→ low"
        items.append(
            f'<div class="pullq">'
            f'  <div class="pullq-meta">'
            f'    <span class="pullq-thread">{esc(thread_name)}</span>'
            f'    <span class="pullq-rating">{val_label}</span>'
            f'    <span class="pullq-effect pullq-effect-{effect}">{effect_label}</span>'
            + (f'    <span class="pullq-reversed">reversed-scored</span>' if reversed_ else '')
            + f'  </div>'
            f'  <blockquote class="pullq-text">{esc(q.get("text", ""))}</blockquote>'
            f'</div>'
        )
    return (
        f'<p class="caption pullq-preface">Items you marked at the ceiling or the floor — the '
        f'individual answers that pulled your thread scores to their ends. Ranked by signal '
        f'strength. Each one lives in the raw data of your profile; the composite scores are '
        f'just averages over a specific direction.</p>'
        f'<div class="pullq-grid">{"".join(items)}</div>'
    )


# ── Attachment expansion helpers ───────────────────────────────────────────

def _render_attach_dimension(label: str, score, conf_cat, conf_pct, blurb: str) -> str:
    s = int(score or 0)
    bar_pct = max(0, min(100, s))
    level = "high" if s >= 65 else ("mid" if s >= 35 else "low")
    level_copy = {"high": "high", "mid": "moderate", "low": "low"}[level]
    cons_badge = ""
    if conf_cat:
        cons_badge = (
            f'<span class="attach-dim-consistency attach-consistency-{esc(conf_cat)}">'
            f'{esc(conf_cat)} item consistency'
            + (f' · {int(conf_pct)}/100' if isinstance(conf_pct, (int, float)) else '')
            + f'</span>'
        )
    fearful_note = ""
    if conf_cat == "low":
        fearful_note = (
            f'<p class="attach-dim-note">Items within this subscale contradicted each other '
            f'— worth reading as mixed fearful / disorganized features, not a clean signal.</p>'
        )
    return (
        f'<div class="attach-dim attach-dim-{level}">'
        f'  <div class="attach-dim-head">'
        f'    <span class="attach-dim-name">{esc(label)}</span>'
        f'    <span class="attach-dim-score"><strong>{s}</strong>'
        f'      <span class="attach-dim-score-denom">/100</span></span>'
        f'  </div>'
        f'  <div class="attach-dim-bar"><span class="attach-dim-fill" style="width:{bar_pct}%"></span></div>'
        f'  <div class="attach-dim-meta">'
        f'    <span class="attach-dim-level">{level_copy}</span>'
        f'    {cons_badge}'
        f'  </div>'
        f'  <p class="attach-dim-blurb">{esc(blurb)}</p>'
        f'  {fearful_note}'
        f'</div>'
    )


def _render_attach_stability(stability) -> str:
    try:
        pct = int(round(float(stability or 0) * 100))
    except (TypeError, ValueError):
        pct = 0
    level = "stable" if pct >= 60 else ("moderate" if pct >= 30 else "boundary")
    copy = {
        "stable":   "Stable · the style read is solid against small shifts",
        "moderate": "Moderate · a meaningful shift on either axis could move you across a quadrant",
        "boundary": "Near-boundary · your read sits close to a style-flip line, treat the category loosely",
    }[level]
    return (
        f'<div class="attach-stability">'
        f'  <div class="attach-stability-head">'
        f'    <span class="attach-stability-label">Quadrant stability</span>'
        f'    <span class="attach-stability-val">{pct}<span class="attach-stability-unit">%</span></span>'
        f'  </div>'
        f'  <div class="attach-stability-bar"><span class="attach-stability-fill attach-stability-{level}" '
        f'style="width:{pct}%"></span></div>'
        f'  <p class="attach-stability-copy">{esc(copy)}</p>'
        f'</div>'
    )


# Order matches the 2D scatter plot above: top row = high anxiety,
# bottom row = low anxiety; left column = low avoidance, right = high.
#   [TL] Preoccupied  · [TR] Fearful
#   [BL] Secure       · [BR] Dismissive
_ATTACHMENT_STYLES_REF = [
    ("preoccupied-anxious", "Preoccupied (anxious)", "Wants closeness deeply, hypervigilant for signs of distance. Conflicts feel existential. Self-worth often pegged to the partner's current response."),
    ("fearful",             "Fearful-avoidant",    "Wants closeness AND fears it — mixed anxious + avoidant signals. Approaches then withdraws; can read partners as both lifeline and threat on short timescales."),
    ("secure",              "Secure",              "Comfortable with closeness + autonomy. Reads partners accurately, handles conflict without spiralling, trusts that distance and reunion both happen without the bond breaking."),
    ("dismissive-avoidant", "Dismissive-avoidant", "Prefers self-reliance, flattens emotional bids, de-emphasises the bond under pressure. Deactivation strategy — closeness gets distanced from."),
]


def _render_attach_style_guide(active_style: str) -> str:
    """Show a single compact card for the subject's own attachment style.
    The four-style reference grid was educational overhead for a personal tool —
    the reader already knows their quadrant from the chart above; this grounds
    it in one sentence about what that style tends to look like."""
    active = next(
        ((key, name, desc) for key, name, desc in _ATTACHMENT_STYLES_REF if key == active_style),
        None,
    )
    if not active:
        return ""
    _, name, desc = active
    return (
        f'<div class="attach-styles">'
        f'  <div class="attach-style-card attach-style-active">'
        f'    <div class="attach-style-name">{esc(name)}</div>'
        f'    <p class="attach-style-desc">{esc(desc)}</p>'
        f'  </div>'
        f'</div>'
    )


def _render_attach_pull_quotes(raw_responses: list[dict] | None) -> str:
    if not raw_responses:
        return ""
    extremes = [r for r in raw_responses if isinstance(r, dict) and r.get("value") in (1, 5)]
    if not extremes:
        return ""
    extremes.sort(
        key=lambda r: -(abs((r.get("value") or 3) - 3) + (0.5 if r.get("reversed") else 0))
    )
    top = extremes[:6]
    items = []
    for q in top:
        val = q.get("value")
        val_label = "Strongly agree" if val == 5 else ("Strongly disagree" if val == 1 else q.get("label", ""))
        direction_tag = "reversed-scored" if q.get("reversed") else "direct"
        subscale = q.get("subscale", "")
        items.append(
            f'<div class="attach-quote">'
            f'  <div class="attach-quote-meta">'
            f'    <span class="attach-quote-subscale attach-quote-subscale-{esc(subscale)}">{esc(subscale)}</span>'
            f'    <span class="attach-quote-rating">{esc(val_label)}</span>'
            f'    <span class="attach-quote-direction">{direction_tag}</span>'
            f'  </div>'
            f'  <blockquote class="attach-quote-text">{esc(q.get("text", ""))}</blockquote>'
            f'</div>'
        )
    return (
        f'<div class="attach-quotes">'
        f'  <div class="attach-quotes-head">Strongest item responses · where your attachment signal came from</div>'
        f'  <div class="attach-quotes-grid">{"".join(items)}</div>'
        f'</div>'
    )


def render_self_report_panel(view_id: str, sr: dict, subject: dict, shared_html: str = "") -> str:
    """Render the Reflected-Self view panel — 14 threads + inferred_patterns
    + ECR-R attachment + weather + origins + MBTI translation caption."""
    name       = subject.get("name", "")
    traits     = sr.get("traits") or {}
    foundation = sr.get("foundation") or {}
    att        = sr.get("attachment") or {}
    mt         = sr.get("mbti_translation") or {}
    inferred   = sr.get("inferred_patterns") or {}
    weather    = sr.get("weather") or []
    portrait   = sr.get("portrait") or []
    tagline    = sr.get("tagline") or subject.get("tagline", "")

    mt_code = mt.get("code") or ""
    mt_name = mt.get("name") or ""
    mt_conf = mt.get("confidence")          # categorical
    mt_pct  = mt.get("confidence_pct")       # numeric 0-100
    mt_band = _confidence_band(mt_conf) or _confidence_band(mt_pct / 100 if isinstance(mt_pct, (int, float)) else None)

    # Hero — frame as threads + attachment; MBTI translation is caption-only
    hero = f'''
<header class="hero hero--self-report">
  <div class="hero-meta">
    <div class="hero-eyebrow">Reflected-Self · 14 Threads + Attachment</div>
    <div class="hero-study">Self-Assessment</div>
  </div>
  <div class="hero-split">
    <div class="hero-main">
      <div class="type-code" style="font-size:clamp(44px,6vw,72px);">THREADS</div>
      <h1 class="hero-name">{esc(name)}</h1>
      <div class="type-name">{esc(_ATTACHMENT_STYLE_LABEL.get(att.get("style",""), att.get("style","") or ""))} attachment</div>
      <p class="tagline">{esc(tagline)}</p>
      <p style="margin-top:14px;font-family:'Outfit',sans-serif;font-size:11.5px;letter-spacing:0.14em;text-transform:uppercase;color:var(--ink-faint);">
        Translates as approximately <strong style="color:var(--accent);letter-spacing:0.08em;">{esc(mt_code)}</strong> — {esc(mt_name)} · {esc(mt_band)}
      </p>
    </div>
  </div>
</header>
'''

    _n = _SecCounter()

    # §1 Portrait
    s_portrait = section(
        _n.n(), "Portrait", "Self-image",
        paragraphs(portrait, drop_cap=True) if portrait else "<p class='prose'>—</p>",
        margin="How the subject sees themselves across the 14 threads and attachment pattern, reasoned from their own quiz responses.",
        extra_cls="study-first",
    )

    # §2 Thread Signature — threads + Signature Strength (PSS combined) embedded together
    # as one fluid section. The separate standalone PSS section was retired when the
    # triple-read schema made the combined-scalar redundant on the card display.
    pss = sr.get("pss") or None
    nonsit_block = threads_html(traits, filter_mode="non-situational")
    sit_block    = threads_html(traits, filter_mode="situational")
    narrative = traits.get("narrative") or []
    narrative_html = paragraphs(narrative) if narrative else ""

    threads_view_toggle = (
        '<div class="threads-view-toggle" role="group" aria-label="Threads view">'
        '  <button class="threads-view-btn" data-mode="inner">'
        '    <span class="threads-view-label">Inner</span>'
        '    <span class="threads-view-sub">close circle</span>'
        '  </button>'
        '  <button class="threads-view-btn active" data-mode="outer">'
        '    <span class="threads-view-label">Outer</span>'
        '    <span class="threads-view-sub">strangers</span>'
        '  </button>'
        '  <button class="threads-view-btn" data-mode="combined">'
        '    <span class="threads-view-label">Combined</span>'
        '    <span class="threads-view-sub">both side-by-side</span>'
        '  </button>'
        '</div>'
    )

    nonsit_subhead = (
        '<div class="threads-subhead">'
        '  <h3 class="threads-subhead-title">Non-situational</h3>'
        '  <p class="threads-subhead-caption">Six threads that score the same way regardless of who is in the room — core dispositions.</p>'
        '</div>'
    )
    sit_subhead = (
        '<div class="threads-subhead">'
        '  <h3 class="threads-subhead-title">Situational</h3>'
        '  <p class="threads-subhead-caption">Eight threads split by context — inner (close circle) versus outer (strangers). The toggle below switches the primary view; the non-active side is shown in grey beneath each card.</p>'
        '</div>'
    )

    # Signature Strength — embedded as the section capstone. All three blocks
    # emitted; CSS on body[data-threads-view] reveals the one matching the active toggle.
    signature_subhead = (
        '<div class="threads-subhead threads-subhead-signature">'
        '  <h3 class="threads-subhead-title">Signature strength</h3>'
        '  <p class="threads-subhead-caption">How distinctive the overall shape is — rewards both raw extremity AND gap between inner/outer. A split subject and a consistent-extreme subject can both score high for different reasons; the per-thread list tells the story.</p>'
        '</div>'
    )
    pss_block = ""
    if pss and isinstance(pss, dict):
        pss_block = "".join(
            _pss_block_html(pss.get(mode) or {}, mode, full_pss=pss)
            for mode in ("inner", "outer", "combined")
            if isinstance(pss.get(mode), dict)
        )

    # §Cross-thread patterns — rule-based signature combinations, folded into
    # §Thread Signature as the "Combinations that fire" sub-section so the thread
    # architecture lives in one coherent section rather than three siblings.
    cross_html = render_cross_thread_patterns(traits.get("threads") or [])
    cross_subsection = (
        f'<h3 class="subsection-head">Combinations that fire</h3>{cross_html}'
        if cross_html else ""
    )

    s_threads = section(
        _n.n(), "Thread Signature", "Fourteen threads, one signature",
        (
            nonsit_subhead
            + nonsit_block
            + sit_subhead
            + threads_view_toggle
            + sit_block
            + signature_subhead
            + pss_block
            + cross_subsection
            + (f'<h3 class="subsection-head">Pattern in practice</h3>{narrative_html}' if narrative_html else "")
            + hypothesis_block(traits.get("hypothesis"))
        ),
        margin="Threads, the strength composite, the combinations that fire, and a short read on what the signature is doing.",
        extra_cls="study-threads",
    )

    # §Signature sources — extreme-rated thread items as pull-quotes
    trait_raw = traits.get("raw_responses")
    sig_src_html = render_signature_sources(trait_raw, traits.get("threads") or [])
    s_signature_sources = ""
    if sig_src_html:
        s_signature_sources = section(
            _n.n(), "Signature sources", "What your signature is made of",
            sig_src_html,
            margin="Individual item responses that pulled the composite scores to their extremes — the raw texture beneath the signature.",
        )

    # §Patterns — inferred_patterns tab-strip with dark-triad gated
    patterns_block = inferred_patterns_html(inferred)
    s_patterns = ""
    if patterns_block:
        s_patterns = section(
            _n.n(), "Patterns", "Inferred patterns",
            patterns_block,
            margin="Ten pattern readings ordered by signal visibility. Dark-triad readings (Narcissism, Machiavellian, Callousness/Psychopathy) are hidden until the top-bar toggle is flipped. These are readings, not diagnoses — confidence labels gate interpretation.",
        )

    # §4 Attachment quadrant + narrative (with foundation byline)
    anxiety   = att.get("anxiety",   50)
    avoidance = att.get("avoidance", 50)
    style_key = att.get("style", "")
    framing   = att.get("framing", "")
    att_narr  = att.get("narrative") or []
    att_byline = foundation_byline(foundation, ("relationship_status", "relationship_history"))
    framing_label_map = {
        "current_partner": "framed on current partner",
        "past_partners":   "framed on past partners",
        "imagined":        "framed on imagined close other",
        "careful":         "framed carefully, past tense",
    }
    framing_note = ""
    if framing in framing_label_map:
        framing_note = (
            f'<p class="caption" style="margin:0 0 8px;">{esc(framing_label_map[framing])}</p>'
        )
    # Per-subscale internal consistency (optional — older profiles may lack it).
    anx_conf_band = att.get("anxiety_confidence")
    anx_conf_pct  = att.get("anxiety_confidence_pct")
    avd_conf_band = att.get("avoidance_confidence")
    avd_conf_pct  = att.get("avoidance_confidence_pct")

    def _subconf_cap(band, pct):
        if band is None or pct is None:
            return ""
        return f'<div class="attach-num-conf">{esc(band)} consistency · {int(pct)}/100</div>'

    # Expanded attachment layout — per-dimension cards, stability meter, style reference,
    # and item pull-quotes alongside the existing framing + narrative + quadrant.
    attach_dim_anx = _render_attach_dimension(
        "Anxiety", anxiety, anx_conf_band, anx_conf_pct,
        "Fear of rejection / abandonment; hypervigilance to distance or withdrawal."
    )
    attach_dim_avd = _render_attach_dimension(
        "Avoidance", avoidance, avd_conf_band, avd_conf_pct,
        "Discomfort with closeness / dependence; preference for self-reliance over reliance on a partner."
    )
    attach_stability_html = _render_attach_stability(att.get("style_confidence"))
    attach_style_guide    = _render_attach_style_guide(style_key)
    attach_raw            = att.get("raw_responses")
    attach_pull_quotes    = _render_attach_pull_quotes(attach_raw)

    att_body  = (
        att_byline
        + framing_note
        + f'<div class="attach-wrap attach-wrap-expanded">'
        + f'  <div class="attach-chart">{attachment_quadrant_svg(anxiety, avoidance, style_key)}</div>'
        + f'  <div class="attach-side attach-side-expanded">'
        + f'    {attach_dim_anx}'
        + f'    {attach_dim_avd}'
        + f'    {attach_stability_html}'
        + f'  </div>'
        + f'</div>'
        + (paragraphs(att_narr) if att_narr else "")
        + attach_style_guide
        + attach_pull_quotes
        + hypothesis_block(att.get("hypothesis"))
    )
    s_attach = section(
        _n.n(), "Attachment", "How you bond",
        att_body,
        margin="ECR-R maps close-relationship behaviour onto two dimensions. Framing adapts to foundation: current partner, past partners, imagined future bond, or careful past-tense where warranted.",
    )

    # §5 Character (strengths + shadows)
    strengths = traits.get("strengths") or []
    shadows   = traits.get("shadows") or []
    s_char = ""
    if strengths or shadows:
        lhtml = "".join(
            f'<div class="ledger-item">'
            f'<div class="ledger-title">{esc(x["title"])}</div>'
            f'<p>{esc(x["body"])}</p>'
            f'{hypothesis_block(x.get("hypothesis"), variant="item")}'
            f'</div>'
            for x in strengths
        )
        rhtml = "".join(
            f'<div class="ledger-item ledger-item-shadow">'
            f'<div class="ledger-title">{esc(x["title"])}</div>'
            f'<p>{esc(x["body"])}</p>'
            f'{_remediation_html(x.get("remediation"))}'
            f'{hypothesis_block(x.get("hypothesis"), variant="item")}'
            f'</div>'
            for x in shadows
        )
        s_char = section(
            _n.n(), "Character", "Strengths & shadows",
            (f'<h3 class="subsection-head">Strengths</h3><div class="ledger">{lhtml}</div>' if lhtml else "")
            + (f'<h3 class="subsection-head">Shadows</h3><div class="ledger">{rhtml}</div>' if rhtml else ""),
            margin="What the thread pattern produces in the best case, and where it creates its own friction. Each shadow carries a paired move — the specific behavioural intervention for the exact trigger the pattern fires on. When a strength or shadow carries an Interpretive reading, that's the developmental / compensatory story behind it.",
        )

    # §ERI — Emotional-Relational Index (self-reported). Placed after Character so
    # it sits alongside the interpretive-composite layer; follows Attachment contextually.
    eri = sr.get("eri") or None
    s_eri = ""
    if eri:
        s_eri = section(
            _n.n(), "Relational Index", "Emotional-relational self-read",
            eri_section_html(eri) + hypothesis_block(eri.get("hypothesis")),
            margin="ERI aggregates four sub-factors — self-awareness, emotional attunement, relational navigation, self-regulation — on an IQ-style 40-200 scale. Self-reported: the number is the subject's calibrated self-perception of their emotional-relational capacity, not a measurement of that capacity. In hybrid mode, this reads against the corpus EI Signals as a self-awareness calibration check.",
        )

    # §Origins — Reflected-Self ONLY (developmental speculation carve-out)
    origins = sr.get("origins") or []
    s_origins = ""
    if origins:
        origins_html = _origins_html(origins)
        if origins_html:
            s_origins = section(
                _n.n(), "Origins", "Where these patterns likely stabilized",
                origins_html,
                margin="How the patterns formed. Confidence labels say how sharp the read is.",
            )

    # §Backstory — EVENT-LAYER readings of childhood occurrences. Reflected-Self
    # only. Distinct from Origins (pattern + developmental explanation) — this
    # section names the EVENT directly. Dedicated speculation zone; confidence
    # pill carries the calibration while the prose states the claim.
    backstory_items = sr.get("childhood_events") or []
    ce_block = childhood_events_html(backstory_items)
    s_backstory = ""
    if ce_block:
        s_backstory = section(
            _n.n(), "Backstory", "What likely happened",
            ce_block,
            margin="Event-layer readings of specific childhood occurrences — not patterns, events. The confidence pill carries the calibration; the prose states the claim directly regardless of how sharp the read is.",
        )

    # §Conjecture — BOLD speculation zone. Distinct from every other speculation
    # section (Origins / Backstory / Weather / Life context / Synthesis all require
    # convergent evidence; Conjecture is the far-fetched-but-worth-stating register).
    # Reflected-Self only. Placed between Backstory and Weather so the reader sees
    # the evidence bar drop before encountering the section. Visual styling
    # (dashed border + speculation-zone label) reinforces the different standard.
    conjecture_items = sr.get("conjecture") or []
    conj_block = conjecture_html(conjecture_items)
    s_conjecture = ""
    if conj_block:
        s_conjecture = section(
            _n.n(), "Conjecture", "Bold guesses with receipts",
            conj_block,
            margin="The evidence bar drops here on purpose. Each claim is a specific guess the rest of the instrument didn't justify on its own — held accountable by a named falsifier, not by hedge-language.",
        )

    # §7 Weather — recurrent inner states. Reflected-Self only.
    weather_block = weather_html(weather)
    s_weather = ""
    if weather_block:
        s_weather = section(
            _n.n(), "Weather", "Recurrent inner states",
            weather_block,
            margin="States you know from the inside. The familiarity pill hints how well each shoe fits.",
        )

    # §7b Lived Context — speculative readings of current life circumstances.
    # Reflected-Self only. Dedicated speculation zone; only renders when items exist.
    lc = sr.get("life_context") or []
    lc_block = life_context_html(lc)
    s_life_context = ""
    if lc_block:
        s_life_context = section(
            _n.n(), "Lived context", "What's shaping the pattern right now",
            lc_block,
            margin="Current circumstances the pattern suggests are in play. Confidence labels carry the calibration.",
        )

    # §Expressions — Work + People + Contexts consolidated.
    # All three describe how the pattern shows up in domains; one section, three
    # subsections keeps the mental model unified and removes the redundancy where
    # §Context previously held an "at work" vignette parallel to §Work's field list.
    aw = sr.get("at_work") or {}
    ir = att.get("in_relationships") or {}
    contexts = sr.get("contexts") or []
    expr_parts: list[str] = []
    if aw:
        expr_parts.append(
            foundation_byline(foundation, ("primary_domain",))
            + '<h3 class="subsection-head">At work</h3>'
            + '<div class="field-list">'
            + f'<div class="field"><dt>Strengths</dt><dd>{esc(aw.get("strengths","—"))}</dd></div>'
            + f'<div class="field"><dt>Liabilities</dt><dd>{esc(aw.get("liabilities","—"))}</dd></div>'
            + f'<div class="field"><dt>Preferred team</dt><dd>{esc(aw.get("preferred_team","—"))}</dd></div>'
            + f'<div class="field"><dt>Decision pattern</dt><dd>{esc(aw.get("decision_pattern","—"))}</dd></div>'
            + '</div>'
        )
    if ir:
        expr_parts.append(
            '<h3 class="subsection-head">In close relationships</h3>'
            + '<div class="field-list">'
            + f'<div class="field"><dt>With close collaborators</dt><dd>{esc(ir.get("with_close_collaborators","—"))}</dd></div>'
            + f'<div class="field"><dt>With new people</dt><dd>{esc(ir.get("with_new_people","—"))}</dd></div>'
            + f'<div class="field"><dt>Conflict style</dt><dd>{esc(ir.get("conflict_style","—"))}</dd></div>'
            + f'<div class="field"><dt>Emotional availability</dt><dd>{esc(ir.get("emotional_availability","—"))}</dd></div>'
            + f'<div class="field"><dt>Trust acceleration</dt><dd>{esc(ir.get("trust_acceleration","—"))}</dd></div>'
            + '</div>'
        )
    if contexts:
        items = "".join(
            f'<div class="vignette"><div class="vignette-setting">{esc(c.get("setting","—"))}</div><p>{esc(c.get("body","—"))}</p></div>'
            for c in contexts
        )
        expr_parts.append(
            '<h3 class="subsection-head">Across rooms</h3>'
            + f'<div class="vignettes">{items}</div>'
        )
    s_expressions = ""
    if expr_parts:
        s_expressions = section(
            _n.n(), "Expressions", "How the pattern shows up",
            "".join(expr_parts),
            margin="Three domains, one signature. Work and close-relationships in field-list form; vignettes for the other rooms the pattern walks into.",
        )

    # §11 Signals — quiz pull-quotes
    quiz_signals = traits.get("quiz_signals") or []
    s_signals = ""
    if quiz_signals:
        figures = "".join(
            f'<figure class="verbatim-fig">'
            f'<blockquote class="verbatim-quote">{esc(q.get("quote","—"))}</blockquote>'
            f'<figcaption class="verbatim-ctx">{esc(q.get("context","—"))}</figcaption>'
            f'</figure>'
            for q in quiz_signals
        )
        s_signals = section(
            _n.n(), "Signals", "From the answers",
            f'<div class="verbatim-grid">{figures}</div>',
            margin="The most analytically diagnostic items. Each pull-quote is a response that did real interpretive work.",
        )

    # §12 MBTI translation caption — interactive variant selector.
    # Clicking aggregate / inner / outer swaps the derivation block to show the
    # thread values that produced that specific four-letter code.
    mt_caveats  = mt.get("caveats", "")
    mt_deriv    = mt.get("derivation") or {}
    mt_contexts = mt.get("contexts") or None

    def _build_deriv_html(deriv_dict: dict) -> str:
        rows = "".join(
            f'<div class="field"><dt>{esc(axis)}</dt><dd>{esc((deriv_dict or {}).get(axis, ""))}</dd></div>'
            for axis in ("E/I", "S/N", "T/F", "J/P")
        )
        return f'<div class="field-list">{rows}</div>'

    agg_deriv_html   = _build_deriv_html(mt_deriv) if mt_deriv else ""
    inner_deriv_html = ""
    outer_deriv_html = ""
    if mt_contexts and isinstance(mt_contexts, dict):
        inner_deriv_html = _build_deriv_html((mt_contexts.get("inner") or {}).get("derivation") or {})
        outer_deriv_html = _build_deriv_html((mt_contexts.get("outer") or {}).get("derivation") or {})

    # Dump derivation HTMLs as JSON so the client JS can swap them by variant
    import json as _json
    deriv_map_json = _json.dumps({
        "aggregate": agg_deriv_html,
        "inner":     inner_deriv_html,
        "outer":     outer_deriv_html,
    })

    mt_band_display = mt_band or "—"
    mt_pct_display = (
        f' <span style="font-family:\'JetBrains Mono\',monospace;font-size:12px;color:var(--ink-faint);">({int(mt_pct)}/100)</span>'
        if isinstance(mt_pct, (int, float)) else ""
    )

    # Aggregate header — static (no click). Inner/outer cards below are the
    # clickable variants; aggregate is shown at top as the default context.
    aggregate_block = (
        f'<div class="mt-variant-aggregate mt-variant-static">'
        f'  <div class="mt-variant-label">Aggregate · outer (stranger-facing)</div>'
        f'  <p class="mt-variant-code prose" style="font-family:\'Newsreader\',serif;">'
        f'    <strong>{esc(mt_code)}</strong> — {esc(mt_name)}. '
        f'    Confidence: <strong>{esc(mt_band_display)}</strong>{mt_pct_display}.'
        f'  </p>'
        f'</div>'
    )

    contexts_html = ""
    flip_note = ""
    if mt_contexts and isinstance(mt_contexts, dict):
        inner = mt_contexts.get("inner") or {}
        outer = mt_contexts.get("outer") or {}
        if inner and outer:
            i_code = inner.get("code", "—"); i_name = inner.get("name", "")
            o_code = outer.get("code", "—"); o_name = outer.get("name", "")
            i_conf = inner.get("confidence", "—"); i_pct = inner.get("confidence_pct")
            o_conf = outer.get("confidence", "—"); o_pct = outer.get("confidence_pct")
            if i_code != o_code:
                flips = [axis for axis, a_i, a_o in zip(("E/I","S/N","T/F","J/P"), i_code, o_code) if a_i != a_o]
                flip_note = f'<p class="caption" style="margin-top:12px;"><strong>Letters that flip by context:</strong> {esc(", ".join(flips))}.</p>'
            i_pct_h = f' · <span style="font-family:\'JetBrains Mono\',monospace;color:var(--ink-faint);">{int(i_pct)}/100</span>' if isinstance(i_pct, (int, float)) else ""
            o_pct_h = f' · <span style="font-family:\'JetBrains Mono\',monospace;color:var(--ink-faint);">{int(o_pct)}/100</span>' if isinstance(o_pct, (int, float)) else ""
            contexts_html = (
                f'<div class="mt-contexts">'
                f'  <div class="mt-context mt-context-inner mt-variant" data-mbti-variant="inner" role="button" tabindex="0" '
                f'       aria-label="Show inner-context derivation">'
                f'    <div class="mt-context-label">Inner · close circle</div>'
                f'    <div class="mt-context-code"><strong>{esc(i_code)}</strong> <span class="mt-context-name">{esc(i_name)}</span></div>'
                f'    <div class="mt-context-conf">confidence: {esc(i_conf)}{i_pct_h}</div>'
                f'  </div>'
                f'  <div class="mt-context mt-context-outer mt-variant" data-mbti-variant="outer" role="button" tabindex="0" '
                f'       aria-label="Show outer-context derivation">'
                f'    <div class="mt-context-label">Outer · strangers</div>'
                f'    <div class="mt-context-code"><strong>{esc(o_code)}</strong> <span class="mt-context-name">{esc(o_name)}</span></div>'
                f'    <div class="mt-context-conf">confidence: {esc(o_conf)}{o_pct_h}</div>'
                f'  </div>'
                f'</div>'
                + flip_note
            )

    # Derivation label + container. JS populates innerHTML from the data-mbti-deriv-map.
    # A small reset link lets the user return to aggregate view after clicking inner/outer.
    reset_link = (
        '<button class="mt-deriv-reset" data-mbti-reset type="button">↺ aggregate</button>'
        if mt_contexts else ''
    )
    deriv_block = (
        f'<div class="mt-deriv-label">Derivation · <span class="mt-deriv-variant">aggregate</span>{reset_link}</div>'
        f'<div class="mt-deriv-container" data-mbti-deriv-map=\'{esc(deriv_map_json)}\'>'
        + agg_deriv_html
        + f'</div>'
    )

    mbti_trace_html = render_mbti_confidence_trace(mt, traits.get("threads") or [])

    s_translation = section(
        _n.n(), "Translation", "Reflects as approximately " + (mt_code or "—"),
        f'<div class="mt-selector" data-mbti-active="aggregate">'
        + aggregate_block
        + contexts_html
        + deriv_block
        + mbti_trace_html
        + (f'<p class="caption" style="margin-top:18px;"><strong>Caveats:</strong> {esc(mt_caveats)}</p>' if mt_caveats else "")
        + hypothesis_block(mt.get("hypothesis"))
        + f'</div>',
        margin="The MBTI translation is a legibility caption, not a primary measurement. Click either context card to see the thread values that produced that specific code. The aggregate uses the OUTER read for situational axes — the public four-letter most people mean. The confidence trace shows which axis caps the overall.",
    )

    # §Synthesis — integrative case-formulation (before Closing)
    synth = sr.get("synthesis") or None
    s_synthesis = ""
    synth_body = synthesis_html(synth)
    if synth_body:
        s_synthesis = section(
            _n.n(), "Synthesis", "The integrative read",
            synth_body,
            margin="Every signal pulled together into one root-cause reading. Speculation-permitted zone — the deepest interpretive section. Confidence is named directly in prose where it matters.",
        )

    # §Closing
    conc = sr.get("conclusion") or []
    s_close = ""
    if conc:
        s_close = section(
            _n.n(), "Closing", "What the assessment establishes",
            conclusion_paragraphs(conc),
            margin="The self-report read in full. What the instrument can establish, and where it reaches its limit.",
            extra_cls="study-last",
        )

    return (
        f'<div class="view-panel" data-view="{view_id}">'
        f'{hero}'
        f'{s_portrait}{s_threads}{s_signature_sources}{s_patterns}{s_attach}{s_char}{s_eri}{s_origins}{s_backstory}{s_conjecture}{s_weather}{s_life_context}'
        f'{s_expressions}{s_signals}{s_translation}{s_synthesis}{s_close}'
        f'{shared_html}'
        f'</div>'
    )


def render_combined_panel(view_id: str, profile: dict, subject: dict, footer_html: str = "") -> str:
    """Render the Combined ABTI × Reflected-Self lens — a distinct structure from base analysis."""
    s = subject
    type_code  = s.get("type_code", "")
    type_name  = s.get("type_name", "")
    # MBTI translation is the derived legibility caption, not a primary measurement
    mt_code    = s.get("mbti_translation_code", "")
    mt_name    = s.get("mbti_translation_name", "")
    mt_conf    = s.get("mbti_translation_confidence")
    name       = s.get("name", "")
    tagline    = s.get("tagline", "")

    self_report = profile.get("self_report") or {}
    traits      = self_report.get("traits") or {}
    threads     = traits.get("threads") or []
    attachment  = self_report.get("attachment") or {}
    divergences = self_report.get("divergences") or []
    view_log    = profile.get("view_log", {})

    mt_caption = ""
    if mt_code:
        band = _confidence_band(mt_conf)
        pct_tail = f" · translation {band}" if band else ""
        mt_caption = (
            f'<p style="margin-top:12px;font-family:\'Outfit\',sans-serif;font-size:11.5px;'
            f'letter-spacing:0.14em;text-transform:uppercase;color:var(--ink-faint);">'
            f'Reflects as approximately <strong style="color:var(--accent);letter-spacing:0.08em;">{esc(mt_code)}</strong> — {esc(mt_name)}{pct_tail}</p>'
        )

    hero = f'''
<header class="hero">
  <div class="hero-grid">
    <div class="hero-meta">
      <div class="hero-eyebrow">ABTI \u00d7 Reflected-Self \u00b7 Combined Character Study</div>
      <div class="hero-study">Cross-Frame Synthesis</div>
    </div>
    <div class="hero-main">
      <div class="type-code">{esc(type_code)}</div>
      <h1 class="hero-name">{esc(name)}</h1>
      <div class="type-name">{esc(type_name)}</div>
      <p class="tagline">{esc(tagline)}</p>
      {mt_caption}
    </div>
  </div>
</header>
'''

    # 01 — Portrait: the hybrid introduction
    intro = profile.get("introduction") or []
    c01 = section(
        1, "Portrait", "The combined read",
        paragraphs(intro, drop_cap=True) if intro else "<p class='prose'>—</p>",
        margin="Two instruments, one subject. ABTI reads the behavioral record. Reflected-Self reads the trait self-report. Where they agree, the signal is strong. Where they split, that is the map.",
        extra_cls="study-first",
    )

    # §2 Method removed — meta-content about the instruments doesn't earn its own
    # section. The hero + comparison chart + divergences already orient the reader.
    c02 = ""

    # 02/03 — Frame comparison chart (side-by-side ABTI × Threads, both dimensional)
    _abti_dims_cf = (profile.get("view_log") or {}).get("dimensions") or profile.get("dimensions") or []
    c03 = ""
    if _abti_dims_cf and threads:
        c03 = section(
            2, "Comparison", "Two frames compared",
            f'<div class="radar-wrap">'
            f'{combined_frames_threads_svg(_abti_dims_cf, threads)}'
            f'</div>',
            margin="ABTI dimensions vs 14 threads. Both 0\u2013100 — scales are parallel.",
        )

    # §3 Divergences (with inline anchor flags)
    # §Anchors (corpus anchor flags) used to be a separate §4b section; folded here
    # so cross-frame gap + structured behavioral anchor live in one place.
    raw_caf = self_report.get("corpus_anchor_flags") or []
    caf_summary = ""
    if isinstance(raw_caf, dict):
        caf_summary = raw_caf.get("summary", "") or ""
        corpus_flags = raw_caf.get("flags", []) or []
    else:
        corpus_flags = raw_caf

    # Build anchor-flag lookup keyed by dimension so each divergence card can
    # surface the matching flag inline.
    _dir_label = {
        "self_report_higher": "self-report overstates",
        "self_report_lower":  "self-report understates",
    }
    flag_by_dim: dict[str, dict] = {}
    unmatched_flags: list[dict] = []
    for f in corpus_flags if isinstance(corpus_flags, list) else []:
        if not isinstance(f, dict):
            continue
        key = (f.get("dimension") or "").strip().lower()
        if key:
            flag_by_dim.setdefault(key, f)
        else:
            unmatched_flags.append(f)

    def _render_flag_strip(f: dict) -> str:
        if not isinstance(f, dict):
            return ""
        pct = f.get("self_report_pct")
        direction = f.get("divergence_direction", "") or f.get("delta", "")
        direction_lbl = _dir_label.get(direction, direction)
        beh = f.get("behavioral_signal", "") or f.get("corpus_signal", "")
        pct_html = f'<span class="caf-pct">{int(pct)}<span class="caf-pct-suffix">th pct</span></span>' if isinstance(pct, (int, float)) else ""
        parts = []
        if pct_html or direction_lbl:
            parts.append(
                f'<div class="caf-head">{pct_html}'
                + (f'<span class="caf-dir">{esc(direction_lbl)}</span>' if direction_lbl else "")
                + "</div>"
            )
        if beh:
            parts.append(f'<p class="caf-behav"><span class="caf-label">Corpus signal</span> {esc(beh)}</p>')
        return f'<div class="caf-inline">{"".join(parts)}</div>' if parts else ""

    div_items = []
    matched_keys: set[str] = set()
    for d in divergences:
        dname   = d.get("axis_or_dim") or d.get("name", "")
        sr_ev   = d.get("self_report_read", "")
        abti_ev = d.get("abti_read") or d.get("abti_evidence", "")
        interp  = d.get("interpretation", "")
        evidence = d.get("evidence", "")
        # Attach anchor-flag strip if a flag matches this divergence's dim/name.
        flag_key = (dname or "").strip().lower()
        flag = flag_by_dim.get(flag_key)
        if flag:
            matched_keys.add(flag_key)
        flag_strip = _render_flag_strip(flag) if flag else ""
        div_items.append(
            f'<article class="divergence">'
            f'<h3 class="div-name">{esc(dname)}</h3>'
            f'{flag_strip}'
            f'<div class="div-grid">'
            f'<div class="div-col div-mbti"><div class="div-col-label">Reflected-Self</div><p>{esc(sr_ev)}</p></div>'
            f'<div class="div-col div-abti"><div class="div-col-label">ABTI \u00b7 Behavior</div><p>{esc(abti_ev)}</p></div>'
            f'</div>'
            f'<div class="div-interp"><p>{esc(interp)}</p></div>'
            + (f'<p class="divg-evidence">{esc(evidence)}</p>' if evidence else "")
            + f'</article>'
        )

    # Any flags that didn't match a divergence render as standalone anchor cards
    # at the end of the section so no flag gets lost.
    orphan_flags = [f for k, f in flag_by_dim.items() if k not in matched_keys] + unmatched_flags
    orphan_html = ""
    if orphan_flags:
        orphan_cards = []
        for f in orphan_flags:
            dim = f.get("dimension", "—")
            strip = _render_flag_strip(f)
            interp = f.get("interpretation", "")
            orphan_cards.append(
                f'<article class="caf-item">'
                f'<h3 class="div-name">{esc(dim)}</h3>'
                f'{strip}'
                f'{(f"<p class=\"caf-interp\">{esc(interp)}</p>" if interp else "")}'
                f'</article>'
            )
        orphan_html = (
            '<h3 class="subsection-head">Standalone anchor flags</h3>'
            f'<div class="caf-list">{"".join(orphan_cards)}</div>'
        )

    summary_html = f'<p class="caption caf-summary">{esc(caf_summary)}</p>' if caf_summary else ""
    c04 = section(
        3, "Divergences", "Where the frames split",
        summary_html
        + (f'<div class="divergences">{"".join(div_items)}</div>' if div_items else "<p class='prose'>No divergences recorded.</p>")
        + orphan_html,
        margin="Where behavior and self-report disagree. Corpus anchor flags render inline per divergence; unmatched flags land at the bottom.",
    )

    # §4b Anchors section removed — flags now render inline on divergence cards.
    c04b = ""

    # 05 — Architecture: composite cognitive-architecture synthesis (true cross-frame)
    comp_arch = profile.get("composite_architecture") or []
    c05 = ""
    if comp_arch:
        c05 = section(
            4, "Architecture", "Cognitive architecture",
            paragraphs(comp_arch),
            margin="One architecture, not two stacks. How the drives and trait pattern interact.",
        )
    else:
        # Fallback: show ABTI cognitive stack alongside a compact thread grid.
        abti_stack = view_log.get("cognitive_stack") or profile.get("cognitive_stack") or []
        abti_stack_items = "".join(_stack_li(i, c) for i, c in enumerate(abti_stack))
        stack_body = ""
        if abti_stack_items:
            stack_body += f'<h3 class="subsection-head">{esc(type_code)} \u00b7 Behavioral drives</h3><ol class="stack">{abti_stack_items}</ol>'
        if threads:
            stack_body += f'<h3 class="subsection-head">Threads \u00b7 Trait pattern</h3>'
            stack_body += threads_html(traits)
        c05 = section(
            4, "Architecture", "Cognitive architecture",
            stack_body if stack_body else "<p class='prose'>\u2014</p>",
            margin="Side-by-side fallback — composite prose not present in this profile.",
        )

    # §5b Patterns removed — fully redundant with Reflected-Self's §Patterns.
    # Tab-switch to see the full pattern readings.
    c05b = ""

    # 06 — Character: composite cross-validated strengths + blind spots (true cross-frame)
    comp_char = profile.get("composite_character") or {}
    comp_str = comp_char.get("strengths") or []
    comp_bs  = comp_char.get("blind_spots") or []
    c06 = ""
    if comp_str or comp_bs:
        char_body_c = ""
        if comp_str:
            str_items = "".join(
                f'<li class="ledger-item"><h3>{esc(x["title"])}</h3><p>{esc(x["body"])}</p></li>'
                for x in comp_str
            )
            char_body_c += f'<h3 class="subsection-head">Cross-validated strengths</h3><ol class="ledger">{str_items}</ol>'
        if comp_bs:
            bs_items = "".join(
                f'<li class="ledger-item ledger-shadow">'
                f'<h3>{esc(x["title"])}</h3>'
                f'<p>{esc(x["body"])}</p>'
                f'{_remediation_html(x.get("remediation"))}'
                f'</li>'
                for x in comp_bs
            )
            char_body_c += f'<h3 class="subsection-head">Cross-frame blind spots</h3><ol class="ledger ledger-follow">{bs_items}</ol>'
        c06 = section(
            5, "Character", "Cross-validated strengths & blind spots",
            char_body_c,
            margin="Each item needs both frames to see. Single-frame strengths and shadows stay in their own tabs.",
        )
    else:
        # Fallback: show the four separate lists (old profiles)
        str_src      = view_log.get("strengths") or profile.get("strengths") or []
        sr_str_src   = traits.get("strengths") or []
        bs_src       = view_log.get("blind_spots") or profile.get("blind_spots") or []
        sr_sh_src    = traits.get("shadows") or []
        str_items    = "".join(f'<li class="ledger-item"><h3>{esc(x["title"])}</h3><p>{esc(x["body"])}</p></li>' for x in str_src)
        sr_str_items = "".join(f'<li class="ledger-item"><h3>{esc(x["title"])}</h3><p>{esc(x["body"])}</p></li>' for x in sr_str_src)
        bs_items     = "".join(f'<li class="ledger-item ledger-shadow"><h3>{esc(x["title"])}</h3><p>{esc(x["body"])}</p>{_remediation_html(x.get("remediation"))}</li>' for x in bs_src)
        sr_sh_items  = "".join(f'<li class="ledger-item ledger-shadow"><h3>{esc(x["title"])}</h3><p>{esc(x["body"])}</p>{_remediation_html(x.get("remediation"))}</li>' for x in sr_sh_src)
        char_body_c = ""
        if str_items or sr_str_items:
            char_body_c += f'<h3 class="subsection-head">Strengths</h3>'
            if str_items:     char_body_c += f'<h3 class="sub-ledger-head">{esc(type_code)} \u00b7 Behavioral</h3><ol class="ledger">{str_items}</ol>'
            if sr_str_items:  char_body_c += f'<h3 class="sub-ledger-head">Threads \u00b7 Self-Reported</h3><ol class="ledger ledger-follow">{sr_str_items}</ol>'
        if bs_items or sr_sh_items:
            char_body_c += f'<h3 class="subsection-head">Blind spots & shadows</h3>'
            if bs_items:     char_body_c += f'<h3 class="sub-ledger-head">{esc(type_code)} \u00b7 Behavioral</h3><ol class="ledger">{bs_items}</ol>'
            if sr_sh_items:  char_body_c += f'<h3 class="sub-ledger-head">Threads \u00b7 Self-Reported</h3><ol class="ledger ledger-follow">{sr_sh_items}</ol>'
        c06 = section(
            5, "Character", "Strengths & blind spots",
            char_body_c if char_body_c else "<p class='prose'>\u2014</p>",
            margin="Side-by-side fallback — composite prose not present in this profile.",
        )

    # 07 — Operating conditions: stress + work + relationships merged
    _us = profile.get("under_stress") or {}
    if isinstance(_us, dict) and (_us.get("loop") or _us.get("trigger")):
        _stress_html = (
            f'<h3 class="subsection-head">Under stress</h3>'
            f'<div class="field-list field-list-nosep">'
            f'<div class="field"><dt>Behavioral loop</dt><dd>{esc(_us.get("loop","—"))}</dd></div>'
            f'<div class="field"><dt>Trigger</dt><dd>{esc(_us.get("trigger","—"))}</dd></div>'
            f'<div class="field"><dt>Outward signal</dt><dd>{esc(_us.get("expression","—"))}</dd></div>'
            f'</div>'
        )
    elif isinstance(_us, list) and _us:
        _stress_html = (
            f'<h3 class="subsection-head">Under stress</h3>'
            + paragraphs(_us)
        )
    elif isinstance(_us, str) and _us:
        _stress_html = (
            f'<h3 class="subsection-head">Under stress</h3>'
            f'<p class="prose">{esc(_us)}</p>'
        )
    else:
        _stress_html = ""

    w  = profile.get("at_work", {})
    r  = profile.get("in_relationships", {})
    _work_html = ""
    if w:
        _work_html = (
            f'<h3 class="subsection-head">At work</h3>'
            f'<div class="field-list field-list-nosep">'
            f'<div class="field"><dt>Strengths</dt><dd>{esc(w.get("strengths",""))}</dd></div>'
            f'<div class="field"><dt>Liabilities</dt><dd>{esc(w.get("liabilities",""))}</dd></div>'
            f'<div class="field"><dt>Preferred team</dt><dd>{esc(w.get("preferred_team",""))}</dd></div>'
            f'<div class="field"><dt>Decision pattern</dt><dd>{esc(w.get("decision_pattern",""))}</dd></div>'
            f'</div>'
        )
    _rel_html = ""
    if r:
        # ABTI-observed relational patterns
        _rel_html = (
            f'<h3 class="subsection-head">In relationships</h3>'
            f'<div class="field-list field-list-nosep">'
            f'<div class="field"><dt>With close collaborators</dt><dd>{esc(r.get("with_close_collaborators",""))}</dd></div>'
            f'<div class="field"><dt>With new people</dt><dd>{esc(r.get("with_new_people",""))}</dd></div>'
            f'<div class="field"><dt>Conflict style</dt><dd>{esc(r.get("conflict_style",""))}</dd></div>'
            f'<div class="field"><dt>Emotional availability</dt><dd>{esc(r.get("emotional_availability",""))}</dd></div>'
            f'<div class="field"><dt>Trust acceleration</dt><dd>{esc(r.get("trust_acceleration",""))}</dd></div>'
            f'</div>'
        )
        # Attachment overlay — self-reported ECR-R pattern, shown as a complementary layer
        _att_narr = attachment.get("narrative") or []
        _att_style = attachment.get("style", "")
        _att_anx   = attachment.get("anxiety")
        _att_avd   = attachment.get("avoidance")
        if _att_narr or _att_style:
            _style_pretty = _ATTACHMENT_STYLE_LABEL.get(_att_style, _att_style or "—")
            _overlay = (
                f'<div style="margin-top:22px;padding:18px 22px;border-left:3px solid var(--accent);'
                f'background:var(--accent-soft-1);border-radius:0 6px 6px 0;">'
                f'<div style="font-family:\'Outfit\',sans-serif;font-size:10px;letter-spacing:0.22em;'
                f'text-transform:uppercase;color:var(--accent);font-weight:600;margin-bottom:10px;">'
                f'Attachment overlay \u00b7 self-report</div>'
                f'<p style="font-family:\'Outfit\',sans-serif;font-size:12px;color:var(--ink-soft);margin-bottom:12px;">'
                f'Style: <strong style="color:var(--ink);">{esc(_style_pretty)}</strong>'
                + (f' \u00b7 anxiety {int(_att_anx)}<span style="opacity:0.6"> th pct</span>' if _att_anx is not None else "")
                + (f' \u00b7 avoidance {int(_att_avd)}<span style="opacity:0.6"> th pct</span>' if _att_avd is not None else "")
                + f'</p>'
                + "".join(f'<p class="prose" style="font-size:15px;margin-top:10px;">{esc(p)}</p>' for p in _att_narr)
                + f'</div>'
            )
            _rel_html += _overlay
    c07 = section(
        6, "Conditions", "Operating conditions",
        _stress_html + _work_html + _rel_html if (_stress_html or _work_html or _rel_html) else "<p class='prose'>\u2014</p>",
        margin="Under pressure, at work, in close relationships. Three rooms, one person.",
    )

    # 08 — Core Beliefs, composite annotation
    # Each belief annotated with cross_frame_support naming which threads or
    # attachment patterns corroborate (or reframe) the behavioral observation.
    comp_axioms = profile.get("composite_axioms") or []
    if comp_axioms:
        ax_items = "".join(
            f'<li class="axiom-item">'
            f'<div class="axiom-num">{i+1:02d}</div>'
            f'<div class="axiom-body">'
            f'<div class="axiom-principle">{esc(a["principle"])}</div>'
            f'<p class="axiom-main">{esc(a.get("body", ""))}</p>'
            + (
                f'<div class="axiom-xframe">'
                f'<span class="axiom-xframe-tag">Cross-frame</span> '
                f'{esc(a["cross_frame_support"])}'
                f'</div>'
                if a.get("cross_frame_support") else ""
            )
            + f'</div></li>'
            for i, a in enumerate(comp_axioms)
        )
        c08 = section(
            7, "Axioms", "Core beliefs",
            f'<ol class="axioms">{ax_items}</ol>',
            margin="Reverse-engineered operating rules, annotated with the self-report patterns that corroborate them.",
        )
    else:
        # Fallback: plain belief pills (pre-composite profiles)
        c08 = section(
            7, "Axioms", "Core beliefs",
            belief_pills_html(profile.get("core_beliefs") or []),
            margin="Operating principles cross-validated by both frames. Reverse-engineered from behavior, confirmed by self-report.",
        )

    # 09 — Forward: AI Pilot Guide + Growth Pathway merged
    pilot_items = []
    for i, d in enumerate(divergences):
        dname  = d.get("name", "")
        interp = d.get("interpretation", "")
        pilot_items.append(
            f'<li class="pilot-item">'
            f'<div class="pilot-num">{i+1:02d}</div>'
            f'<div class="pilot-body">'
            f'<h3 class="pilot-name">{esc(dname)}</h3>'
            f'<p class="pilot-key">{esc(interp)}</p>'
            f'</div>'
            f'</li>'
        )
    c09 = section(
        8, "Forward", "How to work with this person",
        (
            (f'<ol class="pilot-guide">{"".join(pilot_items)}</ol>' if pilot_items else "")
            + f'<h3 class="subsection-head">Growth pathway</h3>'
            + growth_timeline_html(profile.get("growth_pathway") or [])
        ),
        margin="Each divergence translated into a pilot note; then five concrete next moves.",
    )

    # 10 — Case Studies
    def _render_case_c(i: int, c: dict) -> str:
        num  = f'<div class="case-num">Case {i+1:02d}</div>'
        ct   = f'<h3>{esc(c["title"])}</h3>'
        if "incident" in c:
            hook = f'<p class="case-hook">{esc(c["hook"])}</p>' if c.get("hook") else ""
            fields = [
                ("Incident",      c.get("incident", "")),
                ("Pattern",       c.get("pattern", "")),
                ("Contradiction", c.get("contradiction", "")),
                ("Evidence",      c.get("evidence", "")),
                ("Cost",          c.get("cost", "")),
                ("Signal",        c.get("signal", "")),
            ]
            fhtml = "".join(
                f'<div class="field"><dt>{lbl}</dt><dd>{esc(body)}</dd></div>'
                for lbl, body in fields if body
            )
            return f'<article class="case">{num}{ct}{hook}<div class="field-list">{fhtml}</div></article>'
        body_html = "".join(
            f'<p class="prose">{esc(para)}</p>'
            for para in (c["body"].split("\n\n") if "\n\n" in c.get("body", "") else [c.get("body", "")])
        )
        return f'<article class="case">{num}{ct}<div class="case-body">{body_html}</div></article>'

    case_items = "".join(_render_case_c(i, c) for i, c in enumerate(profile.get("case_studies", [])))
    c10 = section(
        9, "Dossier", "Case studies",
        f'<div class="cases">{case_items}</div>' if case_items else "<p class='prose'>\u2014</p>",
        margin="Three incidents, each readable from both frames at once.",
    )

    # §Conjecture — BOLD cross-frame speculation, placed between Dossier and
    # Prescription. Distinct from every other Combined section: Dossier shows
    # what the frames converge on; Conjecture shows what the frames together
    # make bold enough to state. High banned; confidence_pct 15-55; falsifier
    # mandatory per card. Section is optional — absent when hybrid-prose didn't
    # populate composite_conjecture.
    c10b = ""
    _cj = profile.get("composite_conjecture") or []
    conj_body_c = conjecture_html(_cj)
    if conj_body_c:
        c10b = section(
            10, "Conjecture", "Cross-frame bold guesses",
            conj_body_c,
            margin="The section where both frames together make claims neither frame alone would sustain. Each card carries a falsifier so the speculation stays accountable without being made safe.",
        )

    # Priority interventions (host-synthesized capstone) — number shifts up one
    # when Conjecture is present
    c11 = ""
    _pi = profile.get("priority_interventions") or []
    _pi_num = 11 if conj_body_c else 10
    if _pi:
        c11 = section(
            _pi_num, "Prescription", "Priority interventions",
            priority_interventions_html(_pi),
            margin="The curated short-list. Ordered by expected impact; each reads through both frames.",
        )

    # Synthesis Conclusion — shifts up with each optional section present
    _conc_num = (_pi_num + 1) if _pi else _pi_num
    c12 = section(
        _conc_num, "Synthesis", "Conclusion",
        conclusion_paragraphs(profile.get("conclusion", [])),
        margin="Last word. Both frames considered.",
    )

    return (
        f'<div class="view-panel" data-view="{view_id}">'
        f'{hero}{c01}{c02}{c03}{c04}{c04b}{c05}{c05b}{c06}{c07}{c08}{c09}{c10}{c10b}{c11}{c12}'
        f'{footer_html}</div>'
    )


def render_null_panel(view_id: str, title: str, reason: str, suggestion: str) -> str:
    """Render a placeholder for an unavailable analysis lens."""
    return f'''
<div class="view-panel null-panel" data-view="{view_id}">
  <div class="null-state">
    <div class="null-dash">—</div>
    <h2 class="null-title">{esc(title)}</h2>
    <p class="null-reason">{esc(reason)}</p>
    <p class="null-suggestion">{esc(suggestion)}</p>
  </div>
</div>'''


# ---------- Main render --------------------------------------------------

def _fix_mojibake(obj):
    """Recursively fix UTF-8 text that was decoded as Windows-1252 (cp1252 mojibake).
    Silently leaves strings that can't be round-tripped."""
    if isinstance(obj, str):
        try:
            return obj.encode("cp1252").decode("utf-8")
        except (UnicodeDecodeError, UnicodeEncodeError):
            return obj
    if isinstance(obj, dict):
        return {k: _fix_mojibake(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_fix_mojibake(i) for i in obj]
    return obj


def render(profile: dict) -> str:
    profile     = _fix_mojibake(profile)
    s           = profile["subject"]
    data_source = s.get("data_source", "logs")
    name        = s["name"]

    vl_raw  = profile.get("view_log")          # abbreviated log-only (ABTI) view
    vsr_raw = profile.get("view_self_report")  # abbreviated quiz-only (self-report) view
    self_report = profile.get("self_report") or {}

    # ── Determine what each tab shows ────────────────────────────────────
    # Returns (payload | None, is_null, kind) where kind is 'abti' | 'self_report' | 'combined'.
    def get_tab(tab: str):
        if tab == "base":
            if data_source == "logs":
                return _extract_vd(profile, True, s, profile), False, "abti"
            if data_source == "hybrid":
                base_source = {**profile, **(vl_raw or {})}
                return _extract_vd(base_source, True, s, profile), False, "abti"
            return None, True, "abti"
        if tab == "quiz":
            if data_source == "quiz" and self_report:
                return self_report, False, "self_report"
            if data_source == "hybrid" and self_report:
                merged = {**(vsr_raw or {}), **self_report}
                merged.pop("divergences", None)
                merged.pop("corpus_anchor_flags", None)
                return merged, False, "self_report"
            return None, True, "self_report"
        if data_source == "hybrid":
            return profile, False, "combined"
        return None, True, "combined"

    # Null-state copy
    has_logs = data_source in ("logs", "hybrid")
    has_quiz = data_source in ("quiz", "hybrid")
    missing  = []
    if not has_logs: missing.append("session log analysis")
    if not has_quiz: missing.append("quiz self-assessment")

    NULL_COPY: dict[str, tuple[str, str, str]] = {
        "base": (
            "Log analysis not available",
            "This profile was generated from self-assessment data only.",
            "Run the ABTI skill against your Claude Code session logs and regenerate to include behavioral evidence.",
        ),
        "quiz": (
            "Self-assessment not available",
            "No quiz data was included when this profile was generated.",
            "Complete quiz.html, download the results JSON, and pass it to the ABTI skill when regenerating.",
        ),
        "combined": (
            "Combined view not available",
            f"Missing: {' and '.join(missing)}." if missing else "Incomplete source data.",
            "Provide both session logs and the quiz results JSON when generating to unlock this lens.",
        ),
    }

    # Tab availability flags (for CSS + JS)
    avail = {tab: "true" if not get_tab(tab)[1] else "false" for tab in ("base", "quiz", "combined")}
    default_tab = {"logs": "base", "quiz": "quiz"}.get(data_source, "combined")

    # Quiz-only mode lacks most fields that shared_html depends on. Build
    # shared_html only when we have log-derived content to back it.
    has_shared = data_source in ("logs", "hybrid")

    # ── View bar ─────────────────────────────────────────────────────────
    TAB_META = {
        "base":     ("Base Analysis",   "Session logs"),
        "quiz":     ("Self-Assessment", "Quiz scores"),
        "combined": ("Combined",        "Both instruments"),
    }
    btns = "".join(
        f'<button class="view-tab" data-tab="{tab}" data-available="{avail[tab]}">'
        f'<span class="view-tab-label">{label}</span>'
        f'<span class="view-tab-sub">{sub}</span>'
        f'</button>'
        for tab, (label, sub) in TAB_META.items()
    )
    # Dark-triad toggle removed — all 10 pattern readings render equally by default.
    view_bar    = (
        f'<nav class="view-bar" aria-label="Analysis lens">'
        f'{btns}'
        f'</nav>'
    )

    # ── Shared sections (rendered once, embedded in each non-null ABTI panel) ──
    # Defined in render order so _sn counter stays sequential.
    # Base panel contributes §01 Introduction, §02 Architecture, §03 Character.
    # Shared sections pick up at §04 (Fingerprint) and continue through Closing.
    # Configuration (CLAUDE.md recs) and Environment (Claude Code setup) render
    # just before Forward (Growth pathway) so the prescriptive sections cluster.
    shared_html = ""
    if has_shared:
        _cmr = profile.get("claude_md_recommendations") or {}
        _cmr_ok = bool(_cmr.get("items"))
        _env = profile.get("environment_recommendations") or {}
        _env_ok = any(_env.get(k) for k in ("skills", "hooks", "mcp_servers", "subagents"))
        _sn = _SecCounter(start=4)
        _name = s["name"]

        # §4 Fingerprint
        af = profile.get("activity_fingerprint") or {}
        _plat_colors = {"windows": "oklch(35% 0.04 220)", "macos": "oklch(35% 0.04 30)"}
        _ps = af.get("platform_split", {})
        _plat_charts = []
        for _key, _label in (("windows", "Windows"), ("macos", "macOS")):
            if _key in _ps:
                _d = _ps[_key]
                _plat_charts.append(
                    f'<div class="plat-chart">'
                    f'<div class="plat-label">{_label}'
                    f'<span class="plat-count">{_d["sessions"]} sessions</span></div>'
                    f'{activity_strip_svg_mini(_d["hourly"], _plat_colors[_key])}'
                    f'</div>'
                )
        _plat_html = ""
        if _plat_charts:
            _insight = esc(af.get("platform_insight", ""))
            _plat_html = (
                f'<h3 class="chart-title">Platform split</h3>'
                f'<div class="platform-split">{"".join(_plat_charts)}</div>'
                + (f'<p class="caption">{_insight}</p>' if _insight else "")
            )
        s14 = section(
            _sn.n(), "Fingerprint", "Activity fingerprint",
            f'''<div class="fingerprint-stats">
  <div><dt>Peak hours</dt><dd>{esc(af.get("peak_hours_utc", "—"))}</dd></div>
  <div><dt>Modal length</dt><dd>{af.get("modal_length_chars", "—")} chars</dd></div>
  <div><dt>Median length</dt><dd>{af.get("median_length_chars", "—")} chars</dd></div>
  <div><dt>Mean length</dt><dd>{af.get("mean_length_chars", "—")} chars</dd></div>
</div>
<h3 class="chart-title">24-hour activity</h3>
{activity_strip_svg(af.get("hourly_activity") or {})}
<h3 class="chart-title">Message length distribution</h3>
{histogram_svg(af.get("message_length_distribution") or {})}
<p class="caption">{esc(af.get("session_concentration_note", ""))}</p>{_plat_html}''',
            margin="The behavioral data before the character read. Tempo, verbosity, and the shape of a working day — the numbers that make the analysis non-deniable.",
        )

        # §N Capability — AI Usability IQ (optional block, logs and hybrid only)
        s_aiq = ""
        _aiq = profile.get("aiq") or {}
        if _aiq and _aiq.get("dimensions"):
            s_aiq = section(
                _sn.n(), "Capability", "AI Usability IQ",
                aiq_section_html(_aiq),
                margin="How this operator wields AI, measured against the Claude Code user distribution. IQ-shaped scale is a communication choice — the underlying scoring is behavioral, not psychometric. Click any dimension to see the evidence.",
            )

        # §N Register — Corpus EI Signals (optional, logs and hybrid only)
        s_ei = ""
        _ei = profile.get("ei_signals") or {}
        if _ei and _ei.get("dimensions"):
            s_ei = section(
                _sn.n(), "Register", "Emotional register",
                ei_signals_html(_ei),
                margin="How this person handles the emotional register of collaboration with Claude — tone regulation, frustration routing, stress markers, credit-giving, repair behavior, empathy calibration. Six interaction-level behaviors scored against the Claude Code user distribution. No composite score; the dimensions stand alone. Click any to see the evidence.",
            )

        # Under stress body — computed here (no longer a standalone section).
        # Embedded below into the Operating conditions section as a subsection,
        # alongside At work and In relationships. Handles dict, list, or string.
        _us = profile.get("under_stress") or {}
        _stress_body = ""
        if _us:
            if isinstance(_us, dict) and (_us.get("loop") or _us.get("trigger")):
                _stress_body = (
                    f'<div class="field-list field-list-nosep">'
                    f'<div class="field"><dt>Behavioral loop</dt><dd>{esc(_us.get("loop","—"))}</dd></div>'
                    f'<div class="field"><dt>Trigger</dt><dd>{esc(_us.get("trigger","—"))}</dd></div>'
                    f'<div class="field"><dt>Outward signal</dt><dd>{esc(_us.get("expression","—"))}</dd></div>'
                    f'</div>'
                )
            elif isinstance(_us, list):
                _stress_body = paragraphs(_us)
            elif isinstance(_us, str):
                _stress_body = f'<p class="prose">{esc(_us)}</p>'

        # §6 Axioms — core beliefs (interactive pills)
        s10 = section(
            _sn.n(), "Axioms", "Core beliefs",
            belief_pills_html(profile.get("core_beliefs") or []),
            margin="Operating principles derived from the behavioral record — reverse-engineered from decisions, not self-reported.",
        )

        # §7 Verbatim — signature moments
        s_verbatim = ""
        _sm = profile.get("signature_moments") or []
        if _sm:
            figures = "".join(
                f'<figure class="verbatim-fig">'
                f'<blockquote class="verbatim-quote">{esc(m["quote"])}</blockquote>'
                f'<figcaption class="verbatim-ctx">{esc(m["context"])}</figcaption>'
                f'</figure>'
                for m in _sm
            )
            s_verbatim = section(
                _sn.n(), "Verbatim", "In their own words",
                f'<div class="verbatim-grid">{figures}</div>',
                margin=f"Pulled from the raw logs without paraphrase. The voice is the data.",
            )

        # §8 Contexts — at work + in relationships + under stress (merged).
        # Under stress was previously a standalone section (§07 Pressure); it
        # is now a subsection here so the three operating-context reads
        # cluster under one heading: external (work) / interpersonal (people)
        # / internal (stress).
        s_contexts = ""
        _aw = profile.get("at_work") or {}
        _ir = profile.get("in_relationships") or {}
        if _aw or _ir or _stress_body:
            ctx_html = ""
            if _aw:
                ctx_html += (
                    f'<h3 class="subsection-head">At work</h3>'
                    f'<div class="field-list field-list-nosep">'
                    f'<div class="field"><dt>Strengths</dt><dd>{esc(_aw.get("strengths","—"))}</dd></div>'
                    f'<div class="field"><dt>Liabilities</dt><dd>{esc(_aw.get("liabilities","—"))}</dd></div>'
                    f'<div class="field"><dt>Preferred team</dt><dd>{esc(_aw.get("preferred_team","—"))}</dd></div>'
                    f'<div class="field"><dt>Decision pattern</dt><dd>{esc(_aw.get("decision_pattern","—"))}</dd></div>'
                    f'</div>'
                )
            if _ir:
                ctx_html += (
                    f'<h3 class="subsection-head">In relationships</h3>'
                    f'<div class="field-list field-list-nosep">'
                    f'<div class="field"><dt>With close collaborators</dt><dd>{esc(_ir.get("with_close_collaborators","—"))}</dd></div>'
                    f'<div class="field"><dt>With new people</dt><dd>{esc(_ir.get("with_new_people","—"))}</dd></div>'
                    f'<div class="field"><dt>Conflict style</dt><dd>{esc(_ir.get("conflict_style","—"))}</dd></div>'
                    f'<div class="field"><dt>Emotional availability</dt><dd>{esc(_ir.get("emotional_availability","—"))}</dd></div>'
                    f'<div class="field"><dt>Trust acceleration</dt><dd>{esc(_ir.get("trust_acceleration","—"))}</dd></div>'
                    f'</div>'
                )
            if _stress_body:
                ctx_html += (
                    f'<h3 class="subsection-head">Under stress</h3>'
                    f'{_stress_body}'
                )
            s_contexts = section(
                _sn.n(), "Contexts", "Operating conditions",
                ctx_html,
                margin=f"How {esc(_name)} operates across three distinct contexts — at work, with people, and under stress. Derived from behavioral evidence, not self-reported.",
            )

        # §9 Dossier — case studies
        def _render_case(i: int, c: dict) -> str:
            """Base-analysis case study — click-to-expand card. Collapsed state
            shows case num + title + hook (the descriptor); expanded reveals
            the full incident field-list (Incident / Pattern / Contradiction /
            Evidence / Cost / Signal) or legacy body. Chevron rotates on open.
            """
            num  = f'<span class="case-num">Case {i+1:02d}</span>'
            ct   = f'<span class="case-title">{esc(c["title"])}</span>'
            hook = f'<span class="case-hook-summary">{esc(c["hook"])}</span>' if c.get("hook") else ""
            chev = '<span class="case-chevron" aria-hidden="true">&#9662;</span>'

            if "incident" in c:
                fields = [
                    ("Incident",        c.get("incident", "")),
                    ("Pattern",         c.get("pattern", "")),
                    ("Contradiction",   c.get("contradiction", "")),
                    ("Evidence",        c.get("evidence", "")),
                    ("Cost",            c.get("cost", "")),
                    ("Signal",          c.get("signal", "")),
                ]
                field_html = "".join(
                    f'<div class="field"><dt>{label}</dt><dd>{esc(body)}</dd></div>'
                    for label, body in fields if body
                )
                body_content = f'<div class="field-list">{field_html}</div>'
            else:
                body_content = "".join(
                    f'<p class="prose">{esc(para)}</p>'
                    for para in (c["body"].split("\n\n") if "\n\n" in c.get("body", "") else [c.get("body", "")])
                )

            return (
                f'<details class="case">'
                f'  <summary class="case-summary">'
                f'    <div class="case-summary-head">{num}{ct}{chev}</div>'
                f'    {hook}'
                f'  </summary>'
                f'  <div class="case-body">{body_content}</div>'
                f'</details>'
            )

        case_items = "".join(_render_case(i, c) for i, c in enumerate(profile.get("case_studies") or []))
        s12 = section(
            _sn.n(), "Dossier", "Case studies",
            f'<div class="cases">{case_items}</div>' if case_items else "<p class='prose'>—</p>",
            margin="Three incidents, each a window into a recurring behavioral pattern. The incident is the occasion; the pattern is the finding.",
        )

        # §N Configuration — CLAUDE.md recommendations (moved here from §04
        # so the prescriptive sections cluster just above Forward).
        s_config = ""
        if _cmr_ok:
            s_config = section(
                _sn.n(), "Configuration", "CLAUDE.md recommendations",
                claude_md_recs_html(_cmr),
                margin="Concrete edits to the subject's CLAUDE.md files — global and project-scoped. Each item backed by a behavioral pattern the logs actually show. Treat these as the primary lever for hard-coding behavior the subject keeps re-instructing inline.",
            )

        # §N Environment — Claude Code setup (moved here from §05 per the
        # same clustering: prescriptive content sits next to Forward).
        s_env_recs = ""
        if _env_ok:
            s_env_recs = section(
                _sn.n(), "Environment", "Claude Code setup",
                environment_recs_html(_env),
                margin="Skills, hooks, MCP servers, and subagent definitions — additions that would automate recurring patterns, modifications to existing setup that aren't carrying weight, and removals where an installed thing is adding friction.",
            )

        # §N Forward — growth pathway
        s_forward = ""
        _gp = profile.get("growth_pathway") or []
        if _gp:
            s_forward = section(
                _sn.n(), "Forward", "Growth pathway",
                growth_timeline_html(_gp),
                margin="Five concrete next-behavior moves. Not aspirations — specific actions with observable outputs.",
            )

        # §N Closing
        s15 = section(
            _sn.n(), "Closing", "Conclusion",
            conclusion_paragraphs(profile.get("conclusion") or []),
            margin="Last word. Written to be read once, not reread.",
            extra_cls="study-last",
        )

        # Note: s_stress (standalone Under-stress section) was merged into
        # s_contexts as a subsection — so it no longer appears here.
        shared_html = (
            s14 + s_aiq + s_ei + s10 + s_verbatim + s_contexts + s12
            + s_config + s_env_recs + s_forward + s15
        )

    # Footer: robust to missing type_code in quiz-only mode
    headline_code = (
        s.get("combined_code")
        or s.get("type_code")
        or ""
    )
    corpus_line = (
        f'{s.get("sessions_analyzed", 0)} sessions · {s.get("messages_analyzed", 0)} messages'
        if has_shared else
        "Self-assessment · quiz only"
    )
    footer = f'''
<footer class="colophon">
  <div class="colophon-grid">
    <div><div class="colophon-label">Subject</div>
         <div class="colophon-value">{esc(s["name"])} · {esc(headline_code)}</div></div>
    <div><div class="colophon-label">Source</div>
         <div class="colophon-value">{corpus_line}</div></div>
    <div><div class="colophon-label">Observation</div>
         <div class="colophon-value">{esc(s.get("observation_period", ""))}</div></div>
    <div><div class="colophon-label">Method</div>
         <div class="colophon-value">Behavioral readout plus self-assessment where available</div></div>
  </div>
  <div class="colophon-note">A private character study. Not for redistribution without the subject's consent.</div>
</footer>
'''
    shared_html = shared_html + footer

    # ── Build panels (dispatch on kind) ──────────────────────────────────
    panels = []
    for tab in ("base", "quiz", "combined"):
        payload, is_null, kind = get_tab(tab)
        if is_null:
            panels.append(render_null_panel(tab, *NULL_COPY[tab]))
        elif kind == "self_report":
            panels.append(render_self_report_panel(tab, payload, s, footer))
        elif kind == "combined":
            panels.append(render_combined_panel(tab, payload, s, footer))
        else:
            panels.append(render_view_panel(tab, payload, name, shared_html))
    view_panels = "".join(panels)

    title = f'{s["name"]} · {headline_code} — ABTI × Reflected-Self Character Study'

    return PAGE_TEMPLATE.format(
        title=esc(title),
        view_bar=view_bar,
        view_panels=view_panels,
        default_tab=default_tab,
        css=CSS,
        types_js=_types_js(),
    )


# ---------- Template / CSS ----------------------------------------------

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght,SOFT@0,9..144,300..900,0..100;1,9..144,300..900,0..100&family=JetBrains+Mono:wght@400;500&family=Newsreader:ital,opsz,wght@0,6..36,300..700;1,6..36,300..700&family=Outfit:wght@300;400;500;600&display=swap">
<style>{css}</style>
</head>
<body data-theme="blurple" data-mode="dark">

<div class="theme-picker" role="group" aria-label="Theme">
  <button class="theme-picker-toggle" aria-label="Change theme">
    <span class="theme-picker-dot"></span>
    <span class="theme-picker-label">theme</span>
  </button>
  <div class="theme-picker-panel" hidden>
    <div class="theme-picker-head">
      <span>Palette</span>
      <span class="theme-picker-current"></span>
    </div>
    <div class="theme-mode-row">
      <button class="mode-btn" data-mode="light">Light</button>
      <button class="mode-btn" data-mode="dark">Dark</button>
    </div>
    <div class="theme-picker-grid">
      <button class="swatch" data-theme="amber"      title="Amber"      style="background: oklch(56% 0.17 65)"></button>
      <button class="swatch" data-theme="indigo"     title="Indigo"     style="background: oklch(52% 0.22 265)"></button>
      <button class="swatch" data-theme="rose"       title="Rose"       style="background: oklch(53% 0.22 10)"></button>
      <button class="swatch" data-theme="violet"     title="Violet"     style="background: oklch(52% 0.22 300)"></button>
      <button class="swatch" data-theme="sky"        title="Sky"        style="background: oklch(51% 0.20 220)"></button>
      <button class="swatch" data-theme="teal"       title="Teal"       style="background: oklch(51% 0.18 195)"></button>
      <button class="swatch" data-theme="cyan"       title="Cyan"       style="background: oklch(51% 0.18 205)"></button>
      <button class="swatch" data-theme="gold"       title="Gold"       style="background: oklch(54% 0.14 85)"></button>
      <button class="swatch" data-theme="lime"       title="Lime"       style="background: oklch(52% 0.22 115)"></button>
      <button class="swatch" data-theme="fuchsia"    title="Fuchsia"    style="background: oklch(52% 0.24 330)"></button>
      <button class="swatch" data-theme="coral"      title="Coral"      style="background: oklch(54% 0.18 25)"></button>
      <button class="swatch" data-theme="crimson"    title="Crimson"    style="background: oklch(50% 0.24 18)"></button>
      <button class="swatch" data-theme="plasma"     title="Plasma"     style="background: oklch(52% 0.28 275)"></button>
      <button class="swatch" data-theme="arctic"     title="Arctic"     style="background: oklch(44% 0.08 215)"></button>
      <button class="swatch" data-theme="dusk"       title="Dusk"       style="background: oklch(48% 0.12 310)"></button>
      <button class="swatch" data-theme="copper"     title="Copper"     style="background: oklch(52% 0.13 52)"></button>
      <button class="swatch" data-theme="forest"     title="Forest"     style="background: oklch(48% 0.20 145)"></button>
      <button class="swatch" data-theme="lavender"   title="Lavender"   style="background: oklch(50% 0.10 285)"></button>
      <button class="swatch" data-theme="sakura"     title="Sakura"     style="background: oklch(52% 0.10 350)"></button>
      <button class="swatch" data-theme="neon"       title="Neon"       style="background: oklch(48% 0.28 130)"></button>
      <button class="swatch" data-theme="blurple"    title="Blurple"    style="background: oklch(50% 0.22 243)"></button>
      <button class="swatch" data-theme="catppuccin" title="Catppuccin" style="background: oklch(52% 0.14 267)"></button>
      <button class="swatch" data-theme="dracula"    title="Dracula"    style="background: oklch(52% 0.22 326)"></button>
      <button class="swatch" data-theme="nord"       title="Nord"       style="background: oklch(46% 0.09 213)"></button>
      <button class="swatch" data-theme="gruvbox"    title="Gruvbox"    style="background: oklch(52% 0.16 70)"></button>
      <button class="swatch" data-theme="solarized"  title="Solarized"  style="background: oklch(50% 0.15 198)"></button>
      <button class="swatch" data-theme="mono"       title="Mono"       style="background: oklch(22% 0 0)"></button>
      <button class="swatch" data-theme="warmslate"  title="Warm slate" style="background: oklch(42% 0.006 40)"></button>
      <button class="swatch" data-theme="coolslate"  title="Cool slate" style="background: oklch(42% 0.006 240)"></button>
      <button class="swatch" data-theme="amoled"     title="Amoled"     style="background: oklch(22% 0 0)"></button>
    </div>
  </div>
</div>

<main class="page">
  {view_bar}
  {view_panels}
</main>

<button class="scroll-top" id="scroll-top" aria-label="Back to top" hidden>&#8593;</button>

<script>
(function () {{
  /* ── Theme picker ─────────────────────────────────────────────────── */
  const THEME_KEY = 'abti-theme';
  const THEMES = ['amber','indigo','rose','violet','sky','teal','cyan','gold','lime',
    'fuchsia','coral','crimson','plasma','arctic','dusk','copper','forest','lavender',
    'sakura','neon','blurple','catppuccin','dracula','nord','gruvbox','solarized',
    'mono','warmslate','coolslate','amoled'];
  const picker  = document.querySelector('.theme-picker');
  const toggle  = picker.querySelector('.theme-picker-toggle');
  const panel   = picker.querySelector('.theme-picker-panel');
  const label   = picker.querySelector('.theme-picker-label');
  const current = picker.querySelector('.theme-picker-current');

  function applyTheme(theme) {{
    if (!THEMES.includes(theme)) theme = 'blurple';
    document.body.setAttribute('data-theme', theme);
    label.textContent = theme;
    current.textContent = theme;
    picker.querySelectorAll('.swatch').forEach(s => {{
      s.classList.toggle('active', s.dataset.theme === theme);
    }});
    localStorage.setItem(THEME_KEY, theme);
  }}

  applyTheme(localStorage.getItem(THEME_KEY) || 'blurple');
  toggle.addEventListener('click', e => {{ e.stopPropagation(); panel.hidden = !panel.hidden; }});
  picker.querySelectorAll('.swatch').forEach(s => s.addEventListener('click', () => applyTheme(s.dataset.theme)));
  document.addEventListener('click', e => {{ if (!picker.contains(e.target)) panel.hidden = true; }});

  /* ── Mode toggle ─────────────────────────────────────────────────── */
  const MODE_KEY = 'abti-mode';
  const modebtns = picker.querySelectorAll('.mode-btn');

  function applyMode(mode) {{
    if (mode !== 'light' && mode !== 'dark') mode = 'dark';
    document.body.setAttribute('data-mode', mode);
    modebtns.forEach(b => b.classList.toggle('active', b.dataset.mode === mode));
    localStorage.setItem(MODE_KEY, mode);
  }}

  applyMode(localStorage.getItem(MODE_KEY) || 'dark');
  modebtns.forEach(b => b.addEventListener('click', () => applyMode(b.dataset.mode)));

  /* ── View lens tabs ──────────────────────────────────────────────── */
  const VIEW_KEY   = 'abti-view';
  const DEFAULT    = '{default_tab}';
  const VALID_TABS = ['base', 'quiz', 'combined'];

  function switchView(tab) {{
    if (!VALID_TABS.includes(tab)) tab = DEFAULT;
    document.querySelectorAll('.view-panel').forEach(p => {{
      const active = p.dataset.view === tab;
      if (active) {{
        p.classList.remove('panel-entering');
        void p.offsetWidth; // force reflow
        p.classList.add('panel-entering');
        p.removeAttribute('hidden');
      }} else {{
        p.setAttribute('hidden', '');
        p.classList.remove('panel-entering');
      }}
    }});
    document.querySelectorAll('.view-tab').forEach(b => {{
      b.classList.toggle('active', b.dataset.tab === tab);
    }});
    // Tagline fade — makes per-tab tagline change feel intentional
    const tagline = document.querySelector(`.view-panel[data-view="${{tab}}"] .tagline`);
    if (tagline) {{
      tagline.classList.remove('tagline-flash');
      void tagline.offsetWidth;
      tagline.classList.add('tagline-flash');
    }}
    // Sync jump-wrap with active tab
    document.querySelectorAll('.jump-wrap[data-for-view]').forEach(w => {{
      if (w.dataset.forView === tab) w.removeAttribute('hidden');
      else w.setAttribute('hidden', '');
    }});
    localStorage.setItem(VIEW_KEY, tab);
  }}

  document.querySelectorAll('.view-tab').forEach(btn => {{
    btn.addEventListener('click', () => switchView(btn.dataset.tab));
  }});

  const stored = localStorage.getItem(VIEW_KEY);
  switchView(VALID_TABS.includes(stored) ? stored : DEFAULT);

  /* ── Section jump dropdown (pinned in view-bar) ───────────────── */
  function buildPanelNavs() {{
    const viewBar = document.querySelector('.view-bar');
    if (!viewBar) return;

    document.querySelectorAll('.view-panel').forEach(panel => {{
      const sections = Array.from(panel.querySelectorAll('section.study[id]'));
      if (sections.length < 4) return;

      const viewId = panel.dataset.view;

      const wrap = document.createElement('div');
      wrap.className = 'jump-wrap';
      wrap.dataset.forView = viewId;
      wrap.setAttribute('hidden', '');

      const trigger = document.createElement('button');
      trigger.className = 'jump-trigger';
      trigger.innerHTML = 'SECTIONS <span class="jump-chevron">&#9660;</span>';
      trigger.setAttribute('aria-label', 'Jump to section');
      trigger.setAttribute('aria-expanded', 'false');

      const list = document.createElement('div');
      list.className = 'jump-list';
      list.setAttribute('hidden', '');

      sections.forEach(sec => {{
        const kicker = sec.querySelector('.section-kicker');
        if (!kicker) return;
        const btn = document.createElement('button');
        btn.className = 'jump-item';
        btn.textContent = kicker.textContent.trim();
        btn.addEventListener('click', () => {{
          list.setAttribute('hidden', '');
          trigger.setAttribute('aria-expanded', 'false');
          const offset = viewBar.offsetHeight + 12;
          const y = sec.getBoundingClientRect().top + window.scrollY - offset;
          window.scrollTo({{ top: y, behavior: 'smooth' }});
        }});
        list.appendChild(btn);
      }});

      trigger.addEventListener('click', e => {{
        e.stopPropagation();
        const open = list.hasAttribute('hidden');
        list.toggleAttribute('hidden', !open);
        trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
      }});

      document.addEventListener('click', () => {{
        list.setAttribute('hidden', '');
        trigger.setAttribute('aria-expanded', 'false');
      }});

      wrap.appendChild(trigger);
      wrap.appendChild(list);
      viewBar.appendChild(wrap);
    }});

    // Re-run switchView so the correct wrap becomes visible
    const stored = localStorage.getItem(VIEW_KEY);
    switchView(VALID_TABS.includes(stored) ? stored : DEFAULT);
  }}
  buildPanelNavs();

  /* ── Scroll-triggered section reveals ────────────────────────── */
  if ('IntersectionObserver' in window) {{
    const revealObs = new IntersectionObserver((entries) => {{
      entries.forEach(e => {{
        if (e.isIntersecting) {{
          e.target.classList.add('revealed');
        }} else if (e.intersectionRatio === 0) {{
          // Fully out of viewport — reset so re-entry replays the animation
          e.target.classList.remove('revealed');
        }}
      }});
    }}, {{ threshold: [0, 0.06], rootMargin: '0px 0px -32px 0px' }});
    document.querySelectorAll('section.study').forEach(s => revealObs.observe(s));
  }} else {{
    document.querySelectorAll('section.study').forEach(s => s.classList.add('revealed'));
  }}

  /* ── Scroll-to-top button ─────────────────────────────────────── */
  const scrollTopBtn = document.getElementById('scroll-top');
  if (scrollTopBtn) {{
    window.addEventListener('scroll', () => {{
      scrollTopBtn.hidden = window.scrollY < 600;
    }}, {{ passive: true }});
    scrollTopBtn.addEventListener('click', () => window.scrollTo({{ top: 0, behavior: 'smooth' }}));
  }}

  /* ── Threads view toggle (inner / outer / combined) ─────────────── */
  const TV_KEY = 'abti-threads-view';
  const TV_VALID = ['inner', 'outer', 'combined'];
  const tvBtns = document.querySelectorAll('.threads-view-btn');
  function applyThreadsView(mode) {{
    if (!TV_VALID.includes(mode)) mode = 'outer';
    document.body.setAttribute('data-threads-view', mode);
    tvBtns.forEach(b => b.classList.toggle('active', b.dataset.mode === mode));
    localStorage.setItem(TV_KEY, mode);
    // Swap thread card displayed values from data attributes. For combined mode,
    // CSS handles the dual-sub-bar display; we still update the main-bar display
    // to outer values (since combined isn't a computed score) and suppress when
    // the situational+combined gate is active.
    const displayMode = mode === 'combined' ? 'outer' : mode;
    document.querySelectorAll('.thread-card').forEach(card => {{
      const s  = card.getAttribute('data-' + displayMode + '-score');
      const c  = card.getAttribute('data-' + displayMode + '-conf');
      const cp = card.getAttribute('data-' + displayMode + '-cp');
      const bar = card.querySelector('.thread-score-row .thread-score-fill');
      const tip = card.querySelector('.thread-score-row .score-tip');
      const tipLabel = card.querySelector('.thread-score-row .score-tip-label');
      const pill = card.querySelector('.thread-confidence');
      if (bar && s != null) {{
        // Center-pivot fill — compute left + width from the score's distance
        // from the midpoint (50) so the bar extends outward from center. The
        // dot/label tip sits at the mapped score position (same as fill edge).
        const sv = Math.max(0, Math.min(100, parseFloat(s) || 0));
        const dir = sv >= 50 ? 'high' : 'low';
        const left = sv >= 50 ? 50 : sv;
        const width = sv >= 50 ? (sv - 50) : (50 - sv);
        bar.style.left = left + '%';
        bar.style.width = width + '%';
        bar.classList.remove('thread-score-fill-high', 'thread-score-fill-low');
        bar.classList.add('thread-score-fill-' + dir);
        card.setAttribute('data-direction', dir);
        if (tip) {{
          tip.style.left = sv + '%';
          tip.classList.remove('score-tip-high', 'score-tip-low');
          tip.classList.add('score-tip-' + dir);
        }}
        if (tipLabel) tipLabel.textContent = s;
      }}
      if (pill && c != null) {{
        const band = (['high','moderate','low'].indexOf(c) >= 0) ? c : 'moderate';
        pill.className = 'origin-conf origin-conf-' + band + ' thread-confidence';
        pill.innerHTML = 'conf · ' + band + '<span class="origin-conf-pct"> · ' + (cp || 0) + '</span>';
      }}
    }});
  }}
  if (tvBtns.length) {{
    const stored = localStorage.getItem(TV_KEY);
    applyThreadsView(TV_VALID.includes(stored) ? stored : 'outer');
    tvBtns.forEach(b => b.addEventListener('click', () => applyThreadsView(b.dataset.mode)));
  }}

  /* ── MBTI variant selector — inner / outer swap derivation; reset returns to aggregate. ── */
  document.querySelectorAll('.mt-selector').forEach(selector => {{
    const container = selector.querySelector('.mt-deriv-container');
    const label     = selector.querySelector('.mt-deriv-variant');
    const resetBtn  = selector.querySelector('[data-mbti-reset]');
    if (!container) return;
    let derivMap = {{}};
    try {{ derivMap = JSON.parse(container.getAttribute('data-mbti-deriv-map') || '{{}}'); }} catch(e) {{}}
    const select = (variant) => {{
      if (!['aggregate','inner','outer'].includes(variant)) return;
      const html = derivMap[variant];
      if (!html) return;
      selector.setAttribute('data-mbti-active', variant);
      container.innerHTML = html;
      if (label) label.textContent = variant;
    }};
    selector.querySelectorAll('.mt-variant').forEach(el => {{
      el.addEventListener('click', () => select(el.dataset.mbtiVariant));
      el.addEventListener('keydown', e => {{
        if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); select(el.dataset.mbtiVariant); }}
      }});
    }});
    if (resetBtn) resetBtn.addEventListener('click', () => select('aggregate'));
  }});
}})();
</script>
{types_js}
</body>
</html>
"""


CSS = """
:root {
  --paper:       oklch(97.2% 0.008 250);
  --paper-edge:  oklch(93.5% 0.010 250);
  --ink:         oklch(22% 0.018 260);
  --ink-soft:    oklch(38% 0.016 260);
  --ink-faint:   oklch(54% 0.012 260);
  --rule:        oklch(72% 0.012 250 / 0.55);
  --rule-faint:  oklch(72% 0.012 250 / 0.28);
  --accent:      oklch(50% 0.22 243);
  --accent-soft-1: oklch(50% 0.22 243 / 0.10);
  --accent-soft-2: oklch(95% 0.05 243);
}

/* ── 30 theme palettes ─────────────────────────────────────────────── */
body[data-theme="amber"]      { --accent: oklch(56% 0.17 65);  --accent-soft-1: oklch(56% 0.17 65  / 0.10); --accent-soft-2: oklch(96% 0.04 80); }
body[data-theme="indigo"]     { --accent: oklch(52% 0.22 265); --accent-soft-1: oklch(52% 0.22 265 / 0.10); --accent-soft-2: oklch(94% 0.05 265); }
body[data-theme="rose"]       { --accent: oklch(53% 0.22 10);  --accent-soft-1: oklch(53% 0.22 10  / 0.10); --accent-soft-2: oklch(96% 0.04 10); }
body[data-theme="violet"]     { --accent: oklch(52% 0.22 300); --accent-soft-1: oklch(52% 0.22 300 / 0.10); --accent-soft-2: oklch(95% 0.04 300); }
body[data-theme="sky"]        { --accent: oklch(51% 0.20 220); --accent-soft-1: oklch(51% 0.20 220 / 0.10); --accent-soft-2: oklch(95% 0.05 220); }
body[data-theme="teal"]       { --accent: oklch(51% 0.18 195); --accent-soft-1: oklch(51% 0.18 195 / 0.10); --accent-soft-2: oklch(95% 0.04 195); }
body[data-theme="cyan"]       { --accent: oklch(51% 0.18 205); --accent-soft-1: oklch(51% 0.18 205 / 0.10); --accent-soft-2: oklch(95% 0.04 205); }
body[data-theme="gold"]       { --accent: oklch(54% 0.14 85);  --accent-soft-1: oklch(54% 0.14 85  / 0.10); --accent-soft-2: oklch(97% 0.04 85); }
body[data-theme="lime"]       { --accent: oklch(52% 0.22 115); --accent-soft-1: oklch(52% 0.22 115 / 0.10); --accent-soft-2: oklch(96% 0.05 115); }
body[data-theme="fuchsia"]    { --accent: oklch(52% 0.24 330); --accent-soft-1: oklch(52% 0.24 330 / 0.10); --accent-soft-2: oklch(96% 0.05 330); }
body[data-theme="coral"]      { --accent: oklch(54% 0.18 25);  --accent-soft-1: oklch(54% 0.18 25  / 0.10); --accent-soft-2: oklch(96% 0.04 25); }
body[data-theme="crimson"]    { --accent: oklch(50% 0.24 18);  --accent-soft-1: oklch(50% 0.24 18  / 0.10); --accent-soft-2: oklch(96% 0.05 18); }
body[data-theme="plasma"]     { --accent: oklch(52% 0.28 275); --accent-soft-1: oklch(52% 0.28 275 / 0.10); --accent-soft-2: oklch(95% 0.06 275); }
body[data-theme="arctic"]     { --accent: oklch(44% 0.08 215); --accent-soft-1: oklch(44% 0.08 215 / 0.10); --accent-soft-2: oklch(97% 0.02 215); }
body[data-theme="dusk"]       { --accent: oklch(48% 0.12 310); --accent-soft-1: oklch(48% 0.12 310 / 0.10); --accent-soft-2: oklch(96% 0.03 310); }
body[data-theme="copper"]     { --accent: oklch(52% 0.13 52);  --accent-soft-1: oklch(52% 0.13 52  / 0.10); --accent-soft-2: oklch(96% 0.03 52); }
body[data-theme="forest"]     { --accent: oklch(48% 0.20 145); --accent-soft-1: oklch(48% 0.20 145 / 0.10); --accent-soft-2: oklch(95% 0.05 145); }
body[data-theme="lavender"]   { --accent: oklch(50% 0.10 285); --accent-soft-1: oklch(50% 0.10 285 / 0.10); --accent-soft-2: oklch(97% 0.02 285); }
body[data-theme="sakura"]     { --accent: oklch(52% 0.10 350); --accent-soft-1: oklch(52% 0.10 350 / 0.10); --accent-soft-2: oklch(97% 0.02 350); }
body[data-theme="neon"]       { --accent: oklch(48% 0.28 130); --accent-soft-1: oklch(48% 0.28 130 / 0.10); --accent-soft-2: oklch(96% 0.07 130); }
body[data-theme="blurple"]    { --accent: oklch(50% 0.22 243); --accent-soft-1: oklch(50% 0.22 243 / 0.10); --accent-soft-2: oklch(95% 0.05 243); }
body[data-theme="catppuccin"] { --accent: oklch(52% 0.14 267); --accent-soft-1: oklch(52% 0.14 267 / 0.10); --accent-soft-2: oklch(96% 0.03 267); }
body[data-theme="dracula"]    { --accent: oklch(52% 0.22 326); --accent-soft-1: oklch(52% 0.22 326 / 0.10); --accent-soft-2: oklch(96% 0.04 326); }
body[data-theme="nord"]       { --accent: oklch(46% 0.09 213); --accent-soft-1: oklch(46% 0.09 213 / 0.10); --accent-soft-2: oklch(97% 0.02 213); }
body[data-theme="gruvbox"]    { --accent: oklch(52% 0.16 70);  --accent-soft-1: oklch(52% 0.16 70  / 0.10); --accent-soft-2: oklch(97% 0.04 70); }
body[data-theme="solarized"]  { --accent: oklch(50% 0.15 198); --accent-soft-1: oklch(50% 0.15 198 / 0.10); --accent-soft-2: oklch(97% 0.03 198); }
body[data-theme="mono"]       { --accent: oklch(22% 0 0);      --accent-soft-1: oklch(22% 0 0     / 0.10); --accent-soft-2: oklch(94% 0 0); }
body[data-theme="warmslate"]  { --accent: oklch(42% 0.006 40); --accent-soft-1: oklch(42% 0.006 40/ 0.10); --accent-soft-2: oklch(95% 0.004 40); }
body[data-theme="coolslate"]  { --accent: oklch(42% 0.006 240);--accent-soft-1: oklch(42% 0.006 240/0.10); --accent-soft-2: oklch(95% 0.004 240); }
body[data-theme="amoled"]     { --accent: oklch(22% 0 0);      --accent-soft-1: oklch(22% 0 0     / 0.12); --accent-soft-2: oklch(90% 0 0); }

* { box-sizing: border-box; }

html, body {
  margin: 0;
  min-height: 100vh;
  background:
    radial-gradient(ellipse 80% 50% at 50% 0%, oklch(100% 0 0 / 0.05) 0%, transparent 100%),
    var(--paper-edge);
  color: var(--ink);
  font-family: "Newsreader", serif;
  font-size: 16px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

/* Grain texture — fixed so it never repaints on scroll */
body::before {
  content: '';
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: -1;
  opacity: 0.04;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.75' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  background-size: 200px 200px;
}

.page {
  position: relative;
  z-index: 0;
  max-width: 1080px;
  margin: 0 auto;
  background: var(--paper);
  padding: 64px 56px 120px;
  box-shadow: 0 30px 80px -40px oklch(20% 0.02 60 / 0.35),
              0 2px 0 var(--paper-edge);
  border-left: 1px solid var(--paper-edge);
  border-right: 1px solid var(--paper-edge);
}

/* ========== View bar ============================================== */

.view-bar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--paper);
  border-bottom: 1px solid var(--rule);
  display: flex;
  gap: 0;
  align-items: stretch;
  margin-bottom: 56px;
}

.view-tab {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 12px 28px 14px;
  border: none;
  border-bottom: 2px solid transparent;
  background: none;
  cursor: pointer;
  font-family: "Outfit", sans-serif;
  text-align: left;
  transition: border-color 0.15s;
  margin-bottom: -1px;
}

.view-tab-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-faint);
  letter-spacing: 0.01em;
  transition: color 0.15s;
}

.view-tab-sub {
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-faint);
  opacity: 0.65;
  transition: color 0.15s, opacity 0.15s;
}

.view-tab:hover .view-tab-label { color: var(--ink); }
.view-tab:hover { border-bottom-color: var(--rule); }

.view-tab.active { border-bottom-color: var(--accent); }
.view-tab.active .view-tab-label { color: var(--ink); }
.view-tab.active .view-tab-sub   { color: var(--accent); opacity: 1; }

.view-tab[data-available="false"] { opacity: 0.42; cursor: default; }

/* ========== Panel transition ====================================== */

@keyframes panel-in {
  from { opacity: 0; transform: translateY(7px); }
  to   { opacity: 1; transform: translateY(0); }
}
.view-panel[hidden]        { display: none; }
.view-panel.panel-entering { animation: panel-in 0.22s ease-out both; }

/* ========== Tagline flash on tab switch =========================== */

@keyframes tagline-flash {
  from { opacity: 0; transform: translateY(-4px); }
  to   { opacity: 1; transform: translateY(0); }
}
.tagline-flash { animation: tagline-flash 0.35s ease-out both; }

/* ========== Section reveal on scroll ============================== */

@keyframes section-reveal {
  from { opacity: 0; transform: translateY(16px); }
  to   { opacity: 1; transform: translateY(0); }
}
section.study.revealed {
  animation: section-reveal 0.5s ease-out both;
}
/* Stagger SVG charts so they feel drawn, not dumped */
section.study.revealed .func-radar   { animation: section-reveal 0.6s 0.12s ease-out both; }
section.study.revealed .type-grid    { animation: section-reveal 0.5s 0.06s ease-out both; }
section.study.revealed .answer-dist  { animation: section-reveal 0.5s 0.04s ease-out both; }
section.study.revealed .axis-quads   { animation: section-reveal 0.55s 0.08s ease-out both; }
/* Axis quadrant dot travels from centre to its coordinate on reveal */
.quad-dot { transform: translate(var(--tx, 0px), var(--ty, 0px)); }
section.study.revealed .quad-dot {
  transform: translate(0px, 0px);
  transition: transform 0.9s 0.25s cubic-bezier(0.34, 1.2, 0.64, 1);
}
/* Radar polygon draws in with a grow + fade */
@keyframes radar-emerge {
  from { opacity: 0; transform: scale(0.4); }
  to   { opacity: 1; transform: scale(1); }
}
@keyframes dot-appear {
  from { opacity: 0; transform: scale(0); }
  to   { opacity: 1; transform: scale(1); }
}
/* 6-axis behavioral radar (base analysis) */
section.study.revealed .radar .radar-fill {
  transform-origin: 50% 50%;
  transform-box: fill-box;
  animation: radar-emerge 1.6s 0.15s cubic-bezier(0.34, 1.3, 0.64, 1) both;
}
section.study.revealed .radar .radar-dot {
  transform-origin: 50% 50%;
  transform-box: fill-box;
  animation: dot-appear 0.45s 1.0s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}
/* 4-spoke function radar (self-assessment) */
section.study.revealed .func-radar polygon {
  transform-origin: 50% 50%;
  transform-box: fill-box;
  animation: radar-emerge 1.6s 0.3s cubic-bezier(0.34, 1.3, 0.64, 1) both;
}
section.study.revealed .func-radar .func-radar-dot {
  transform-origin: 50% 50%;
  transform-box: fill-box;
  animation: radar-emerge 1.6s 0.3s cubic-bezier(0.34, 1.3, 0.64, 1) both;
}
/* Axis bars grow from left */
@keyframes bar-grow {
  from { transform: scaleX(0); }
  to   { transform: scaleX(1); }
}
section.study.revealed 
/* ========== Section jump dropdown ================================= */

.jump-wrap {
  position: relative;
  display: flex;
  align-items: center;
  padding: 0 20px 0 0;
  flex-shrink: 0;
  /* Push to the far right of the view-bar flex container so the Sections
     dropdown sits at the top-right rather than floating next to the tabs. */
  margin-left: auto;
}
.jump-wrap[hidden] { display: none; }
.jump-trigger {
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-soft);
  background: none;
  border: 1px solid var(--rule-faint);
  border-radius: 4px;
  cursor: pointer;
  padding: 5px 10px;
  line-height: 1;
  transition: color 0.12s, border-color 0.12s;
  user-select: none;
  display: flex;
  align-items: center;
  gap: 6px;
}
.jump-trigger:hover { color: var(--ink); border-color: var(--rule); }
.jump-chevron {
  font-size: 8px;
  opacity: 0.6;
  transition: transform 0.15s;
}
.jump-trigger[aria-expanded="true"] .jump-chevron { transform: rotate(180deg); }
.jump-list {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  background: var(--paper);
  border: 1px solid var(--rule);
  border-radius: 6px;
  min-width: 180px;
  padding: 6px 0;
  box-shadow: 0 12px 32px -8px oklch(0% 0 0 / 0.28);
  z-index: 200;
}
.jump-list[hidden] { display: none; }
.jump-item {
  display: block;
  width: 100%;
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-soft);
  background: none;
  border: none;
  padding: 9px 18px;
  cursor: pointer;
  text-align: left;
  transition: color 0.1s, background 0.1s;
  white-space: nowrap;
}
.jump-item:hover {
  color: var(--ink);
  background: var(--accent-soft-1);
}

/* ========== Scroll-to-top button ================================== */

.scroll-top {
  position: fixed;
  bottom: 28px;
  right: 24px;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--paper);
  border: 1px solid var(--rule);
  color: var(--ink-soft);
  font-size: 17px;
  line-height: 1;
  cursor: pointer;
  box-shadow: 0 4px 18px -6px oklch(0% 0 0 / 0.22);
  transition: border-color 0.12s, color 0.12s, transform 0.12s;
  z-index: 50;
}
.scroll-top:hover {
  border-color: var(--accent);
  color: var(--accent);
  transform: translateY(-2px);
}
.scroll-top[hidden] { display: none; }

/* ========== Null state ============================================ */

.null-panel:not([hidden]) {
  display: flex;
}
.null-state {
  max-width: 440px;
  margin: 96px auto 80px;
  text-align: center;
}
.null-dash {
  font-family: "Fraunces", serif;
  font-size: 80px;
  line-height: 1;
  color: var(--rule);
  margin-bottom: 28px;
  letter-spacing: -0.04em;
}
.null-title {
  font-family: "Fraunces", serif;
  font-weight: 420;
  font-variation-settings: "opsz" 48;
  font-size: 30px;
  letter-spacing: -0.02em;
  color: var(--ink);
  margin: 0 0 18px;
}
.null-reason {
  font-size: 16px;
  line-height: 1.6;
  color: var(--ink-soft);
  margin: 0 0 12px;
}
.null-suggestion {
  font-family: "Newsreader", serif;
  font-style: italic;
  font-size: 15px;
  color: var(--ink-faint);
  margin: 0;
}

/* ========== Hero ================================================== */

.hero {
  padding-bottom: 56px;
  border-bottom: 1px solid var(--rule);
  margin-bottom: 48px;
}
.hero-grid { display: grid; grid-template-columns: 1fr; gap: 28px; }
.hero-meta {
  display: flex;
  justify-content: space-between;
  font-family: "Outfit", sans-serif;
  font-size: 11px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-faint);
  padding-bottom: 20px;
  border-bottom: 1px solid var(--rule-faint);
}
.hero-main { position: relative; padding: 8px 0; }
.type-code {
  font-family: "Outfit", sans-serif;
  font-size: 13px;
  letter-spacing: 0.32em;
  color: var(--accent);
  margin-bottom: 18px;
}
.hero-name {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 96, "SOFT" 40, "wght" 420;
  font-size: clamp(60px, 9.4vw, 128px);
  line-height: 0.86;
  letter-spacing: -0.03em;
  margin: 0 0 10px;
  color: var(--ink);
}
.type-name {
  font-family: "Newsreader", serif;
  font-style: italic;
  font-optical-sizing: auto;
  font-size: clamp(30px, 4vw, 48px);
  color: var(--ink-soft);
  margin-bottom: 24px;
  display: flex;
  align-items: baseline;
  gap: 14px;
  flex-wrap: wrap;
}
.types-btn {
  font-family: "Outfit", sans-serif;
  font-style: normal;
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-faint);
  background: none;
  border: 1px solid var(--rule-faint);
  border-radius: 2px;
  padding: 4px 9px 5px;
  cursor: pointer;
  white-space: nowrap;
  align-self: center;
  transition: color 0.12s, border-color 0.12s;
}
.types-btn:hover {
  color: var(--accent);
  border-color: var(--accent);
}
.tagline {
  font-size: 18px;
  line-height: 1.5;
  max-width: 620px;
  color: var(--ink-soft);
  margin: 0;
  font-weight: 400;
}
.hero-stats {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 24px;
  margin: 36px 0 0;
  padding-top: 24px;
  border-top: 1px solid var(--rule-faint);
  font-family: "Outfit", sans-serif;
  font-size: 12px;
}
.hero-stats dt {
  color: var(--ink-faint);
  font-size: 10px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  margin-bottom: 6px;
}
.hero-stats dd { margin: 0; color: var(--ink); font-size: 14px; font-weight: 500; }

/* ========== Section grid ========================================== */

.study {
  display: grid;
  grid-template-columns: 120px 1fr;
  gap: 48px;
  padding: 48px 0;
  border-top: 1px solid var(--rule-faint);
}

/* First section in each view panel has no top border */
.study-first { border-top: none; padding-top: 0; }

/* §Thread Signature — bordered container with subtle accent tint + left stripe.
   Makes §1 visually distinct from the flat sections below (ERI, Attachment, etc.). */
.study-threads {
  border-top: none;
  padding: 40px clamp(24px, 3vw, 40px) 48px clamp(28px, 3.2vw, 44px);
  background: color-mix(in oklch, var(--accent-soft-1) 50%, var(--paper));
  border: 1px solid color-mix(in oklch, var(--accent-soft-1) 80%, var(--rule-faint));
  border-left: 3px solid var(--accent);
  border-radius: 14px;
  box-shadow: 0 24px 80px -60px color-mix(in oklch, var(--accent) 40%, transparent);
  margin: 48px 0;
}
.study-threads > .margin-note .section-num { color: var(--accent); }
.study-threads > .margin-note .section-kicker { color: var(--accent); opacity: 0.82; }

.margin-note {
  position: sticky;
  top: 68px;
  z-index: 2;
  align-self: start;
  font-family: "Outfit", sans-serif;
}
.section-num {
  font-family: "Fraunces", serif;
  font-weight: 380;
  font-variation-settings: "opsz" 48, "SOFT" 80, "wght" 380;
  font-size: 52px;
  line-height: 0.9;
  color: var(--accent);
  letter-spacing: -0.03em;
  margin-bottom: 8px;
}
.section-kicker {
  font-size: 10px;
  letter-spacing: 0.24em;
  text-transform: uppercase;
  color: var(--ink-faint);
  margin-bottom: 20px;
}
.margin-body {
  font-family: "Newsreader", serif;
  font-style: italic;
  font-size: 14.5px;
  line-height: 1.62;
  color: var(--ink-soft);
  padding-right: 8px;
  border-left: 1px solid var(--rule);
  padding-left: 14px;
  margin-top: 18px;
}
.section-title {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 60, "SOFT" 60, "wght" 420;
  font-size: clamp(32px, 3.8vw, 46px);
  letter-spacing: -0.02em;
  line-height: 0.95;
  margin: 0 0 22px;
  color: var(--ink);
}

/* ========== Prose ================================================= */

.prose {
  font-family: "Newsreader", serif;
  font-size: 17px;
  line-height: 1.65;
  color: var(--ink);
  margin: 0 0 14px;
  hanging-punctuation: first last;
  text-wrap: pretty;
}
.prose.conclusion-close {
  border-top: 1px solid var(--ink);
  padding-top: 26px;
  margin-top: 8px;
}
.prose.drop-cap::first-letter {
  font-family: "Fraunces", serif;
  font-weight: 440;
  font-variation-settings: "opsz" 96, "SOFT" 60;
  float: left;
  font-size: 74px;
  line-height: 0.82;
  padding: 10px 14px 0 0;
  color: var(--accent);
}
.caption {
  font-family: "Newsreader", serif;
  font-style: italic;
  font-size: 15px;
  color: var(--ink-soft);
  max-width: 62ch;
  margin-top: 20px;
}

/* ========== Cognitive stack ======================================= */

.stack { list-style: none; padding: 0; margin: 0; }
.stack-item {
  display: grid;
  grid-template-columns: 64px 180px 1fr;
  gap: 28px;
  padding: 22px 0;
  border-top: 1px solid var(--rule-faint);
  align-items: baseline;
}
.stack-item:first-child { border-top: 1px solid var(--ink); }
.stack-item:last-child  { border-bottom: 1px solid var(--rule-faint); }
.stack-index { font-family: "Outfit", sans-serif; font-size: 13px; color: var(--accent); letter-spacing: 0.08em; }
.stack-position { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--accent); margin-bottom: 6px; }
.stack-name { font-family: "Fraunces", serif; font-weight: 500; font-size: 26px; letter-spacing: -0.015em; color: var(--ink); }
.stack-code { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.15em; text-transform: uppercase; color: var(--ink-faint); margin-top: 5px; }
.stack-desc { margin: 0; font-size: 16px; line-height: 1.6; color: var(--ink-soft); max-width: 60ch; }

/* ========== Radar ================================================= */

.radar-wrap {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 0;
  background: var(--paper);
  margin-bottom: 8px;
}
.radar { width: 100%; height: auto; }
.radar-label { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; fill: var(--ink-soft); }
.radar-value { font-family: "Fraunces", serif; font-size: 18px; font-weight: 500; fill: var(--accent); }
.radar-fill  { fill: var(--accent-soft-1); stroke: var(--accent); }
.radar-dot   { fill: var(--accent); }

/* ========== MBTI bipolar axes ===================================== */

/* ========== Axis evidence (MBTI quiz deposition) ================== */

.axis-evidence { display: grid; gap: 44px; }
.ax-block { break-inside: avoid; }
.ax-header {
  display: grid;
  grid-template-columns: 48px 52px 1fr auto;
  align-items: baseline;
  gap: 18px;
  padding: 14px 0 18px;
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--rule-faint);
  margin-bottom: 22px;
}
.ax-kicker    { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--ink-faint); }
.ax-pole      { font-family: "Fraunces", serif; font-weight: 500; font-size: 40px; line-height: 1; letter-spacing: -0.02em; color: var(--accent); }
.ax-pole-name { font-family: "Fraunces", serif; font-weight: 420; font-style: italic; font-size: 22px; letter-spacing: -0.01em; color: var(--ink); }
.ax-score     { font-family: "JetBrains Mono", monospace; font-size: 13px; letter-spacing: 0.06em; color: var(--ink-soft); }

.ax-lines  { list-style: none; padding: 0; margin: 0; display: grid; gap: 26px; }
.ax-line   { break-inside: avoid; padding-left: 4px; }
.ax-rating { display: flex; align-items: center; gap: 14px; margin-bottom: 10px; }
.ax-dots   { display: inline-flex; gap: 5px; }
.ax-dot    { width: 8px; height: 8px; border-radius: 50%; background: transparent; border: 1px solid var(--rule); display: inline-block; }
.ax-dot.on { background: var(--accent); border-color: var(--accent); }
.ax-rating-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); }
.ax-statement {
  font-family: "Newsreader", serif;
  font-size: 21px;
  line-height: 1.35;
  color: var(--ink);
  margin: 0 0 8px;
  max-width: 58ch;
  text-wrap: balance;
  border-left: 2px solid var(--accent);
  padding-left: 18px;
}
.ax-gloss  { font-family: "Newsreader", serif; font-style: italic; font-size: 15.5px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 0 20px; max-width: 60ch; }

/* ========== Vignettes (four rooms) ================================ */

.vignettes { display: grid; grid-template-columns: 1fr 1fr; gap: 56px 64px; padding-top: 8px; }
.vignette  { position: relative; break-inside: avoid; }
.vignette-body { margin: 0; font-family: "Newsreader", serif; font-size: 17px; line-height: 1.55; color: var(--ink); max-width: 46ch; }

/* ========== Shadow loop (reuses .case + .field-list) ============== */

.shadow-loop { border-top: 1px solid var(--ink); }
.shadow-loop h3 { color: var(--ink); font-style: italic; font-variation-settings: "opsz" 60, "SOFT" 80, "wght" 440; }

/* ========== Type grid ============================================= */

.type-grid { width: 100%; height: auto; display: block; }
.tg-code { font-family: "Outfit", sans-serif; font-size: 13px; font-weight: 600; letter-spacing: 0.06em; }
.tg-name { font-family: "Outfit", sans-serif; font-size: 9px; letter-spacing: 0.12em; text-transform: uppercase; opacity: 0.72; }

/* ========== Answer distribution =================================== */

.answer-dist { width: 100%; height: auto; display: block; }
.adist-label { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase; fill: var(--ink-faint); }
.adist-r1 { fill: oklch(52% 0.12 25); }
.adist-r2 { fill: oklch(68% 0.05 30); }
.adist-r3 { fill: var(--rule-faint); }
.adist-r4 { fill: color-mix(in oklch, var(--accent) 42%, var(--paper)); }
.adist-r5 { fill: var(--accent); }
.adist-leg { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.08em; fill: var(--ink-faint); }
.tg-group  { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase; fill: var(--ink-faint); }

/* ========== Function radar ======================================== */

.func-radar { width: 100%; height: auto; display: block; }
.radar-func { font-family: "Fraunces", serif; font-size: 20px; font-weight: 500; fill: var(--ink); }
.radar-pos-lbl { font-family: "Outfit", sans-serif; font-size: 9px; letter-spacing: 0.16em; text-transform: uppercase; fill: var(--ink-faint); }

/* ========== Axis quadrants ======================================== */

.axis-quads { width: 100%; height: auto; display: block; }
.quad-title { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; fill: var(--ink-faint); }
.quad-axis-lbl { font-family: "Outfit", sans-serif; font-size: 10px; font-weight: 500; letter-spacing: 0.10em; fill: var(--ink-soft); }

/* ========== Divergences (self-assessment tab) ===================== */

.divg-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 52px; }
.divg-item { border-top: 1px solid var(--ink); padding-top: 20px; }
.divg-num  { font-family: "JetBrains Mono", monospace; font-size: 11px; letter-spacing: 0.10em; color: var(--ink-faint); margin-bottom: 4px; }
.divg-axis { font-family: "Fraunces", serif; font-size: 28px; font-weight: 500; font-style: italic; letter-spacing: -0.01em; color: var(--accent); margin-bottom: 22px; }
.divg-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 36px; margin-bottom: 22px; }
.divg-col-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 10px; }
.divg-mbti .divg-col-label { color: var(--accent); }
.divg-col p { font-family: "Newsreader", serif; font-size: 17px; line-height: 1.55; color: var(--ink-soft); margin: 0; }
.divg-interp { font-family: "Newsreader", serif; font-size: 18.5px; line-height: 1.6; color: var(--ink); margin: 0 0 14px; }
.divg-evidence { font-family: "Newsreader", serif; font-style: italic; font-size: 15.5px; line-height: 1.55; color: var(--ink-soft); margin: 20px 0 0; border-left: 2px solid var(--rule); padding-left: 18px; }

/* ========== Ledger (strengths & blind spots) ====================== */

.ledger { list-style: none; padding: 0; margin: 0; counter-reset: ledger; column-count: 2; column-gap: 48px; }
.ledger-item { break-inside: avoid; padding: 22px 0; counter-increment: ledger; border-top: 1px solid var(--rule-faint); }
.ledger-item:first-child { border-top: 1px solid var(--ink); }
.ledger-item h3 {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 22px;
  line-height: 1.15;
  letter-spacing: -0.01em;
  margin: 0 0 12px;
  color: var(--ink);
  position: relative;
  padding-left: 40px;
}
.ledger-item h3::before {
  content: counter(ledger, decimal-leading-zero);
  position: absolute;
  left: 0; top: 4px;
  font-family: "Outfit", sans-serif;
  font-size: 11px; font-weight: 500;
  letter-spacing: 0.12em;
  color: var(--accent);
}
.ledger-shadow h3::before { color: var(--accent); }
.ledger-shadow h3 { color: var(--ink); }
.ledger-item p { font-size: 15.5px; line-height: 1.6; margin: 0; color: var(--ink-soft); }

/* Collapsible ledger variant (ABTI Character section). Each item is a
   <details> element; the title is always visible, body + remediation reveal
   on click. Chevron rotates on open via CSS only. */
.ledger-collapsible > details.ledger-item {
  display: block;
  cursor: default;
}
.ledger-collapsible > details.ledger-item > summary.ledger-summary {
  list-style: none; cursor: pointer;
  margin: 0; padding: 0;
  display: flex; align-items: flex-start; gap: 14px;
  transition: color 0.15s ease;
}
.ledger-collapsible > details.ledger-item > summary.ledger-summary::-webkit-details-marker {
  display: none;
}
.ledger-collapsible > details.ledger-item > summary.ledger-summary > h3 {
  flex: 1; margin: 0;
}
.ledger-collapsible > details.ledger-item > summary.ledger-summary:hover > h3 {
  color: var(--accent);
}
.ledger-chevron {
  font-family: "JetBrains Mono", monospace; font-size: 14px;
  color: var(--ink-soft);
  transition: transform 0.18s ease;
  opacity: 0.6;
  margin-top: 8px;
  flex-shrink: 0;
}
.ledger-collapsible > details.ledger-item[open] .ledger-chevron {
  transform: rotate(180deg); opacity: 1; color: var(--accent);
}
.ledger-body {
  margin-top: 14px;
  padding-left: 40px;
  animation: ledger-reveal 0.22s ease-out;
}
@keyframes ledger-reveal {
  from { opacity: 0; transform: translateY(-4px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* ========== Subsection headings (within merged sections) ========= */

.subsection-head {
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.20em;
  text-transform: uppercase;
  color: var(--ink-faint);
  margin: 52px 0 0;
  padding-top: 24px;
  border-top: 1px solid var(--rule-faint);
}
.subsection-head:first-child,
.detail-head { border-top: none; padding-top: 0; margin-top: 36px; }

/* Ledger that follows a subsection-head — suppress the opening bold rule */
.ledger-follow .ledger-item:first-child { border-top: 1px solid var(--rule-faint); }

/* field-list inside a merged context section — suppress the opening bold rule */
.field-list-nosep { margin-top: 8px; }
.field-list-nosep .field:first-child { border-top: 1px solid var(--rule-faint); }

/* ========== Remediation blocks (under each blind-spot / shadow) ========= */

.ledger-remediation {
  margin-top: 14px;
  padding: 12px 14px 13px 16px;
  background: var(--rule-faint);
  border-left: 2px solid var(--accent);
  border-radius: 0 4px 4px 0;
  break-inside: avoid;
}
.ledger-remediation-label {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--accent);
  font-weight: 700;
  margin-bottom: 6px;
}
.ledger-remediation p {
  font-size: 14px !important;
  line-height: 1.55 !important;
  color: var(--ink) !important;
  margin: 0;
}

/* ========== Origins section (Reflected-Self only) ======================= */

/* ========== MBTI translation contexts (inner/outer split cards) ========= */

.mt-contexts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin: 18px 0 6px;
}
.mt-context {
  padding: 14px 16px;
  border: 1px solid var(--rule-faint);
  border-radius: 6px;
  background: var(--paper-2, rgba(255,255,255,0.02));
}

/* Clickable MBTI variant targets — aggregate header + inner/outer cards. */
.mt-variant {
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, box-shadow 0.15s;
  outline: none;
}
.mt-variant:hover { border-color: var(--rule); }
.mt-variant:focus-visible { box-shadow: 0 0 0 2px var(--accent-soft-1); }
.mt-variant-aggregate {
  padding: 12px 16px;
  margin-bottom: 14px;
  border: 1px solid transparent;
  border-radius: 8px;
}
.mt-variant-label {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px; letter-spacing: 0.22em; text-transform: uppercase;
  color: var(--ink-faint);
  font-weight: 600;
  margin-bottom: 6px;
}
.mt-variant-code { margin: 0; }
/* Active-variant highlight driven by the parent's data-mbti-active attribute */
.mt-selector[data-mbti-active="aggregate"] .mt-variant[data-mbti-variant="aggregate"],
.mt-selector[data-mbti-active="inner"]     .mt-variant[data-mbti-variant="inner"],
.mt-selector[data-mbti-active="outer"]     .mt-variant[data-mbti-variant="outer"] {
  border-color: var(--accent);
  background: var(--accent-soft-1);
  box-shadow: 0 0 0 1px var(--accent);
}
.mt-deriv-label {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px; letter-spacing: 0.22em; text-transform: uppercase;
  color: var(--ink-faint);
  font-weight: 600;
  margin: 22px 0 10px;
  padding-top: 18px;
  border-top: 1px solid var(--rule-faint);
  display: flex; align-items: baseline; gap: 12px;
}
.mt-deriv-label .mt-deriv-variant { color: var(--accent); font-weight: 700; }
.mt-deriv-reset {
  margin-left: auto;
  background: none;
  border: 1px solid var(--rule);
  border-radius: 4px;
  padding: 4px 10px;
  font-family: "Outfit", sans-serif;
  font-size: 9.5px; letter-spacing: 0.14em; text-transform: uppercase;
  font-weight: 600;
  color: var(--ink-soft);
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}
.mt-deriv-reset:hover { color: var(--accent); border-color: var(--accent); }

/* Aggregate block — static (non-clickable) in the new design */
.mt-variant-static { padding: 12px 16px; margin-bottom: 14px; border: 1px dashed var(--rule-faint); border-radius: 8px; background: var(--paper); }
.mt-context-label {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--ink-faint);
  font-weight: 600;
  margin-bottom: 8px;
}
.mt-context-code {
  font-family: "Newsreader", serif;
  font-size: 22px;
  color: var(--ink);
  margin-bottom: 4px;
}
.mt-context-code strong {
  color: var(--accent);
  letter-spacing: 0.04em;
  margin-right: 8px;
}
.mt-context-name {
  font-style: italic;
  color: var(--ink-soft);
  font-size: 16px;
}
.mt-context-conf {
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-faint);
}
@media (max-width: 720px) {
  .mt-contexts { grid-template-columns: 1fr; }
}

.origins-grid {
  display: grid;
  gap: 22px;
  padding-top: 4px;
}
.origin-card {
  padding: 20px 22px;
  border: 1px solid var(--rule-faint);
  border-radius: 6px;
  background: var(--paper-2, rgba(255,255,255,0.02));
  break-inside: avoid;
}
.origin-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 18px;
  margin-bottom: 10px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--rule-faint);
}
.origin-pattern {
  font-family: "Fraunces", serif;
  font-size: 18px;
  font-weight: 500;
  line-height: 1.3;
  color: var(--ink);
  margin: 0;
  letter-spacing: -0.005em;
}
.origin-conf-pct {
  font-family: "JetBrains Mono", monospace;
  font-weight: 500;
  opacity: 0.8;
  letter-spacing: 0.02em;
  margin-left: 1px;
}
.origin-conf {
  font-family: "Outfit", sans-serif;
  font-size: 9px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  padding: 3px 9px 4px;
  border-radius: 10px;
  flex-shrink: 0;
  font-weight: 600;
  white-space: nowrap;
}
.origin-conf-high {
  background: var(--accent-soft, rgba(255,255,255,0.08));
  color: var(--accent);
  border: 1px solid var(--accent);
}
.origin-conf-moderate {
  background: rgba(255,255,255,0.04);
  color: var(--ink-soft);
  border: 1px solid var(--rule-faint);
}
.origin-conf-low {
  background: transparent;
  color: var(--ink-faint);
  border: 1px dashed var(--rule-faint);
}
.origin-hypothesis {
  font-size: 15px;
  line-height: 1.6;
  color: var(--ink-soft);
  margin: 0;
}
.origin-alts {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed var(--rule-faint);
}
.origin-alts summary {
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-faint);
  cursor: pointer;
  user-select: none;
  padding: 4px 0;
  list-style: none;
  transition: color 180ms ease;
}
.origin-alts summary::-webkit-details-marker { display: none; }
.origin-alts summary::before {
  content: "›";
  display: inline-block;
  margin-right: 8px;
  transition: transform 180ms ease;
}
.origin-alts[open] summary::before { transform: rotate(90deg); }
.origin-alts summary:hover { color: var(--accent); }
.origin-alts[open] summary { color: var(--accent); }
.origin-alt {
  padding: 12px 0 4px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.origin-alt + .origin-alt {
  border-top: 1px solid var(--rule-faint);
  padding-top: 14px;
  margin-top: 8px;
}
.origin-alt p {
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--ink-soft);
  margin: 0;
}
.origin-alt .origin-conf { align-self: flex-start; }
.origin-grounding {
  margin-top: 14px;
  padding-top: 10px;
  border-top: 1px solid var(--rule-faint);
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--ink-faint);
  font-family: "JetBrains Mono", monospace;
  letter-spacing: 0.01em;
}
.origin-grounding-label {
  display: inline-block;
  margin-right: 8px;
  color: var(--accent);
  font-family: "Outfit", sans-serif;
  font-size: 9px;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  font-weight: 600;
}

@media (max-width: 720px) {
  .origin-head { flex-direction: column; align-items: flex-start; gap: 8px; }
  .origin-pattern { font-size: 16px; }
}

/* ========== Dimension bar chart (base analysis Architecture §) === */

.dim-bars { width: 100%; height: auto; display: block; margin-top: 16px; }
.dim-lbl  { font-family: "Outfit", sans-serif; font-size: 11.5px; fill: var(--ink-soft); letter-spacing: 0.04em; }
.dim-score { font-family: "JetBrains Mono", monospace; font-size: 12px; font-weight: 600; fill: var(--ink-soft); }
.dim-fill  { fill: var(--accent); opacity: 0.72; }

section.study.revealed .dim-fill {
  transform-origin: left center;
  transform-box: fill-box;
  animation: bar-grow 0.9s 0.15s ease-out both;
}

/* ========== Combined frames chart (combined tab §3) ============== */

.combined-frames { width: 100%; height: auto; display: block; }
.cf-head  { font-family: "Outfit", sans-serif; font-size: 9px; letter-spacing: 0.20em; text-transform: uppercase; fill: var(--ink-faint); }
.cf-lbl   { font-family: "Outfit", sans-serif; font-size: 11px; fill: var(--ink-soft); letter-spacing: 0.03em; }
.cf-score { font-family: "JetBrains Mono", monospace; font-size: 11px; fill: var(--ink-soft); }
.cf-abti-fill { fill: var(--accent); opacity: 0.75; }
.cf-thread-fill { fill: oklch(52% 0.15 150); opacity: 0.75; }

body[data-mode="dark"] .cf-thread-fill { fill: oklch(68% 0.14 150); }

section.study.revealed .cf-abti-fill {
  transform-origin: left center;
  transform-box: fill-box;
  animation: bar-grow 0.9s 0.12s ease-out both;
}
section.study.revealed .cf-thread-fill {
  transform-origin: left center;
  transform-box: fill-box;
  animation: bar-grow 0.9s 0.22s ease-out both;
}

/* ========== Corpus stat strip ============================================ */

.stat-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  border: 1px solid var(--rule-faint);
  border-radius: 6px;
  overflow: hidden;
  margin: 40px 0 0;
}
.stat-tile {
  padding: 22px 16px 18px;
  border-right: 1px solid var(--rule-faint);
  text-align: center;
}
.stat-tile:last-child { border-right: none; }
.stat-val {
  font-family: "JetBrains Mono", monospace;
  font-size: 32px;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--ink);
  line-height: 1;
}
.stat-lbl {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-faint);
  margin-top: 8px;
}
@media (max-width: 700px) {
  .stat-strip { grid-template-columns: 1fr 1fr; }
  .stat-tile:nth-child(2) { border-right: none; }
  .stat-tile:nth-child(3) { border-top: 1px solid var(--rule-faint); }
  .stat-tile:nth-child(4) { border-top: 1px solid var(--rule-faint); }
}

/* ========== Verbatim — signature moments ================================= */

.verbatim-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
  margin-top: 4px;
}
.verbatim-fig {
  margin: 0;
  padding: 18px 20px 16px;
  border: 1px solid var(--rule);
  border-radius: 6px;
  background: transparent;
  transition: border-color 0.15s, background 0.15s;
}
.verbatim-fig:hover {
  border-color: var(--accent);
  background: oklch(from var(--accent) l c h / 0.04);
}
.verbatim-quote {
  font-family: "Fraunces", serif;
  font-size: 15px;
  font-style: italic;
  line-height: 1.5;
  color: var(--ink);
  margin: 0 0 10px;
  padding: 0;
  border: none;
}
.verbatim-quote::before { content: "\\201C"; color: var(--accent); }
.verbatim-quote::after  { content: "\\201D"; color: var(--accent); }
.verbatim-ctx {
  font-family: "Outfit", sans-serif;
  font-size: 11.5px;
  letter-spacing: 0.01em;
  color: var(--ink-soft);
  line-height: 1.45;
}
body[data-mode="dark"] .verbatim-fig { border-color: oklch(30% 0.02 250); }
body[data-mode="dark"] .verbatim-fig:hover { border-color: var(--accent); background: oklch(from var(--accent) l c h / 0.08); }

/* ========== Belief pill cloud ============================================ */

.belief-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 4px;
}
.belief-pill {
  font-family: "Outfit", sans-serif;
  font-size: 12.5px;
  letter-spacing: 0.01em;
  color: var(--ink-soft);
  background: transparent;
  border: 1px solid var(--rule);
  border-radius: 100px;
  padding: 7px 16px;
  transition: background 0.15s, color 0.15s, border-color 0.15s, box-shadow 0.15s;
  cursor: pointer;
}
.belief-pill:hover {
  background: oklch(from var(--accent) l c h / 0.08);
  border-color: var(--accent);
  color: var(--ink);
}
.belief-pill.active {
  background: var(--accent);
  color: var(--paper);
  border-color: var(--accent);
}
.belief-panels { margin-top: 12px; }
.belief-panel {
  padding: 14px 18px;
  background: oklch(from var(--accent) l c h / 0.06);
  border-left: 2px solid var(--accent);
  border-radius: 0 6px 6px 0;
  animation: belief-in 0.18s ease;
}
@keyframes belief-in {
  from { opacity: 0; transform: translateY(-4px); }
  to   { opacity: 1; transform: translateY(0); }
}
.belief-panel-body {
  font-family: "Lora", "Georgia", serif;
  font-size: 14px;
  line-height: 1.65;
  color: var(--ink);
  margin: 0;
}
body[data-mode="dark"] .belief-pill { border-color: oklch(35% 0.02 250); }
body[data-mode="dark"] .belief-pill:hover { background: oklch(from var(--accent) l c h / 0.12); border-color: var(--accent); color: var(--ink); }
body[data-mode="dark"] .belief-pill.active { background: var(--accent); border-color: var(--accent); color: var(--paper); }
body[data-mode="dark"] .belief-panel { background: oklch(from var(--accent) l c h / 0.1); }

/* ========== Growth pathway timeline ====================================== */

.growth-timeline {
  list-style: none;
  padding: 0;
  margin: 0;
  position: relative;
}
.growth-timeline::before {
  content: '';
  position: absolute;
  left: 17px;
  top: 36px;
  bottom: 36px;
  width: 1px;
  background: var(--rule-faint);
}
.gtl-step {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 20px;
  padding-bottom: 28px;
  position: relative;
}
.gtl-step:last-child { padding-bottom: 0; }
.gtl-num {
  font-family: "JetBrains Mono", monospace;
  font-size: 10px;
  font-weight: 700;
  color: var(--paper);
  background: var(--accent);
  border-radius: 50%;
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
  z-index: 1;
  letter-spacing: 0.04em;
  margin-top: 2px;
}
.gtl-content { padding-top: 4px; }
.gtl-title {
  font-family: "Fraunces", serif;
  font-size: 17px;
  font-weight: 500;
  color: var(--ink);
  margin: 0 0 5px;
  letter-spacing: -0.01em;
  line-height: 1.25;
}
.gtl-body {
  font-size: 14.5px;
  line-height: 1.6;
  color: var(--ink-soft);
  margin: 0;
}

/* ========== Combined panel: split cognitive stacks =============== */

.stack-split { display: grid; grid-template-columns: 1fr 1fr; gap: 48px; align-items: start; }
@media (max-width: 900px) { .stack-split { grid-template-columns: 1fr; gap: 0; } }
.stack-col .stack { margin-top: 12px; }

/* ========== Field list (work / relationships) ===================== */

.field-list { display: grid; gap: 0; }
.field {
  display: grid;
  grid-template-columns: 220px 1fr;
  gap: 36px;
  padding: 22px 0;
  border-top: 1px solid var(--rule-faint);
  align-items: baseline;
}
.field:first-child { border-top: 1px solid var(--ink); }
.field:last-child  { border-bottom: 1px solid var(--rule-faint); }
.field dt { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--accent); }
.field dd { margin: 0; font-size: 16px; line-height: 1.6; color: var(--ink); max-width: 62ch; }

/* ========== Beliefs =============================================== */

.beliefs { list-style: none; padding: 0; margin: 0; }
.belief-item { display: grid; grid-template-columns: 64px 1fr; gap: 24px; padding: 28px 0; border-top: 1px solid var(--rule-faint); }
.belief-item:first-child { border-top: 1px solid var(--ink); }
.belief-num { font-family: "Outfit", sans-serif; font-size: 12px; color: var(--accent); letter-spacing: 0.14em; }
.belief-principle { font-family: "Fraunces", serif; font-weight: 420; font-variation-settings: "opsz" 48, "SOFT" 60, "wght" 420; font-style: italic; font-size: 26px; line-height: 1.08; letter-spacing: -0.01em; color: var(--ink); margin-bottom: 12px; }
.belief-body p { margin: 0; font-size: 16px; line-height: 1.6; color: var(--ink-soft); max-width: 62ch; }

/* ========== Axioms (composite, combined tab) ============================ */

.axioms { list-style: none; padding: 0; margin: 0; }
.axiom-item { display: grid; grid-template-columns: 64px 1fr; gap: 24px; padding: 32px 0; border-top: 1px solid var(--rule-faint); }
.axiom-item:first-child { border-top: 1px solid var(--ink); }
.axiom-num { font-family: "Outfit", sans-serif; font-size: 12px; color: var(--accent); letter-spacing: 0.14em; padding-top: 4px; }
.axiom-principle { font-family: "Fraunces", serif; font-weight: 420; font-variation-settings: "opsz" 48, "SOFT" 60, "wght" 420; font-style: italic; font-size: 26px; line-height: 1.08; letter-spacing: -0.01em; color: var(--ink); margin-bottom: 14px; }
.axiom-main { margin: 0 0 18px; font-family: "Newsreader", serif; font-size: 16px; line-height: 1.6; color: var(--ink-soft); max-width: 64ch; }
.axiom-xframe { padding: 14px 18px; border-left: 2px solid var(--accent); background: var(--accent-soft-1); border-radius: 0 4px 4px 0; font-family: "Newsreader", serif; font-size: 15px; line-height: 1.55; color: var(--ink); max-width: 64ch; }
.axiom-xframe-tag { font-family: "Outfit", sans-serif; font-size: 9.5px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--accent); font-weight: 600; margin-right: 8px; }

/* ========== Signature moments ===================================== */

.moments { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; }
.moment { margin: 0; padding: 28px; background: color-mix(in oklch, var(--accent-soft-2) 18%, var(--paper)); border: 1px solid var(--rule-faint); border-left: 3px solid var(--accent); }
.moment-quote { font-family: "Newsreader", serif; font-size: 26px; line-height: 1.25; color: var(--ink); margin: 0 0 16px; text-wrap: balance; }
.moment-ctx { font-family: "Outfit", sans-serif; font-size: 14.5px; line-height: 1.55; color: var(--ink-soft); border-top: 1px solid var(--rule-faint); padding-top: 14px; }

/* ========== Stress list =========================================== */

.stress-list { list-style: none; padding: 0; margin: 0; }
.stress-item { display: grid; grid-template-columns: 64px 1fr; gap: 24px; padding: 28px 0; border-top: 1px solid var(--rule-faint); align-items: start; }
.stress-item:first-child { border-top: 1px solid var(--ink); }
.stress-num { font-family: "Outfit", sans-serif; font-size: 12px; letter-spacing: 0.14em; color: var(--accent); padding-top: 5px; }
.stress-item .prose { margin: 0; }

/* ========== Score tip (dot + label at end of pivot bar) ============
   Used by thread / pattern-subfactor / ERI-split / AIQ / EI bars.

   `.score-tip` is a zero-width invisible anchor positioned at
   `left: tip_pct%` of the parent bar AND spanning the full bar height
   (top:0; bottom:0) so the dot can sit centered on the bar line
   regardless of bar thickness. Dot and label are each absolute-
   positioned relative to this anchor.

   Bar containers that host a score-tip must use `overflow: visible` so
   the label can extend above the bar.
*/
.score-tip {
  position: absolute;
  top: 0; bottom: 0;
  width: 0;
  z-index: 2;
  pointer-events: none;
}
.score-tip-dot {
  position: absolute;
  top: 50%;
  left: 0;
  transform: translate(-50%, -50%);
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 2px var(--paper);
}
.score-tip-label {
  position: absolute;
  bottom: calc(100% + 4px);
  left: 0;
  transform: translateX(-50%);
  font-family: "JetBrains Mono", monospace;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink);
  font-feature-settings: "tnum";
  line-height: 1;
  white-space: nowrap;
  padding: 1px 4px;
  border-radius: 2px;
  /* No opaque background — would cover pole descriptors at the same Y. */
}
.score-tip-suffix {
  font-size: 9px;
  font-weight: 400;
  letter-spacing: 0.04em;
  color: var(--ink-faint);
  margin-left: 2px;
}
.score-tip-low .score-tip-dot { opacity: 0.72; }
/* Compact variant for thin secondary bars (inner/outer situational, pattern
   subfactors, ERI splits) — smaller dot + smaller label. */
.score-tip-compact .score-tip-label { font-size: 10.5px; padding: 0 3px; bottom: calc(100% + 3px); }
.score-tip-compact .score-tip-dot   { width: 7px; height: 7px; box-shadow: 0 0 0 1.5px var(--paper); }

/* ========== Cases ================================================= */

/* Case study cards — click-to-expand. Collapsed state shows case number,
   title, and hook (descriptor); expanded reveals the full incident field
   list (Incident / Pattern / Contradiction / Evidence / Cost / Signal). */
.cases { display: grid; gap: 20px; }
.case {
  border: 1px solid var(--rule-faint);
  border-left: 3px solid var(--accent);
  background: color-mix(in oklch, var(--accent-soft-2) 5%, var(--paper));
  padding: 0;
  border-radius: 0 6px 6px 0;
}
.case-summary {
  list-style: none;
  cursor: pointer;
  padding: 22px 26px;
  display: block;
  transition: background 0.15s ease;
}
.case-summary::-webkit-details-marker { display: none; }
.case-summary:hover {
  background: color-mix(in oklch, var(--accent-soft-2) 12%, transparent);
}
.case[open] .case-summary {
  border-bottom: 1px solid var(--rule-faint);
}
.case-summary-head {
  display: flex;
  align-items: baseline;
  gap: 14px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}
.case-num {
  font-family: "Outfit", sans-serif;
  font-size: 11px; letter-spacing: 0.2em;
  text-transform: uppercase; color: var(--accent);
  font-weight: 500;
  flex-shrink: 0;
}
.case-title {
  font-family: "Fraunces", serif;
  font-weight: 440;
  font-variation-settings: "opsz" 60, "SOFT" 50, "wght" 440;
  font-size: 24px; line-height: 1.15;
  letter-spacing: -0.012em;
  color: var(--ink);
  flex: 1;
}
.case-chevron {
  font-family: "JetBrains Mono", monospace; font-size: 14px;
  color: var(--ink-soft);
  transition: transform 0.18s ease;
  opacity: 0.6;
  flex-shrink: 0;
}
.case[open] .case-chevron {
  transform: rotate(180deg); opacity: 1; color: var(--accent);
}
.case-hook-summary {
  display: block;
  font-family: "Newsreader", serif;
  font-style: italic;
  font-size: 16px; line-height: 1.5;
  color: var(--ink-soft);
  max-width: 62ch;
}
.case-body {
  padding: 22px 26px 24px;
  animation: case-reveal 0.22s ease-out;
}
@keyframes case-reveal {
  from { opacity: 0; transform: translateY(-3px); }
  to   { opacity: 1; transform: translateY(0); }
}
.case .field-list { margin-top: 0; }
.case-body .prose:last-child { margin-bottom: 0; }

body[data-mode="dark"] .case {
  background: color-mix(in oklch, var(--accent-soft-2) 10%, var(--paper));
}

/* ========== Growth ================================================ */

.growth { list-style: none; padding: 0; margin: 0; }
.growth-item { display: grid; grid-template-columns: 72px 1fr; gap: 24px; padding: 26px 0; border-top: 1px solid var(--rule-faint); }
.growth-item:first-child { border-top: 1px solid var(--ink); }
.growth-num { font-family: "Outfit", sans-serif; font-size: 12px; letter-spacing: 0.14em; color: var(--accent); padding-top: 4px; }
.growth-body h3 { font-family: "Fraunces", serif; font-weight: 500; font-size: 22px; letter-spacing: -0.01em; margin: 0 0 10px; color: var(--ink); }
.growth-body p  { margin: 0; font-size: 15.5px; line-height: 1.6; color: var(--ink-soft); max-width: 62ch; }

/* ========== Fingerprint =========================================== */

.fingerprint-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; padding: 22px 0; border-top: 1px solid var(--ink); border-bottom: 1px solid var(--rule-faint); margin-bottom: 36px; }
.fingerprint-stats dt { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 6px; }
.fingerprint-stats dd { margin: 0; font-family: "Fraunces", serif; font-weight: 400; font-size: 22px; color: var(--ink); }
.chart-title { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--ink-faint); margin: 28px 0 14px; font-weight: 500; }
.activity-strip, .histogram { width: 100%; height: auto; display: block; }
.activity-strip-mini { width: 100%; height: auto; display: block; }
.platform-split { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 4px; }
.plat-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 10px; display: flex; justify-content: space-between; align-items: baseline; }
.plat-count { color: var(--ink); font-weight: 600; letter-spacing: 0; text-transform: none; font-size: 13px; }
.axis-tick, .axis-title { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.08em; fill: var(--ink-faint); }
.axis-title { letter-spacing: 0.18em; text-transform: uppercase; font-size: 9px; }
.hist-label  { font-family: "Outfit", sans-serif; font-size: 14px; fill: var(--ink); font-weight: 500; }
.hist-value  { font-family: "Outfit", sans-serif; font-size: 12px; fill: var(--ink); }
.hist-count  { fill: var(--ink-faint); }

/* ========== Threads (Reflected-Self) ============================== */

/* Threads section subheads (Non-situational / Situational / Signature strength) */
.threads-subhead {
  margin: 28px 0 14px;
  padding-top: 18px;
  border-top: 1px solid var(--rule-faint);
}
.threads-subhead:first-child { margin-top: 4px; padding-top: 0; border-top: none; }
.threads-subhead-title {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 20px;
  color: var(--ink);
  margin: 0 0 4px;
  letter-spacing: -0.005em;
}
.threads-subhead-caption {
  font-family: "Outfit", sans-serif;
  font-size: 13.5px;
  color: var(--ink-soft);
  line-height: 1.45;
  margin: 0 0 8px;
  max-width: 62ch;
}

/* Signature-strength subhead — capstone of the threads section */
.threads-subhead-signature {
  margin-top: 40px;
  padding-top: 26px;
  border-top: 2px solid color-mix(in oklch, var(--accent) 40%, var(--rule-faint));
}
.threads-subhead-signature .threads-subhead-title {
  font-size: 24px;
  font-variation-settings: "opsz" 48, "wght" 500;
  color: var(--accent);
}

/* Non-active-side caption under situational thread cards */
.thread-sit-caption {
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase;
  color: var(--ink-faint);
  margin-top: 4px;
  opacity: 0.72;
}

/* ── Threads view toggle — inner/outer/combined (3-way pill switcher) ─────── */
.threads-view-toggle {
  display: flex;
  gap: 6px;
  margin-bottom: 24px;
  padding: 6px;
  background: var(--paper-edge);
  border: 1px solid var(--rule-faint);
  border-radius: 10px;
}
.threads-view-btn {
  flex: 1;
  padding: 10px 14px;
  border: 1px solid transparent;
  border-radius: 7px;
  background: none;
  cursor: pointer;
  text-align: left;
  font-family: "Outfit", sans-serif;
  color: var(--ink-soft);
  transition: background 0.15s, color 0.15s, border-color 0.15s;
  display: flex; flex-direction: column; gap: 3px;
}
.threads-view-btn:hover { color: var(--ink); }
.threads-view-btn.active {
  background: var(--accent-soft-1);
  color: var(--accent);
  border-color: var(--accent);
}
.threads-view-label {
  font-size: 13px; font-weight: 600; letter-spacing: 0.01em;
}
.threads-view-sub {
  font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase;
  opacity: 0.75;
}

/* PSS visibility — Signature Strength capstone reflects the active threads view.
   All three blocks are emitted; CSS shows the one matching body[data-threads-view]. */
.pss-block { display: none; }
body[data-threads-view="inner"]    .pss-block[data-pss-mode="inner"],
body[data-threads-view="outer"]    .pss-block[data-pss-mode="outer"],
body[data-threads-view="combined"] .pss-block[data-pss-mode="combined"],
body:not([data-threads-view])      .pss-block[data-pss-mode="combined"] { display: block; }

/* Situational context readout behavior by mode:
   - Inner mode: main bar shows inner; sub-bar shows outer (the other side)
   - Outer mode: main bar shows outer; sub-bar shows inner (the other side)
   - Combined mode: main bar hidden; BOTH sub-bars shown side-by-side as the display */
.thread-situational { display: none; }
.thread-card[data-situational="true"] .thread-situational { display: block; }
body[data-threads-view="inner"] .thread-ctx-row-inner,
body[data-threads-view="outer"] .thread-ctx-row-outer,
body:not([data-threads-view]) .thread-ctx-row-outer { display: none; }
body[data-threads-view="combined"] .thread-ctx-row-inner,
body[data-threads-view="combined"] .thread-ctx-row-outer { display: grid; }
body[data-threads-view="combined"] .thread-card[data-situational="true"] .thread-score-row { display: none; }
/* In combined mode, pole labels apply to BOTH inner and outer sub-bars — keep them visible. */

/* Signature_shape badge — full-width footer with a rule above it, matching the user's sketch. */
.thread-shape-wrap {
  margin-top: 4px;
  padding-top: 10px;
  border-top: 1px dashed var(--rule-faint);
  text-align: center;
}
.thread-shape {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 99px;
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase;
  font-weight: 600;
  border: 1px solid var(--rule-faint);
  color: var(--ink-soft);
  background: var(--paper-edge);
}
.thread-shape-split       { background: var(--accent-soft-1); color: var(--accent); border-color: var(--accent); }
.thread-shape-asymmetric  { background: var(--accent-soft-1); color: var(--accent); border-color: var(--rule); }
.thread-shape-consistent  { background: var(--paper-edge); color: var(--ink-soft); }
.thread-shape-center      { background: transparent; color: var(--ink-faint); border-color: var(--rule-faint); }

.pss-row-shape {
  display: inline-block;
  padding: 1px 8px;
  margin-right: 6px;
  border-radius: 10px;
  font-family: "Outfit", sans-serif;
  font-size: 9px; letter-spacing: 0.12em; text-transform: uppercase;
  font-weight: 500;
  background: var(--paper-edge);
  color: var(--ink-soft);
  border: 1px solid var(--rule-faint);
}

.threads-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  padding-top: 4px;
}
.thread-card {
  padding: 16px 18px 18px;
  border: 1px solid var(--rule-faint);
  border-radius: 6px;
  background: var(--paper);
  break-inside: avoid;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.thread-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
}
.thread-name {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 16px;
  line-height: 1.25;
  color: var(--ink);
  margin: 0;
  letter-spacing: -0.005em;
}
.thread-confidence { flex-shrink: 0; }
.thread-score-row {
  display: block;
  padding-top: 20px; /* room for the floating score label above the tip */
}

/* Pole-label row — plain-English descriptors at each end of the bar (above it).
   Reader can tell what the score MEANS without decoding the abstract thread name. */
.thread-poles {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-top: 6px;
  margin-bottom: 6px;
  font-family: "Fraunces", "Newsreader", serif;
  font-style: italic;
  font-weight: 400;
  font-size: 14px;
  letter-spacing: -0.01em;
  color: var(--ink-soft);
  opacity: 0.9;
}
.thread-pole-low  { text-align: left; }
.thread-pole-high { text-align: right; }
.thread-score-bar {
  position: relative;
  height: 8px;
  background: var(--rule-faint);
  border-radius: 4px;
  overflow: visible;
  display: block;
}
/* Midpoint marker at 50% — visual anchor for the center-pivot fill. */
.thread-score-mid {
  position: absolute;
  top: -2px; bottom: -2px; left: 50%;
  width: 1px;
  background: var(--ink-faint);
  opacity: 0.55;
}
.thread-score-fill {
  position: absolute;
  top: 0; bottom: 0;
  background: var(--accent);
  border-radius: 4px;
  opacity: 0.82;
  transition: left 0.4s ease, width 0.4s ease;
}
.thread-score-fill-low { opacity: 0.62; }
.thread-score-label {
  font-family: "JetBrains Mono", monospace;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink);
  font-feature-settings: "tnum";
  text-align: right;
}
.thread-situational {
  margin-top: 2px;
  padding-top: 10px;
  border-top: 1px dashed var(--rule-faint);
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.thread-ctx-row {
  display: grid;
  grid-template-columns: 52px 1fr;
  gap: 10px;
  align-items: center;
  padding-top: 16px; /* room for the floating score label */
}
.thread-ctx-tag {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-faint);
  font-weight: 500;
}
.thread-ctx-val {
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
  color: var(--ink-soft);
  font-feature-settings: "tnum";
  text-align: right;
}
.thread-spread-tag {
  display: inline-block;
  align-self: flex-start;
  font-family: "Outfit", sans-serif;
  font-size: 9px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--accent);
  background: var(--accent-soft-1);
  border-radius: 2px;
  padding: 3px 8px 4px;
  font-weight: 600;
  margin-top: 2px;
}
.thread-body {
  margin: 0;
  font-family: "Newsreader", serif;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--ink-soft);
}
.thread-loads {
  margin-top: 4px;
  padding-top: 8px;
  border-top: 1px dashed var(--rule-faint);
}
.thread-loads-summary {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-faint);
  cursor: pointer;
  user-select: none;
  list-style: none;
  padding: 2px 0;
  transition: color 180ms ease;
}
.thread-loads-summary::-webkit-details-marker { display: none; }
.thread-loads-summary::before { content: "›"; margin-right: 6px; display: inline-block; transition: transform 180ms ease; }
.thread-loads[open] .thread-loads-summary::before { transform: rotate(90deg); }
.thread-loads[open] .thread-loads-summary,
.thread-loads-summary:hover { color: var(--accent); }
.thread-load-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-top: 8px;
}
.thread-load-id {
  font-family: "JetBrains Mono", monospace;
  font-size: 10px;
  letter-spacing: 0.04em;
  color: var(--ink-faint);
  background: var(--rule-faint);
  padding: 2px 6px 3px;
  border-radius: 2px;
}

section.study.revealed .thread-score-fill {
  transform-origin: left center;
  transform-box: fill-box;
  animation: bar-grow 0.8s 0.1s ease-out both;
}

@media (max-width: 720px) {
  .threads-grid { grid-template-columns: 1fr; }
  .thread-ctx-row { grid-template-columns: 44px 1fr; gap: 8px; }
}

/* ========== Inferred Patterns (tab strip) ========================= */

.patterns-wrap {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.patterns-preface {
  font-family: "Newsreader", serif;
  font-style: italic;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--ink-soft);
  margin: 0 0 6px;
  padding: 12px 16px;
  background: var(--rule-faint);
  border-left: 2px solid var(--accent);
  border-radius: 0 4px 4px 0;
}
.pattern-radio {
  position: absolute;
  opacity: 0;
  pointer-events: none;
  width: 0;
  height: 0;
}
.pattern-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-bottom: 4px;
}
.pattern-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 12px;
  border: 1px solid var(--rule-faint);
  border-radius: 4px;
  font-family: "Outfit", sans-serif;
  font-size: 11.5px;
  letter-spacing: 0.02em;
  color: var(--ink-soft);
  background: transparent;
  cursor: pointer;
  user-select: none;
  transition: color 0.15s, border-color 0.15s, background 0.15s;
}
.pattern-tab:hover {
  color: var(--ink);
  border-color: var(--rule);
}
.pattern-tab-name { font-weight: 500; }
.pattern-tab-score {
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
  font-feature-settings: "tnum";
  color: var(--ink-faint);
  opacity: 0.85;
}
.pattern-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}
.pattern-dot-high     { background: var(--accent); }
.pattern-dot-moderate { background: var(--ink-soft); opacity: 0.7; }
.pattern-dot-low      { background: transparent; border: 1px solid var(--rule); }

.pattern-panels {
  margin-top: 4px;
}
.pattern-panel {
  display: none;
  padding: 22px 24px;
  border: 1px solid var(--rule-faint);
  border-left: 2px solid var(--accent);
  border-radius: 4px;
  background: var(--paper);
}
.pattern-title {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 22px;
  letter-spacing: -0.01em;
  color: var(--ink);
  margin: 0 0 12px;
}
.pattern-score-head {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--rule-faint);
  margin-bottom: 14px;
}
.pattern-score-num {
  font-family: "Fraunces", serif;
  font-weight: 400;
  font-size: 36px;
  line-height: 1;
  color: var(--accent);
  font-feature-settings: "tnum";
}
.pattern-score-lbl {
  font-family: "Outfit", sans-serif;
  font-size: 10px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-faint);
}
.pattern-sources {
  display: inline-flex;
  gap: 6px;
  margin-left: auto;
}
.pattern-source-tag {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-faint);
  border: 1px solid var(--rule-faint);
  border-radius: 2px;
  padding: 2px 7px 3px;
}
.pattern-bell {
  margin: 8px 0 16px;
}
.pattern-bell-svg {
  width: 100%;
  height: auto;
  display: block;
}
.pattern-subfactors {
  margin-top: 8px;
  padding: 12px 14px 14px;
  background: var(--rule-faint);
  border-radius: 4px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.pattern-subfactors-head {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--accent);
  font-weight: 600;
  margin-bottom: 2px;
}
.pattern-sub-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--rule-faint);
}
.pattern-sub-row:last-child { border-bottom: none; padding-bottom: 0; }
.pattern-sub-head {
  display: grid;
  grid-template-columns: 170px 1fr;
  align-items: center;
  gap: 10px;
  padding-top: 14px; /* room for the floating score label above the dot */
}
.pattern-sub-name {
  font-family: "Outfit", sans-serif;
  font-size: 12px;
  color: var(--ink-soft);
  letter-spacing: 0.02em;
}
.pattern-sub-bar {
  position: relative;
  height: 5px;
  background: rgba(0,0,0,0.08);
  border-radius: 3px;
  overflow: visible;
  display: block;
}
.pattern-sub-mid {
  position: absolute;
  top: -2px; bottom: -2px; left: 50%;
  width: 1px;
  background: var(--ink-faint);
  opacity: 0.5;
}
.pattern-sub-fill {
  position: absolute;
  top: 0; bottom: 0;
  background: var(--accent);
  opacity: 0.75;
  border-radius: 3px;
}
.pattern-sub-fill-low { opacity: 0.55; }
.pattern-sub-val {
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
  color: var(--ink);
  font-feature-settings: "tnum";
  text-align: right;
}
.pattern-sub-ev {
  margin: 0 0 0 4px;
  font-family: "Newsreader", serif;
  font-size: 13px;
  font-style: italic;
  color: var(--ink-soft);
  line-height: 1.5;
}
.pattern-interpretation {
  margin: 16px 0 0;
  font-family: "Newsreader", serif;
  font-size: 15px;
  line-height: 1.65;
  color: var(--ink);
  max-width: 64ch;
}

/* ========== Interpretive-reading subsections (optional `hypothesis`)  = */
/* Visually-distinct block for per-section and per-item interpretive hypothesis
   fields. Same visual grammar everywhere so the reader learns the pattern:
   left accent border + muted italic label + body prose = speculation-permitted
   grounded inference, not description. Parallels §Origins styling.           */

.hypothesis-block {
  margin: 20px 0 0;
  padding: 14px 18px 14px 18px;
  border-left: 3px solid var(--accent);
  background: color-mix(in oklch, var(--accent) 4%, transparent);
  border-radius: 0 6px 6px 0;
}
.hypothesis-block.hypothesis-item {
  margin: 14px 0 0;
  padding: 10px 14px 10px 14px;
  background: color-mix(in oklch, var(--accent) 3%, transparent);
}
.hypothesis-label {
  font-family: "Outfit", sans-serif;
  font-size: 10.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--accent);
  font-style: italic;
  margin-bottom: 6px;
}
.hypothesis-body {
  margin: 0;
  font-family: "Newsreader", serif;
  font-size: 15px;
  line-height: 1.65;
  color: var(--ink);
  max-width: 64ch;
  font-style: italic;
}
.hypothesis-block.hypothesis-item .hypothesis-body {
  font-size: 14px;
}

/* ========== Inferred-pattern summary (combined tab condensed view) = */

.ips-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}
.ips-card {
  padding: 14px 16px;
  border: 1px solid var(--rule-faint);
  border-left: 2px solid var(--accent);
  border-radius: 3px;
  background: var(--paper);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ips-name {
  font-family: "Fraunces", serif;
  font-size: 15px;
  font-weight: 500;
  color: var(--ink);
  line-height: 1.25;
}
.ips-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.ips-score {
  font-family: "JetBrains Mono", monospace;
  font-size: 14px;
  font-weight: 600;
  color: var(--accent);
  font-feature-settings: "tnum";
}
.ips-caption { margin-top: 14px; }

/* ========== Weather (Reflected-Self only) ========================= */

.weather-grid {
  display: grid;
  gap: 16px;
  padding-top: 4px;
}
.weather-card {
  padding: 18px 22px;
  border-left: 2px solid var(--ink-faint);
  background: var(--paper);
  border-radius: 0 4px 4px 0;
  break-inside: avoid;
}
.weather-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 16px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--rule-faint);
  margin-bottom: 12px;
}
.weather-state {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 17px;
  line-height: 1.2;
  color: var(--ink);
  margin: 0;
  letter-spacing: -0.005em;
}
.weather-familiarity { flex-shrink: 0; }
.weather-description {
  margin: 0;
  font-family: "Newsreader", serif;
  font-size: 14.5px;
  line-height: 1.62;
  color: var(--ink-soft);
}

/* ========== Lived Context (speculative current-circumstance readings) == */
/* Visually distinct from Weather — warmer left accent, confidence pill
   anchors each card, signal-source tags render below the reading body,
   and a "Fit" grounding line closes each item. The section preface uses
   a strong visual cue so the reader understands the speculative nature. */

.lc-grid {
  display: grid;
  gap: 18px;
  padding-top: 4px;
}
.lc-card {
  padding: 20px 24px;
  border: 1px solid var(--rule-faint);
  border-left: 3px solid var(--accent);
  background: var(--paper);
  border-radius: 0 6px 6px 0;
  break-inside: avoid;
}
.lc-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 16px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--rule-faint);
  margin-bottom: 14px;
}
.lc-context {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 18px;
  line-height: 1.2;
  color: var(--ink);
  margin: 0;
  letter-spacing: -0.005em;
}
.lc-confidence { flex-shrink: 0; }
.lc-reading {
  margin: 0 0 14px;
  font-family: "Newsreader", serif;
  font-size: 15px;
  line-height: 1.65;
  color: var(--ink);
  max-width: 64ch;
}
.lc-signals {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 10px;
}
.lc-signal-tag {
  font-family: "JetBrains Mono", monospace;
  font-size: 10.5px;
  letter-spacing: 0.02em;
  color: var(--ink-faint);
  padding: 3px 8px;
  background: var(--rule-faint);
  border-radius: 2px;
}
.lc-grounding {
  margin: 0;
  font-family: "Newsreader", serif;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--ink-soft);
  font-style: italic;
}
.lc-grounding-label {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  font-style: normal;
  color: var(--accent);
  margin-right: 6px;
}

/* ========== Conjecture section (bold-speculation zone) ================ */
/* Deliberately distinct visual register — dashed border, muted accent,
   italic zone label — so the reader sees the evidence bar drop before
   reading any card. Mirrors lc-card structure with conj-* overrides. */
.conj-zone {
  padding: 4px 0 8px;
}
.conj-zone-label {
  font-family: "Outfit", sans-serif;
  font-style: italic;
  font-size: 11px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-faint);
  margin: 0 0 14px;
  padding-left: 12px;
  border-left: 2px dashed var(--ink-faint);
}
.conj-grid {
  display: grid;
  gap: 18px;
  padding-top: 4px;
}
.conj-card {
  padding: 20px 24px;
  border: 1px dashed var(--rule);
  border-left: 3px dashed var(--accent);
  background: var(--paper);
  border-radius: 0 6px 6px 0;
  break-inside: avoid;
  position: relative;
}
.conj-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px dashed var(--rule-faint);
  margin-bottom: 14px;
}
.conj-claim {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-style: italic;
  font-size: 18px;
  line-height: 1.28;
  color: var(--ink);
  margin: 0;
  letter-spacing: -0.005em;
  max-width: 52ch;
}
.conj-confidence { flex-shrink: 0; }
.conj-reasoning {
  margin: 0 0 14px;
  font-family: "Newsreader", serif;
  font-size: 15px;
  line-height: 1.65;
  color: var(--ink);
  max-width: 64ch;
}
.conj-signals { margin: 0 0 12px; }
.conj-falsifier {
  margin: 14px 0 0;
  padding: 10px 14px;
  border-top: 1px dashed var(--rule-faint);
  font-family: "Newsreader", serif;
  font-style: italic;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--ink-soft);
  max-width: 64ch;
}
.conj-falsifier-label {
  font-family: "Outfit", sans-serif;
  font-style: normal;
  font-size: 9.5px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--accent);
  margin-right: 8px;
}

/* ========== Synthesis section (integrative case-formulation) =========== */

.synthesis {
  padding: 4px 0 8px;
}
.synthesis-lead {
  font-family: "Fraunces", serif;
  font-weight: 500;
  font-size: 22px;
  line-height: 1.32;
  color: var(--ink);
  margin: 0 0 28px;
  padding: 18px 24px 18px 28px;
  border-left: 4px solid var(--accent);
  background: linear-gradient(to right, var(--rule-faint) 0%, transparent 100%);
  letter-spacing: -0.005em;
  max-width: 72ch;
}
.synthesis-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  max-width: 68ch;
  padding-bottom: 10px;
}
.synthesis-para {
  margin: 0;
  font-family: "Newsreader", serif;
  font-size: 15.5px;
  line-height: 1.68;
  color: var(--ink);
  text-wrap: pretty;
}
.synthesis-through-line {
  margin: 28px 0 4px;
  padding: 14px 20px;
  border-top: 1px solid var(--rule-faint);
  border-bottom: 1px solid var(--rule-faint);
  font-family: "Fraunces", serif;
  font-style: italic;
  font-size: 16.5px;
  line-height: 1.52;
  color: var(--ink-soft);
  max-width: 72ch;
  break-inside: avoid;
}
.synthesis-through-line-label {
  display: block;
  font-family: "Outfit", sans-serif;
  font-style: normal;
  font-size: 9.5px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 6px;
}

/* ========== Foundation byline (context tag above sections) ======== */

.foundation-byline {
  font-family: "JetBrains Mono", monospace;
  font-size: 10.5px;
  color: var(--ink-faint);
  letter-spacing: 0.04em;
  padding: 6px 12px;
  background: var(--rule-faint);
  border-radius: 2px;
  display: inline-block;
  margin-bottom: 14px;
}
.foundation-byline-label {
  color: var(--accent);
  font-weight: 600;
  margin-right: 6px;
  font-family: "Outfit", sans-serif;
  font-size: 9.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

/* Attachment quadrant */
.attach-wrap { display: grid; grid-template-columns: auto 1fr; gap: 40px; align-items: center; padding: 12px 0 24px; border-top: 1px solid var(--ink); border-bottom: 1px solid var(--rule-faint); margin-bottom: 20px; }
.attach-chart { max-width: 480px; }
.attach-quadrant { width: 100%; height: auto; display: block; }
.attach-qlabel { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; fill: var(--ink-faint); font-weight: 500; }
.attach-axis { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.16em; text-transform: uppercase; fill: var(--ink-faint); }
.attach-side { display: flex; flex-direction: column; gap: 18px; }
.attach-style { font-family: "Fraunces", serif; font-weight: 400; font-size: 36px; line-height: 1.1; letter-spacing: -0.02em; color: var(--ink); }
.attach-numbers { display: flex; flex-direction: column; gap: 8px; }
.attach-numbers > div { display: flex; justify-content: space-between; gap: 14px; border-bottom: 1px solid var(--rule-faint); padding-bottom: 6px; }
.attach-num-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--ink-faint); }
.attach-num-val { font-family: "JetBrains Mono", monospace; font-size: 16px; font-weight: 600; color: var(--accent); font-feature-settings: "tnum"; }
.attach-num-conf { font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 0.04em; color: var(--ink-faint); margin-left: 12px; }
.attach-style-conf { font-family: "Outfit", sans-serif; font-size: 11.5px; color: var(--ink-soft); padding-top: 6px; border-top: 1px solid var(--rule-faint); margin-top: 2px; }
.attach-style-conf strong { font-family: "JetBrains Mono", monospace; color: var(--ink); font-feature-settings: "tnum"; }
.attach-style-conf-note { font-family: "JetBrains Mono", monospace; font-size: 10px; color: var(--ink-faint); margin-left: 4px; }

@media (max-width: 720px) {
  .attach-wrap { grid-template-columns: 1fr; gap: 20px; }
  .attach-style { font-size: 26px; }
}

/* ========== Attachment expansion (per-dim cards, stability, styles, quotes) === */
.attach-side-expanded { gap: 18px; }
.attach-dim {
  padding: 16px 18px;
  background: var(--paper-edge, var(--paper));
  border: 1px solid var(--rule-faint);
  border-radius: 8px;
  border-left: 3px solid var(--rule);
}
.attach-dim-high { border-left-color: var(--accent); }
.attach-dim-head {
  display: flex; justify-content: space-between; align-items: baseline;
  margin-bottom: 8px;
}
.attach-dim-name {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 24, "wght" 500;
  font-size: 17px; color: var(--ink);
}
.attach-dim-score {
  font-family: "JetBrains Mono", monospace;
  font-size: 17px; font-weight: 700; color: var(--accent);
  font-variant-numeric: tabular-nums;
}
.attach-dim-score-denom { font-size: 11px; color: var(--ink-faint); font-weight: 400; margin-left: 2px; }
.attach-dim-bar {
  height: 6px; background: var(--rule-faint); border-radius: 3px; overflow: hidden; margin-bottom: 8px;
}
.attach-dim-fill {
  display: block; height: 100%; background: var(--accent); opacity: 0.82;
}
.attach-dim-meta { display: flex; gap: 10px; align-items: center; margin-bottom: 8px; }
.attach-dim-level {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px; letter-spacing: 0.16em; text-transform: uppercase;
  color: var(--ink-soft); font-weight: 600;
}
.attach-dim-consistency {
  font-family: "Outfit", sans-serif;
  font-size: 9px; letter-spacing: 0.12em; text-transform: uppercase;
  padding: 2px 8px; border-radius: 10px;
  background: var(--rule-faint); color: var(--ink-faint); font-weight: 600;
}
.attach-consistency-high     { background: var(--accent-soft-1); color: var(--accent); }
.attach-consistency-moderate { background: var(--rule-faint); color: var(--ink-soft); }
.attach-consistency-low      {
  background: color-mix(in oklch, oklch(70% 0.14 65 / 0.15) 100%, transparent);
  color: oklch(58% 0.16 65); border: 1px solid oklch(70% 0.14 65 / 0.4);
}
.attach-dim-blurb {
  font-family: "Newsreader", serif;
  font-size: 12.5px; color: var(--ink-soft); line-height: 1.5;
  font-style: italic; margin: 0;
}
.attach-dim-note {
  margin: 10px 0 0; padding: 8px 12px;
  background: color-mix(in oklch, oklch(70% 0.14 65 / 0.08) 100%, var(--paper));
  border-left: 2px solid oklch(70% 0.14 65);
  border-radius: 0 4px 4px 0;
  font-size: 12px; color: var(--ink-soft); line-height: 1.5;
}

.attach-stability {
  padding: 14px 18px;
  background: var(--paper-edge, var(--paper));
  border: 1px solid var(--rule-faint);
  border-radius: 8px;
}
.attach-stability-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; }
.attach-stability-label {
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase;
  color: var(--ink-faint); font-weight: 600;
}
.attach-stability-val {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 48, "wght" 400;
  font-size: 20px; color: var(--accent);
}
.attach-stability-unit { font-size: 11px; margin-left: 2px; }
.attach-stability-bar { height: 5px; background: var(--rule-faint); border-radius: 3px; overflow: hidden; margin-bottom: 8px; }
.attach-stability-fill { display: block; height: 100%; border-radius: 3px; }
.attach-stability-stable   { background: var(--accent); }
.attach-stability-moderate { background: var(--accent); opacity: 0.6; }
.attach-stability-boundary { background: oklch(70% 0.14 65); }
.attach-stability-copy {
  font-family: "Newsreader", serif;
  font-size: 12px; color: var(--ink-soft); line-height: 1.5;
  font-style: italic; margin: 0;
}

.attach-styles { margin-top: 28px; padding-top: 22px; border-top: 1px solid var(--rule-faint); }
.attach-styles-head {
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.2em; text-transform: uppercase;
  color: var(--ink-faint); margin-bottom: 14px; font-weight: 600;
}
.attach-styles-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
.attach-style-card {
  padding: 14px 16px;
  background: var(--paper);
  border: 1px solid var(--rule-faint);
  border-radius: 6px;
  opacity: 0.55;
  transition: opacity 0.2s;
}
.attach-style-card:hover { opacity: 0.85; }
.attach-style-active {
  opacity: 1;
  border: 1px solid var(--accent);
  background: var(--accent-soft-1);
  box-shadow: 0 0 0 1px var(--accent);
}
.attach-style-card .attach-style-name {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 24, "wght" 500;
  font-size: 15.5px; color: var(--ink);
  margin-bottom: 4px; letter-spacing: -0.005em;
}
.attach-style-active .attach-style-name { color: var(--accent); }
.attach-style-desc {
  font-family: "Newsreader", serif;
  font-size: 12.5px; color: var(--ink-soft); line-height: 1.45;
  font-style: italic; margin: 0;
}

.attach-quotes { margin-top: 28px; padding-top: 22px; border-top: 1px solid var(--rule-faint); }
.attach-quotes-head {
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.2em; text-transform: uppercase;
  color: var(--ink-faint); margin-bottom: 14px; font-weight: 600;
}
.attach-quotes-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.attach-quote {
  padding: 14px 16px;
  background: var(--paper-edge, var(--paper));
  border: 1px solid var(--rule-faint);
  border-left: 2px solid var(--rule);
  border-radius: 6px;
}
.attach-quote-meta { display: flex; gap: 8px; align-items: center; margin-bottom: 8px; flex-wrap: wrap; }
.attach-quote-subscale {
  font-family: "Outfit", sans-serif;
  font-size: 8.5px; letter-spacing: 0.14em; text-transform: uppercase;
  padding: 2px 8px; border-radius: 10px; font-weight: 700;
}
.attach-quote-subscale-anxiety   { background: color-mix(in oklch, oklch(62% 0.18 25 / 0.12) 100%, transparent); color: oklch(56% 0.20 25); }
.attach-quote-subscale-avoidance { background: color-mix(in oklch, oklch(55% 0.14 240 / 0.12) 100%, transparent); color: oklch(50% 0.16 240); }
.attach-quote-rating {
  font-family: "Outfit", sans-serif;
  font-size: 9px; letter-spacing: 0.12em; text-transform: uppercase;
  color: var(--ink-soft); font-weight: 600;
}
.attach-quote-direction {
  font-family: "Outfit", sans-serif;
  font-size: 8.5px; letter-spacing: 0.1em; text-transform: uppercase;
  color: var(--ink-faint); opacity: 0.75;
}
.attach-quote-text {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 24, "wght" 400;
  font-size: 14px; font-style: italic; color: var(--ink);
  line-height: 1.55; margin: 0; border-left: none; padding: 0;
}
@media (max-width: 720px) {
  .attach-styles-grid, .attach-quotes-grid { grid-template-columns: 1fr; }
}

/* ========== Thread pull-quotes (Signature sources section) ==== */
.pullq-preface { margin-bottom: 20px; }
.pullq-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
.pullq {
  padding: 16px 18px;
  background: var(--paper-edge, var(--paper));
  border: 1px solid var(--rule-faint);
  border-left: 2px solid var(--accent);
  border-radius: 6px;
}
.pullq-meta { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px; }
.pullq-thread {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 24, "wght" 500;
  font-size: 14px; color: var(--ink); letter-spacing: -0.005em;
}
.pullq-rating, .pullq-effect, .pullq-reversed {
  font-family: "Outfit", sans-serif;
  font-size: 8.5px; letter-spacing: 0.14em; text-transform: uppercase;
  padding: 2px 8px; border-radius: 10px; font-weight: 600;
}
.pullq-rating { background: var(--rule-faint); color: var(--ink-soft); }
.pullq-effect-high { background: var(--accent-soft-1); color: var(--accent); font-weight: 700; }
.pullq-effect-low  { background: color-mix(in oklch, var(--ink-faint) 14%, transparent); color: var(--ink-soft); font-weight: 700; }
.pullq-reversed { background: transparent; color: var(--ink-faint); border: 1px solid var(--rule-faint); font-size: 8px; }
.pullq-text {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 24, "wght" 400;
  font-style: italic; font-size: 13.5px;
  color: var(--ink); line-height: 1.55;
  margin: 0; padding: 0; border-left: none;
}
@media (max-width: 720px) { .pullq-grid { grid-template-columns: 1fr; } }

/* ========== MBTI confidence trace (inside Translation section) ==== */
.mbti-trace {
  margin-top: 22px; padding-top: 18px;
  border-top: 1px solid var(--rule-faint);
}
.mbti-trace-head {
  font-family: "Outfit", sans-serif;
  font-size: 9.5px; letter-spacing: 0.22em; text-transform: uppercase;
  color: var(--ink-faint); margin-bottom: 14px; font-weight: 600;
}
.mbti-trace-row {
  display: grid;
  grid-template-columns: 40px 18px 1fr 80px 70px auto;
  gap: 12px; align-items: center; padding: 6px 0;
  font-family: "Outfit", sans-serif;
  font-size: 12px; color: var(--ink-soft);
  opacity: 0.72;
  border-bottom: 1px solid var(--rule-faint);
}
.mbti-trace-row:last-child { border-bottom: none; }
.mbti-trace-min { opacity: 1; color: var(--ink); }
.mbti-trace-axis {
  font-family: "Outfit", sans-serif;
  font-size: 10.5px; letter-spacing: 0.1em; font-weight: 700;
  color: var(--ink-faint);
}
.mbti-trace-min .mbti-trace-axis { color: var(--accent); }
.mbti-trace-letter {
  font-family: "Fraunces", serif;
  font-size: 18px; font-variation-settings: "opsz" 48, "wght" 500;
  color: var(--accent); text-align: center;
}
.mbti-trace-bar {
  position: relative; height: 6px;
  background: var(--rule-faint); border-radius: 3px; overflow: hidden;
}
.mbti-trace-midline { position: absolute; left: 0; top: 0; bottom: 0; width: 1px; background: var(--rule); }
.mbti-trace-fill {
  position: absolute; left: 0; top: 0; bottom: 0;
  background: var(--accent); opacity: 0.55; border-radius: 3px;
}
.mbti-trace-min .mbti-trace-fill { opacity: 0.9; }
.mbti-trace-dist, .mbti-trace-strength {
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.06em;
  color: var(--ink-faint);
}
.mbti-trace-strength { text-transform: uppercase; font-weight: 600; }
.mbti-trace-source {
  font-family: "Newsreader", serif;
  font-size: 10px; font-style: italic;
  color: var(--ink-faint); opacity: 0.7;
}
.mbti-trace-caption {
  font-family: "Newsreader", serif;
  font-size: 11.5px; color: var(--ink-faint); font-style: italic;
  margin: 12px 0 0; line-height: 1.5;
}
@media (max-width: 720px) {
  .mbti-trace-row { grid-template-columns: 40px 1fr 70px; gap: 8px; font-size: 11px; }
  .mbti-trace-letter, .mbti-trace-source, .mbti-trace-strength { display: none; }
}

/* ========== Cross-thread patterns ============================== */
.cross-preface { margin-bottom: 20px; }
.cross-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 14px;
}
.cross-card {
  padding: 20px 22px;
  background: var(--paper-edge, var(--paper));
  border: 1px solid var(--rule-faint);
  border-left: 2px solid var(--accent);
  border-radius: 8px;
}
.cross-name {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 48, "wght" 500;
  font-size: 19px; color: var(--ink);
  letter-spacing: -0.008em; margin: 0 0 8px;
}
.cross-desc {
  font-family: "Newsreader", serif;
  font-size: 13px; color: var(--ink-soft); line-height: 1.55;
  margin: 0;
}

.ledger-item-shadow .ledger-title { color: var(--ink); }
.ledger-item-shadow { opacity: 0.92; }

/* ========== AIQ (AI Usability IQ) ================================= */

.aiq-head { display: grid; grid-template-columns: auto 1fr; gap: 40px; align-items: end; padding: 20px 0 12px; border-top: 1px solid var(--ink); border-bottom: 1px solid var(--rule-faint); margin-bottom: 20px; }
.aiq-head-score { display: flex; flex-direction: column; gap: 2px; }
.aiq-score-num { font-family: "Fraunces", serif; font-weight: 400; font-size: 96px; line-height: 0.9; letter-spacing: -0.03em; color: var(--ink); font-feature-settings: "tnum"; }
.aiq-score-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--ink-faint); margin-top: 6px; }
.aiq-head-pct { display: flex; flex-direction: column; align-items: flex-end; text-align: right; }
.aiq-pct-num { font-family: "Fraunces", serif; font-weight: 400; font-size: 48px; line-height: 1; letter-spacing: -0.02em; color: var(--accent); font-feature-settings: "tnum"; }
.aiq-pct-suffix { font-family: "Outfit", sans-serif; font-size: 18px; font-weight: 500; color: var(--accent); margin-left: 2px; vertical-align: baseline; }
.aiq-pct-label { font-family: "Outfit", sans-serif; font-size: 10.5px; letter-spacing: 0.14em; text-transform: uppercase; color: var(--ink-faint); margin-top: 8px; line-height: 1.4; }

.aiq-bell { width: 100%; height: auto; display: block; margin: 8px 0 4px; }
.aiq-tick { font-family: "JetBrains Mono", monospace; font-size: 10px; fill: var(--ink-faint); letter-spacing: 0.02em; }
.aiq-tick-anchor { font-family: "Outfit", sans-serif; font-size: 9px; fill: var(--ink-faint); letter-spacing: 0.14em; text-transform: uppercase; }
.aiq-marker-label { font-family: "JetBrains Mono", monospace; font-size: 11px; font-weight: 600; fill: var(--accent); letter-spacing: 0.02em; }

.aiq-narrative { font-family: "Newsreader", serif; font-size: 16px; line-height: 1.6; color: var(--ink); max-width: 64ch; margin: 20px 0 8px; }
.aiq-baseline { font-family: "Outfit", sans-serif; font-size: 11.5px; color: var(--ink-faint); letter-spacing: 0.01em; margin: 0 0 28px; line-height: 1.5; }
.aiq-baseline-tag { font-family: "Outfit", sans-serif; font-size: 9.5px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--accent); margin-right: 8px; font-weight: 600; }

.aiq-dims { display: flex; flex-direction: column; gap: 6px; margin-top: 12px; }
.aiq-dim { border-top: 1px solid var(--rule-faint); padding: 14px 0 10px; transition: background 0.15s; }
.aiq-dim:first-child { border-top: 1px solid var(--ink); }
.aiq-dim[open] { background: var(--accent-soft-1); padding-left: 16px; padding-right: 16px; margin-left: -16px; margin-right: -16px; }
.aiq-dim-summary { cursor: pointer; list-style: none; display: flex; flex-direction: column; gap: 8px; padding-bottom: 18px; /* room for tick labels below the bar */ }
.aiq-dim-summary::-webkit-details-marker { display: none; }
.aiq-dim-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
.aiq-dim-name { font-family: "Outfit", sans-serif; font-size: 13.5px; letter-spacing: 0.05em; color: var(--ink); font-weight: 500; }
.aiq-dim-score { font-family: "JetBrains Mono", monospace; font-size: 16px; font-weight: 600; color: var(--ink); font-feature-settings: "tnum"; }
.aiq-dim[data-tier="below-avg"] .aiq-dim-score { color: var(--ink-soft); opacity: 0.7; }
.aiq-dim[data-tier="avg"]       .aiq-dim-score { color: var(--ink-soft); }
.aiq-dim[data-tier="high-avg"]  .aiq-dim-score { color: var(--ink); }
.aiq-dim[data-tier="gifted"]    .aiq-dim-score { color: var(--accent); }
.aiq-dim[data-tier="outlier"]   .aiq-dim-score { color: var(--accent); font-size: 18px; }
/* Bipolar poles on either side of the AIQ bar — same register as thread/EI. */
.aiq-dim-poles {
  display: flex;
  justify-content: space-between;
  font-family: "Fraunces", serif;
  font-style: italic;
  font-weight: 400;
  font-size: 12.5px;
  letter-spacing: -0.005em;
  color: var(--ink-soft);
  opacity: 0.88;
  margin: 6px 0 4px;
}
.aiq-pole-low  { text-align: left; }
.aiq-pole-high { text-align: right; }
.aiq-dim-bar { position: relative; height: 6px; background: transparent; border-radius: 3px; overflow: visible; margin-top: 22px; }
.aiq-dim-bar-bg { position: absolute; inset: 0; background: var(--rule-faint); border-radius: 3px; }
.aiq-dim-bar-mid { position: absolute; top: -3px; bottom: -3px; left: 50%; width: 1px; background: var(--ink-faint); opacity: 0.55; }
/* Scale anchors — AIQ piecewise map places 70→25%, 130→65%, 160→80%, 190→95%.
   Drawn as subtle vertical dashes + tiny labels under the track so the
   otherwise-empty rail segments carry meaning ("where you could be"). */
.aiq-dim-bar::before,
.aiq-dim-bar::after {
  content: "";
  position: absolute; top: -2px; bottom: -2px;
  width: 1px; background: var(--ink-faint); opacity: 0.25;
}
.aiq-dim-bar::before { left: 25%; }   /* 70 */
.aiq-dim-bar::after  { left: 80%; }   /* 160 */
.aiq-dim-bar-ticks {
  position: absolute; top: calc(100% + 4px); left: 0; right: 0;
  height: 10px;
  pointer-events: none;
}
.aiq-dim-bar-tick {
  position: absolute; top: 0;
  transform: translateX(-50%);
  font-family: "JetBrains Mono", monospace;
  font-size: 9px;
  color: var(--ink-faint);
  opacity: 0.55;
  letter-spacing: 0.03em;
}
.aiq-dim-bar-fill { position: absolute; top: 0; bottom: 0; background: var(--accent); border-radius: 3px; opacity: 0.82; transition: left 0.4s ease, width 0.4s ease; }
.aiq-dim-bar-fill-low { opacity: 0.58; }
.aiq-dim-body { padding-top: 14px; padding-bottom: 4px; }
.aiq-dim-narr { font-family: "Newsreader", serif; font-size: 15px; line-height: 1.6; color: var(--ink-soft); max-width: 62ch; margin: 0 0 12px; }
.aiq-ev-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
.aiq-ev { font-family: "Newsreader", serif; font-size: 13.5px; line-height: 1.55; color: var(--ink-soft); padding: 8px 14px; background: var(--paper-edge); border-left: 2px solid var(--accent); border-radius: 0 4px 4px 0; }
.aiq-dim-improve { margin-top: 14px; padding: 12px 16px; border-top: 1px solid var(--rule-faint); background: var(--rule-faint); border-radius: 4px; }
.aiq-dim-improve-label { display: block; font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--accent); font-weight: 600; margin-bottom: 8px; }
.aiq-dim-improve-body { margin: 0; font-family: "Newsreader", serif; font-size: 14px; line-height: 1.62; color: var(--ink); max-width: 62ch; text-wrap: pretty; }

@media (max-width: 720px) {
  .aiq-head { grid-template-columns: 1fr; gap: 16px; align-items: start; }
  .aiq-head-pct { align-items: flex-start; text-align: left; }
  .aiq-score-num { font-size: 72px; }
  .aiq-pct-num { font-size: 36px; }
}

/* ========== PSS — per-thread deviation bars ======================= */

.pss-dev-caption {
  font-family: "Outfit", sans-serif;
  font-size: 10.5px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-faint);
  margin: 24px 0 10px;
}
.pss-dev-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 2px;
  padding-top: 6px;
}
.pss-row {
  display: grid;
  grid-template-columns: 170px 1fr 32px 150px;
  align-items: center;
  column-gap: 12px;
  row-gap: 0;
  padding: 8px 0;
  border-bottom: 1px dashed var(--rule-faint);
}
.pss-row:last-child { border-bottom: none; }
.pss-row-name {
  font-family: "Outfit", sans-serif;
  font-size: 12px;
  color: var(--ink-soft);
}
.pss-row-bar {
  position: relative;
  height: 8px;
  background: var(--rule-faint);
  border-radius: 4px;
}
.pss-row-axis {
  position: absolute;
  left: 50%;
  top: -3px; bottom: -3px;
  width: 1px;
  background: var(--ink-faint);
  opacity: 0.5;
  transform: translateX(-0.5px);
}
.pss-row-fill {
  position: absolute;
  top: 0;
  height: 100%;
  border-radius: 4px;
}
.pss-row-fill-high { background: var(--accent); }
.pss-row-fill-low  { background: var(--accent); opacity: 0.55; }
.pss-row-score {
  font-family: "JetBrains Mono", monospace;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--ink);
  text-align: right;
  font-feature-settings: "tnum";
}
.pss-row-pill {
  font-family: "JetBrains Mono", monospace;
  font-size: 9.5px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  padding: 3px 8px;
  border-radius: 99px;
  text-align: center;
  border: 1px solid var(--rule-faint);
  white-space: nowrap;
}
.pss-row-pill-very-high { color: var(--paper); background: var(--accent); border-color: var(--accent); font-weight: 600; }
.pss-row-pill-high      { color: var(--accent); background: var(--accent-soft-1); border-color: var(--accent); }
.pss-row-pill-moderate  { color: var(--ink-faint); background: transparent; border-color: var(--rule); }
.pss-row-pill-low       { color: var(--accent); background: var(--accent-soft-1); border-color: var(--accent); opacity: 0.78; }
.pss-row-pill-very-low  { color: var(--paper); background: var(--accent); border-color: var(--accent); opacity: 0.78; font-weight: 600; }
.pss-row-tags {
  grid-column: 1 / -1;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 2px 0 4px 182px;
}
.pss-row-tail {
  font-family: "JetBrains Mono", monospace;
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 8px;
  background: var(--accent);
  color: var(--paper);
  border: 1px solid var(--accent);
}
.pss-row-gap {
  font-family: "JetBrains Mono", monospace;
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  padding: 2px 7px;
  border-radius: 8px;
  background: var(--accent-soft-1);
  color: var(--accent);
  border: 1px solid var(--accent);
}
.pss-row-sub {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin: 6px 0 2px 182px;
}
.pss-row-sub-ctx {
  display: grid;
  grid-template-columns: 40px 1fr 28px;
  align-items: center;
  gap: 8px;
  opacity: 0.82;
}
.pss-row-sub-tag {
  font-family: "JetBrains Mono", monospace;
  font-size: 9px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-faint);
}
.pss-row-bar-sub { height: 5px; }
.pss-row-sub-val {
  font-family: "JetBrains Mono", monospace;
  font-size: 10px;
  font-weight: 600;
  color: var(--ink-soft);
  text-align: right;
  font-feature-settings: "tnum";
}
@media (max-width: 720px) {
  .pss-row { grid-template-columns: 110px 1fr 28px; gap: 10px; }
  .pss-row-pill { grid-column: 1 / -1; margin-left: 122px; justify-self: start; }
  .pss-row-tags { margin-left: 122px; }
}

/* ========== ERI — sub-factor bars + self-report caveat ============ */

.eri-self-tag {
  display: inline-block;
  margin-left: 10px;
  padding: 2px 7px;
  background: var(--rule-faint);
  color: var(--ink-faint);
  font-family: "JetBrains Mono", monospace;
  font-size: 9.5px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  border-radius: 2px;
  font-weight: 500;
  vertical-align: middle;
}
.eri-caveat { border-left-color: var(--accent) !important; }

/* ========== ERI composition bar (new — replaces sub-factor grid) ==== */
.eri-composition {
  margin-top: 20px; padding-top: 20px;
  border-top: 1px solid var(--rule-faint);
  display: grid; gap: 18px;
}
.eri-sf-block {
  padding: 18px 22px;
  background: var(--paper-edge, var(--paper));
  border: 1px solid var(--rule-faint);
  border-left: 2px solid var(--rule);
  border-radius: 8px;
}
.eri-sf-block.eri-sf-flag {
  border-left-color: oklch(70% 0.14 65);
  background: color-mix(in oklch, oklch(70% 0.14 65 / 0.06) 100%, var(--paper));
}
.eri-sf-block-head {
  display: flex; justify-content: space-between; align-items: baseline;
  gap: 20px; margin-bottom: 4px;
}
.eri-sf-block-name {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 24, "wght" 500;
  font-size: 18px;
  color: var(--ink);
  margin: 0;
  letter-spacing: -0.005em;
}
.eri-sf-block-composite { text-align: right; flex-shrink: 0; }
.eri-sf-block-num {
  font-family: "Fraunces", serif;
  font-variation-settings: "opsz" 48, "wght" 400;
  font-size: 28px; color: var(--accent); line-height: 1; display: block;
}
.eri-sf-block-denom {
  font-family: "Outfit", sans-serif;
  font-size: 9px; letter-spacing: 0.1em; text-transform: uppercase;
  color: var(--ink-faint);
}
.eri-sf-block-desc {
  font-family: "Newsreader", serif;
  font-size: 13px; font-style: italic;
  color: var(--ink-soft);
  line-height: 1.55;
  margin: 4px 0 14px;
  max-width: 62ch;
}
.eri-split { display: flex; flex-direction: column; gap: 10px; }
.eri-split-row {
  display: grid; grid-template-columns: 160px 1fr;
  gap: 12px; align-items: center;
  padding-top: 16px; /* room for the floating score label above the dot */
}
.eri-split-tag {
  font-family: "Outfit", sans-serif;
  font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase;
  color: var(--ink-faint); font-weight: 600;
}
.eri-split-bar {
  position: relative;
  height: 7px; background: var(--rule-faint); border-radius: 4px; overflow: visible;
}
.eri-split-mid {
  position: absolute;
  top: -2px; bottom: -2px; left: 50%;
  width: 1px;
  background: var(--ink-faint);
  opacity: 0.5;
}
.eri-split-fill {
  position: absolute; top: 0; bottom: 0;
  border-radius: 4px;
}
.eri-split-fill-direct  { background: var(--accent); opacity: 0.85; }
.eri-split-fill-derived { background: var(--accent); opacity: 0.45; }
.eri-split-fill-low { filter: saturate(0.65); }
.eri-split-val {
  font-family: "JetBrains Mono", monospace;
  font-size: 11px; font-weight: 600; text-align: right;
  color: var(--ink); font-variant-numeric: tabular-nums;
}
.eri-sf-calibration {
  margin: 12px 0 0;
  padding: 10px 14px;
  background: color-mix(in oklch, oklch(70% 0.14 65 / 0.10) 100%, var(--paper));
  border-left: 2px solid oklch(70% 0.14 65);
  border-radius: 0 4px 4px 0;
  font-size: 12px; color: var(--ink-soft); line-height: 1.5;
}
.eri-sf-calibration strong { color: oklch(58% 0.16 65); }
@media (max-width: 720px) {
  .eri-split-row { grid-template-columns: 1fr; }
  .eri-split-tag { grid-column: 1 / -1; margin-bottom: 2px; }
}

/* ========== Corpus Anchor Flags (combined tab) ==================== */

.caf-list { display: flex; flex-direction: column; gap: 0; }
.caf-item { padding: 22px 0; border-top: 1px solid var(--rule-faint); }
.caf-item:first-child { border-top: 1px solid var(--ink); }
.caf-head { display: flex; align-items: baseline; gap: 16px; flex-wrap: wrap; padding-bottom: 14px; }
.caf-dim { font-family: "JetBrains Mono", monospace; font-size: 13.5px; font-weight: 600; color: var(--ink); letter-spacing: 0.02em; }
.caf-pct { font-family: "JetBrains Mono", monospace; font-size: 14px; font-weight: 500; color: var(--accent); font-feature-settings: "tnum"; }
.caf-pct-suffix { font-size: 10px; font-weight: 500; color: var(--ink-faint); margin-left: 3px; letter-spacing: 0.05em; }
.caf-dir { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); font-weight: 600; }
.caf-body { padding-left: 4px; }
.caf-label { font-family: "Outfit", sans-serif; font-size: 9.5px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--accent); font-weight: 600; margin-right: 10px; }
.caf-behav { font-family: "Newsreader", serif; font-size: 15px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 14px; max-width: 64ch; }
.caf-interp { font-family: "Newsreader", serif; font-size: 15.5px; line-height: 1.6; color: var(--ink); margin: 0; max-width: 64ch; }

/* ========== EI Signals (corpus-derived register) ================== */

.ei-narrative { font-family: "Newsreader", serif; font-size: 16px; line-height: 1.6; color: var(--ink); max-width: 64ch; margin: 8px 0 8px; padding-top: 20px; border-top: 1px solid var(--ink); }
.ei-baseline { font-family: "Outfit", sans-serif; font-size: 11.5px; color: var(--ink-faint); letter-spacing: 0.01em; margin: 0 0 28px; line-height: 1.5; }
.ei-baseline-tag { font-family: "Outfit", sans-serif; font-size: 9.5px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--accent); margin-right: 8px; font-weight: 600; }

.ei-dims { display: flex; flex-direction: column; gap: 6px; margin-top: 12px; }
.ei-dim { border-top: 1px solid var(--rule-faint); padding: 14px 0 10px; transition: background 0.15s; }
.ei-dim:first-child { border-top: 1px solid var(--ink); }
.ei-dim[open] { background: var(--accent-soft-1); padding-left: 16px; padding-right: 16px; margin-left: -16px; margin-right: -16px; }
.ei-dim-summary { cursor: pointer; list-style: none; display: flex; flex-direction: column; gap: 8px; padding-bottom: 18px; /* room for tick labels below the bar */ }
.ei-dim-summary::-webkit-details-marker { display: none; }
.ei-dim-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
.ei-dim-name { font-family: "Outfit", sans-serif; font-size: 13.5px; letter-spacing: 0.05em; color: var(--ink); font-weight: 500; }
.ei-dim-score { font-family: "JetBrains Mono", monospace; font-size: 16px; font-weight: 600; color: var(--ink); font-feature-settings: "tnum"; }
.ei-pct-suffix { font-family: "Outfit", sans-serif; font-size: 10px; font-weight: 500; color: var(--ink-faint); margin-left: 4px; letter-spacing: 0.05em; }
.ei-dim[data-tier="low"]       .ei-dim-score { color: var(--ink-soft); opacity: 0.7; }
.ei-dim[data-tier="below-avg"] .ei-dim-score { color: var(--ink-soft); }
.ei-dim[data-tier="above-avg"] .ei-dim-score { color: var(--ink); }
.ei-dim[data-tier="high"]      .ei-dim-score { color: var(--accent); }
.ei-dim[data-tier="top"]       .ei-dim-score { color: var(--accent); font-size: 18px; }
.ei-dim-bar { position: relative; height: 6px; background: transparent; border-radius: 3px; overflow: visible; margin-top: 22px; }
.ei-dim-bar-bg { position: absolute; inset: 0; background: var(--rule-faint); border-radius: 3px; }
.ei-dim-bar-mid {
  position: absolute;
  top: -3px; bottom: -3px; left: 50%;
  width: 1px;
  background: var(--ink-faint);
  opacity: 0.5;
}
.ei-dim-bar-fill { position: absolute; top: 0; bottom: 0; background: var(--accent); border-radius: 3px; opacity: 0.82; transition: left 0.4s ease, width 0.4s ease; }
.ei-dim-bar-fill-low { opacity: 0.58; }
/* Bipolar poles on either side of the EI bar — same register as thread-poles.
   Low pole on the left, high pole on the right. */
.ei-dim-poles {
  display: flex;
  justify-content: space-between;
  font-family: "Fraunces", serif;
  font-style: italic;
  font-weight: 400;
  font-size: 12.5px;
  letter-spacing: -0.005em;
  color: var(--ink-soft);
  opacity: 0.88;
  margin: 6px 0 4px;
}
.ei-pole-low  { text-align: left; }
.ei-pole-high { text-align: right; }
.ei-dim-body { padding-top: 14px; padding-bottom: 4px; }
.ei-dim-narr { font-family: "Newsreader", serif; font-size: 15px; line-height: 1.6; color: var(--ink-soft); max-width: 62ch; margin: 0 0 12px; }
.ei-ev-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
.ei-ev { font-family: "Newsreader", serif; font-size: 13.5px; line-height: 1.55; color: var(--ink-soft); padding: 8px 14px; background: var(--paper-edge); border-left: 2px solid var(--accent); border-radius: 0 4px 4px 0; }

/* ========== Colophon ============================================== */

.colophon { margin-top: 96px; padding-top: 40px; border-top: 2px solid var(--ink); }
.colophon-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 32px; margin-bottom: 28px; }
.colophon-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 6px; }
.colophon-value { font-family: "Fraunces", serif; font-size: 15px; color: var(--ink); }
.colophon-note  { font-family: "Newsreader", serif; font-style: italic; font-size: 14px; color: var(--ink-faint); padding-top: 16px; border-top: 1px solid var(--rule-faint); }

/* ========== Theme picker ========================================== */

.theme-picker { position: fixed; top: 20px; right: 20px; z-index: 100; font-family: "Outfit", sans-serif; }
.theme-picker-toggle { display: flex; align-items: center; gap: 8px; padding: 8px 14px 8px 10px; background: var(--paper); border: 1px solid var(--rule); border-radius: 999px; cursor: pointer; color: var(--ink-soft); font-family: inherit; font-size: 10.5px; letter-spacing: 0.18em; text-transform: uppercase; box-shadow: 0 6px 18px -8px oklch(20% 0.02 60 / 0.25); transition: border-color 0.15s, transform 0.15s; }
.theme-picker-toggle:hover { border-color: var(--accent); transform: translateY(-1px); }
.theme-picker-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 0 2px var(--paper), 0 0 0 3px var(--rule-faint); }
.theme-picker-label { font-weight: 500; }
.theme-picker-panel { position: absolute; top: calc(100% + 10px); right: 0; width: 244px; padding: 14px; background: var(--paper); border: 1px solid var(--rule); border-radius: 10px; box-shadow: 0 24px 60px -20px oklch(20% 0.02 60 / 0.35); }
.theme-picker-head { display: flex; justify-content: space-between; align-items: baseline; font-size: 10px; letter-spacing: 0.2em; text-transform: uppercase; color: var(--ink-faint); padding-bottom: 10px; margin-bottom: 10px; border-bottom: 1px solid var(--rule-faint); }
.theme-picker-current { color: var(--accent); font-weight: 600; }
.theme-picker-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; }
.theme-picker-grid .swatch { width: 28px; height: 28px; border-radius: 50%; border: 2px solid transparent; cursor: pointer; padding: 0; outline: none; box-shadow: 0 0 0 1px var(--paper), 0 0 0 2px var(--rule-faint); transition: transform 0.12s, box-shadow 0.12s; }
.theme-picker-grid .swatch:hover { transform: scale(1.15); }
.theme-picker-grid .swatch.active { border-color: var(--ink); box-shadow: 0 0 0 1px var(--paper), 0 0 0 3px var(--ink); }

.theme-mode-row { display: flex; gap: 6px; margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid var(--rule-faint); }
.mode-btn { flex: 1; padding: 6px 10px; border: 1px solid var(--rule); border-radius: 6px; background: none; cursor: pointer; font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); transition: border-color 0.12s, color 0.12s, background 0.12s; }
.mode-btn:hover { border-color: var(--accent); color: var(--ink); }
.mode-btn.active { border-color: var(--accent); color: var(--accent); background: var(--accent-soft-1); }

/* ========== Dark mode ============================================= */

body[data-mode="dark"] {
  --paper:      oklch(14% 0.014 255);
  --paper-edge: oklch(9% 0.012 255);
  --ink:        oklch(94% 0.006 255);
  --ink-soft:   oklch(76% 0.010 255);
  --ink-faint:  oklch(56% 0.012 255);
  --rule:       oklch(36% 0.014 255 / 0.6);
  --rule-faint: oklch(36% 0.014 255 / 0.3);
}
/* Each dark theme tints --paper/--paper-edge/--rule with the theme hue for cohesion. */
body[data-mode="dark"][data-theme="blurple"]    { --accent: oklch(62% 0.22 243); --accent-soft-1: oklch(62% 0.22 243 / 0.12); --accent-soft-2: oklch(17% 0.12 243); --paper: oklch(12.5% 0.022 243); --paper-edge: oklch(9% 0.022 243);   --rule: oklch(26% 0.020 243 / 0.6); --rule-faint: oklch(26% 0.020 243 / 0.3); }
body[data-mode="dark"][data-theme="amber"]      { --accent: oklch(72% 0.17 65);  --accent-soft-1: oklch(72% 0.17 65  / 0.12); --accent-soft-2: oklch(20% 0.05 65);  --paper: oklch(14% 0.012 75);   --paper-edge: oklch(11% 0.012 75);   --rule: oklch(26% 0.014 75 / 0.6);  --rule-faint: oklch(26% 0.014 75 / 0.3); }
body[data-mode="dark"][data-theme="indigo"]     { --accent: oklch(65% 0.22 265); --accent-soft-1: oklch(65% 0.22 265 / 0.12); --accent-soft-2: oklch(17% 0.10 265); --paper: oklch(12.5% 0.022 265); --paper-edge: oklch(9% 0.022 265);   --rule: oklch(26% 0.020 265 / 0.6); --rule-faint: oklch(26% 0.020 265 / 0.3); }
body[data-mode="dark"][data-theme="rose"]       { --accent: oklch(65% 0.22 10);  --accent-soft-1: oklch(65% 0.22 10  / 0.12); --accent-soft-2: oklch(17% 0.10 10);  --paper: oklch(13% 0.018 10);   --paper-edge: oklch(9.5% 0.018 10);  --rule: oklch(26% 0.016 10 / 0.6);  --rule-faint: oklch(26% 0.016 10 / 0.3); }
body[data-mode="dark"][data-theme="violet"]     { --accent: oklch(65% 0.22 300); --accent-soft-1: oklch(65% 0.22 300 / 0.12); --accent-soft-2: oklch(16% 0.10 300); --paper: oklch(12.5% 0.022 300); --paper-edge: oklch(9% 0.022 300);   --rule: oklch(25% 0.018 300 / 0.6); --rule-faint: oklch(25% 0.018 300 / 0.3); }
body[data-mode="dark"][data-theme="sky"]        { --accent: oklch(63% 0.20 220); --accent-soft-1: oklch(63% 0.20 220 / 0.12); --accent-soft-2: oklch(17% 0.12 220); --paper: oklch(12.5% 0.020 220); --paper-edge: oklch(9% 0.020 220);   --rule: oklch(26% 0.020 220 / 0.6); --rule-faint: oklch(26% 0.020 220 / 0.3); }
body[data-mode="dark"][data-theme="teal"]       { --accent: oklch(62% 0.18 195); --accent-soft-1: oklch(62% 0.18 195 / 0.12); --accent-soft-2: oklch(17% 0.10 195); --paper: oklch(12.5% 0.018 195); --paper-edge: oklch(9% 0.018 195);   --rule: oklch(26% 0.018 195 / 0.6); --rule-faint: oklch(26% 0.018 195 / 0.3); }
body[data-mode="dark"][data-theme="cyan"]       { --accent: oklch(62% 0.18 205); --accent-soft-1: oklch(62% 0.18 205 / 0.12); --accent-soft-2: oklch(17% 0.10 205); --paper: oklch(12.5% 0.018 205); --paper-edge: oklch(9% 0.018 205);   --rule: oklch(26% 0.018 205 / 0.6); --rule-faint: oklch(26% 0.018 205 / 0.3); }
body[data-mode="dark"][data-theme="gold"]       { --accent: oklch(72% 0.18 85);  --accent-soft-1: oklch(72% 0.18 85  / 0.12); --accent-soft-2: oklch(18% 0.09 85);  --paper: oklch(13% 0.016 85);   --paper-edge: oklch(9.5% 0.016 85);  --rule: oklch(27% 0.016 85 / 0.6);  --rule-faint: oklch(27% 0.016 85 / 0.3); }
body[data-mode="dark"][data-theme="lime"]       { --accent: oklch(68% 0.22 115); --accent-soft-1: oklch(68% 0.22 115 / 0.12); --accent-soft-2: oklch(17% 0.12 115); --paper: oklch(12% 0.020 115);  --paper-edge: oklch(8.5% 0.020 115);  --rule: oklch(25% 0.020 115 / 0.6); --rule-faint: oklch(25% 0.020 115 / 0.3); }
body[data-mode="dark"][data-theme="fuchsia"]    { --accent: oklch(66% 0.24 330); --accent-soft-1: oklch(66% 0.24 330 / 0.12); --accent-soft-2: oklch(17% 0.13 330); --paper: oklch(12.5% 0.022 330); --paper-edge: oklch(9% 0.022 330);   --rule: oklch(26% 0.020 330 / 0.6); --rule-faint: oklch(26% 0.020 330 / 0.3); }
body[data-mode="dark"][data-theme="coral"]      { --accent: oklch(66% 0.18 25);  --accent-soft-1: oklch(66% 0.18 25  / 0.12); --accent-soft-2: oklch(17% 0.10 25);  --paper: oklch(13% 0.016 25);   --paper-edge: oklch(9.5% 0.016 25);  --rule: oklch(27% 0.016 25 / 0.6);  --rule-faint: oklch(27% 0.016 25 / 0.3); }
body[data-mode="dark"][data-theme="crimson"]    { --accent: oklch(63% 0.24 18);  --accent-soft-1: oklch(63% 0.24 18  / 0.12); --accent-soft-2: oklch(17% 0.13 18);  --paper: oklch(12.5% 0.022 18);  --paper-edge: oklch(9% 0.022 18);    --rule: oklch(26% 0.020 18 / 0.6);  --rule-faint: oklch(26% 0.020 18 / 0.3); }
body[data-mode="dark"][data-theme="plasma"]     { --accent: oklch(68% 0.28 275); --accent-soft-1: oklch(68% 0.28 275 / 0.12); --accent-soft-2: oklch(16% 0.14 275); --paper: oklch(10.5% 0.025 275); --paper-edge: oklch(7% 0.025 275);   --rule: oklch(24% 0.022 275 / 0.6); --rule-faint: oklch(24% 0.022 275 / 0.3); }
body[data-mode="dark"][data-theme="arctic"]     { --accent: oklch(60% 0.08 215); --accent-soft-1: oklch(60% 0.08 215 / 0.12); --accent-soft-2: oklch(17% 0.04 215); --paper: oklch(12.5% 0.010 215); --paper-edge: oklch(9% 0.010 215);   --rule: oklch(26% 0.010 215 / 0.6); --rule-faint: oklch(26% 0.010 215 / 0.3); }
body[data-mode="dark"][data-theme="dusk"]       { --accent: oklch(60% 0.12 310); --accent-soft-1: oklch(60% 0.12 310 / 0.12); --accent-soft-2: oklch(17% 0.07 310); --paper: oklch(12.5% 0.013 310); --paper-edge: oklch(9% 0.013 310);   --rule: oklch(26% 0.012 310 / 0.6); --rule-faint: oklch(26% 0.012 310 / 0.3); }
body[data-mode="dark"][data-theme="copper"]     { --accent: oklch(64% 0.13 52);  --accent-soft-1: oklch(64% 0.13 52  / 0.12); --accent-soft-2: oklch(17% 0.07 52);  --paper: oklch(13% 0.013 52);   --paper-edge: oklch(9.5% 0.013 52);  --rule: oklch(27% 0.013 52 / 0.6);  --rule-faint: oklch(27% 0.013 52 / 0.3); }
body[data-mode="dark"][data-theme="forest"]     { --accent: oklch(58% 0.20 145); --accent-soft-1: oklch(58% 0.20 145 / 0.12); --accent-soft-2: oklch(15% 0.10 145); --paper: oklch(12% 0.020 145);  --paper-edge: oklch(8.5% 0.020 145);  --rule: oklch(25% 0.018 145 / 0.6); --rule-faint: oklch(25% 0.018 145 / 0.3); }
body[data-mode="dark"][data-theme="lavender"]   { --accent: oklch(62% 0.10 285); --accent-soft-1: oklch(62% 0.10 285 / 0.12); --accent-soft-2: oklch(16% 0.06 285); --paper: oklch(12.5% 0.012 285); --paper-edge: oklch(9% 0.012 285);   --rule: oklch(26% 0.011 285 / 0.6); --rule-faint: oklch(26% 0.011 285 / 0.3); }
body[data-mode="dark"][data-theme="sakura"]     { --accent: oklch(65% 0.10 350); --accent-soft-1: oklch(65% 0.10 350 / 0.12); --accent-soft-2: oklch(16% 0.06 350); --paper: oklch(13% 0.012 350);  --paper-edge: oklch(9.5% 0.012 350);  --rule: oklch(27% 0.012 350 / 0.6); --rule-faint: oklch(27% 0.012 350 / 0.3); }
body[data-mode="dark"][data-theme="neon"]       { --accent: oklch(74% 0.34 130); --accent-soft-1: oklch(74% 0.34 130 / 0.14); --accent-soft-2: oklch(13% 0.16 130); --paper: oklch(8.5% 0.010 130);  --paper-edge: oklch(5% 0 0);         --rule: oklch(22% 0.015 130 / 0.6); --rule-faint: oklch(22% 0.015 130 / 0.3); }
body[data-mode="dark"][data-theme="catppuccin"] { --accent: oklch(78% 0.14 267); --accent-soft-1: oklch(78% 0.14 267 / 0.12); --accent-soft-2: oklch(18% 0.08 267); --paper: oklch(15% 0.018 280);  --paper-edge: oklch(12% 0.018 280);  --rule: oklch(28% 0.018 280 / 0.6); --rule-faint: oklch(28% 0.018 280 / 0.3); }
body[data-mode="dark"][data-theme="dracula"]    { --accent: oklch(68% 0.22 326); --accent-soft-1: oklch(68% 0.22 326 / 0.12); --accent-soft-2: oklch(17% 0.10 326); --paper: oklch(17% 0.020 268);  --paper-edge: oklch(14% 0.020 268);  --rule: oklch(30% 0.018 268 / 0.6); --rule-faint: oklch(30% 0.018 268 / 0.3); }
body[data-mode="dark"][data-theme="nord"]       { --accent: oklch(58% 0.09 213); --accent-soft-1: oklch(58% 0.09 213 / 0.12); --accent-soft-2: oklch(17% 0.05 213); --paper: oklch(16% 0.016 244);  --paper-edge: oklch(13% 0.016 244);  --rule: oklch(30% 0.015 244 / 0.6); --rule-faint: oklch(30% 0.015 244 / 0.3); }
body[data-mode="dark"][data-theme="gruvbox"]    { --accent: oklch(70% 0.18 70);  --accent-soft-1: oklch(70% 0.18 70  / 0.12); --accent-soft-2: oklch(18% 0.08 70);  --paper: oklch(13.5% 0.018 60); --paper-edge: oklch(10% 0.018 60);   --rule: oklch(28% 0.018 60 / 0.6);  --rule-faint: oklch(28% 0.018 60 / 0.3); }
body[data-mode="dark"][data-theme="solarized"]  { --accent: oklch(62% 0.15 198); --accent-soft-1: oklch(62% 0.15 198 / 0.12); --accent-soft-2: oklch(17% 0.08 198); --paper: oklch(14.5% 0.030 210); --paper-edge: oklch(11% 0.035 210);  --rule: oklch(28% 0.028 210 / 0.6); --rule-faint: oklch(28% 0.028 210 / 0.3); }
body[data-mode="dark"][data-theme="mono"]       { --accent: oklch(70% 0 0);      --accent-soft-1: oklch(70% 0 0     / 0.12); --accent-soft-2: oklch(18% 0 0);      --paper: oklch(12.5% 0 0);      --paper-edge: oklch(9% 0 0);         --rule: oklch(26% 0 0 / 0.6);       --rule-faint: oklch(26% 0 0 / 0.3); }
body[data-mode="dark"][data-theme="warmslate"]  { --accent: oklch(62% 0.006 40); --accent-soft-1: oklch(62% 0.006 40 / 0.12); --accent-soft-2: oklch(18% 0.004 40); --paper: oklch(13% 0.006 40);   --paper-edge: oklch(9.5% 0.006 40);  --rule: oklch(27% 0.005 40 / 0.6);  --rule-faint: oklch(27% 0.005 40 / 0.3); }
body[data-mode="dark"][data-theme="coolslate"]  { --accent: oklch(62% 0.006 240);--accent-soft-1: oklch(62% 0.006 240/ 0.12); --accent-soft-2: oklch(18% 0.004 240); --paper: oklch(12.5% 0.006 240); --paper-edge: oklch(9% 0.006 240);   --rule: oklch(26% 0.005 240 / 0.6); --rule-faint: oklch(26% 0.005 240 / 0.3); }
body[data-mode="dark"][data-theme="amoled"]     { --accent: oklch(92% 0 0);      --accent-soft-1: oklch(92% 0 0     / 0.14); --accent-soft-2: oklch(8% 0 0);       --paper: oklch(3.5% 0 0);       --paper-edge: oklch(0% 0 0);         --rule: oklch(16% 0 0 / 0.7);       --rule-faint: oklch(16% 0 0 / 0.35); }

body[data-mode="dark"] .page         { box-shadow: 0 30px 80px -40px oklch(0% 0 0 / 0.6), 0 2px 0 var(--paper-edge); }
body[data-mode="dark"] .moment { background: color-mix(in oklch, var(--accent-soft-2) 12%, var(--paper)); }

/* ========== Combined panel: instruments ========================== */

.instruments { display: grid; grid-template-columns: 1fr 1fr; gap: 40px; padding-top: 8px; }
.instrument { border-top: 1px solid var(--rule-faint); padding-top: 20px; }
.instrument:first-child { border-top: 1px solid var(--ink); }
.instr-label { font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--accent); margin-bottom: 10px; }
.instrument .prose { margin: 8px 0 6px; }
.instrument .caption { margin-top: 8px; }

/* ========== Combined panel: divergences ========================== */

.divergences { display: flex; flex-direction: column; gap: 48px; }
.divergence { border-top: 1px solid var(--rule-faint); padding-top: 28px; }
.divergence:first-child { border-top: 1px solid var(--ink); }
.div-name { font-family: "Fraunces", serif; font-weight: 440; font-variation-settings: "opsz" 48, "SOFT" 50; font-size: 26px; letter-spacing: -0.015em; line-height: 1.1; margin: 0 0 20px; color: var(--ink); }
.div-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 20px; }
.div-col { padding: 18px 20px; border: 1px solid var(--rule-faint); }
.div-col-label { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.2em; text-transform: uppercase; margin-bottom: 10px; }
.div-mbti .div-col-label { color: var(--accent); }
.div-abti .div-col-label { color: var(--ink-faint); }
.div-col p { font-size: 15px; line-height: 1.6; color: var(--ink-soft); margin: 0; }
.div-interp { background: color-mix(in oklch, var(--accent-soft-2) 30%, var(--paper)); padding: 18px 22px; border-left: 3px solid var(--accent); }
.div-interp p { font-size: 15.5px; line-height: 1.65; color: var(--ink); margin: 0; }

/* ========== Combined panel: sub-ledger headings ================== */

.sub-ledger-head { font-family: "Outfit", sans-serif; font-size: 10px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--accent); margin: 32px 0 0; }
.sub-ledger-head:first-child { margin-top: 0; }

/* ========== Combined panel: AI Piloting Guide ==================== */

.pilot-guide { list-style: none; padding: 0; margin: 0; }
.pilot-item { display: grid; grid-template-columns: 56px 1fr; gap: 24px; padding: 24px 0; border-top: 1px solid var(--rule-faint); align-items: start; }
.pilot-item:first-child { border-top: 1px solid var(--ink); }
.pilot-num { font-family: "Fraunces", serif; font-weight: 380; font-variation-settings: "opsz" 48, "SOFT" 80; font-size: 40px; line-height: 0.9; color: var(--accent); letter-spacing: -0.03em; }
.pilot-name { font-family: "Outfit", sans-serif; font-size: 13px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--ink); margin: 4px 0 10px; }
.pilot-key { font-size: 15.5px; line-height: 1.65; color: var(--ink-soft); margin: 0; }

/* ========== Recommendation cards (CLAUDE.md + environment) ======== */

.rec-summary { font-size: 16px; line-height: 1.65; margin: 0 0 24px; color: var(--ink-soft); }
.rec-stack { display: flex; flex-direction: column; gap: 16px; }
.rec-card {
  border: 1px solid var(--rule-faint);
  border-left: 3px solid var(--accent);
  background: color-mix(in oklch, var(--accent-soft-2) 6%, var(--paper));
  padding: 18px 22px;
}
.rec-head { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; flex-wrap: wrap; }
.rec-num { font-family: "Fraunces", serif; font-weight: 500; font-size: 22px; color: var(--accent); letter-spacing: -0.02em; min-width: 28px; }
.rec-badge {
  font-family: "Outfit", sans-serif; font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
  padding: 3px 10px; border-radius: 2px; text-transform: uppercase;
}
.rec-badge.act-add    { background: oklch(72% 0.12 150); color: oklch(20% 0.04 150); }
.rec-badge.act-modify { background: oklch(78% 0.14 75);  color: oklch(20% 0.06 75); }
.rec-badge.act-remove { background: oklch(68% 0.16 25);  color: oklch(20% 0.04 25); }
.rec-target, .rec-name {
  font-family: "Outfit", sans-serif; font-size: 13.5px; font-weight: 500;
  color: var(--ink); flex: 1;
}
.rec-name { font-family: "JetBrains Mono", "Consolas", ui-monospace, monospace; font-size: 13px; }
.rec-body { display: flex; flex-direction: column; gap: 10px; }
.rec-body-fields { margin: 0; display: flex; flex-direction: column; gap: 14px; }

/* Labeled field structure (Description / Change reason / Summary) shared by
   both §04 (CLAUDE.md) and §05 (Environment setup). Clear visual scaffolding
   so each card reads as a structured record rather than a prose blob. */
.rec-field { display: grid; grid-template-columns: 118px 1fr; gap: 14px; align-items: start; }
.rec-field-label {
  font-family: "Outfit", sans-serif; font-size: 11px; font-weight: 600; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--accent);
  padding-top: 3px; margin: 0;
}
.rec-field-body { margin: 0; font-size: 14.5px; line-height: 1.6; color: var(--ink); max-width: 62ch; }
.rec-field-summary {
  font-family: "Newsreader", serif; font-size: 14px; font-style: italic;
  color: var(--ink-soft); line-height: 1.55;
}
.rec-desc-head {
  font-family: "Outfit", sans-serif; font-size: 13px; font-weight: 500; letter-spacing: 0.02em;
  color: var(--ink); margin-bottom: 10px;
}

.rec-code-label {
  font-family: "Outfit", sans-serif; font-size: 10.5px; font-weight: 600; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--ink-softer); margin-bottom: 4px;
}
.rec-code-label-current  { color: oklch(55% 0.10 25); }
.rec-code-label-proposed { color: var(--accent); }
.rec-code-label-delete   { color: oklch(55% 0.16 25); }
.rec-code {
  font-family: "JetBrains Mono", "Consolas", ui-monospace, monospace; font-size: 13px;
  line-height: 1.55; padding: 10px 14px; margin: 0 0 10px; border-left: 2px solid var(--rule-faint);
  background: color-mix(in oklch, var(--ink) 4%, var(--paper));
  white-space: pre-wrap; word-break: break-word; color: var(--ink);
}
.rec-code-current  { opacity: 0.8; text-decoration: line-through; text-decoration-thickness: 1px; text-decoration-color: oklch(from var(--ink) l c h / 0.35); border-left-color: oklch(70% 0.10 25); }
.rec-code-proposed { border-left-color: var(--accent); }
.rec-code-delete   { border-left-color: oklch(60% 0.16 25); background: color-mix(in oklch, oklch(60% 0.16 25) 5%, var(--paper)); }
.rec-diff { display: grid; grid-template-columns: 1fr; gap: 10px; }
@media (min-width: 840px) { .rec-diff { grid-template-columns: 1fr 1fr; gap: 14px; } }
.rec-diff-col { min-width: 0; }

/* Legacy rec-reason / rec-evidence kept for any older renders; new content
   uses .rec-field above. */
.rec-reason { display: flex; gap: 14px; margin-top: 4px; }
.rec-reason dt { font-family: "Outfit", sans-serif; font-size: 11px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-softer); flex-shrink: 0; margin-top: 3px; min-width: 40px; }
.rec-reason dd { font-size: 14.5px; line-height: 1.6; color: var(--ink-soft); margin: 0; }
.rec-evidence {
  font-family: "Newsreader", serif; font-size: 14px; font-style: italic;
  line-height: 1.55; padding: 10px 16px; margin-top: 4px;
  border-left: 2px solid var(--accent-soft-1); color: var(--ink-soft);
}
.rec-proposal { font-size: 15px; line-height: 1.6; color: var(--ink); margin: 0 0 4px; }
.rec-group { margin-bottom: 36px; }
.rec-group:last-child { margin-bottom: 0; }
.rec-cat-blurb { margin: 4px 0 14px; font-size: 13.5px; }

/* Click-to-expand category wrapper in §05 Claude Code setup. Summary shows
   the category label + item count + aggregate significance pips + chevron.
   Categories default to open (open attribute set inline) so first-page view
   is unchanged, but collapsing is one click away. */
details.rec-group-collapsible { padding: 0; border-top: 1px solid var(--rule-faint); margin-bottom: 24px; }
details.rec-group-collapsible:first-of-type { border-top: 1px solid var(--ink); }
details.rec-group-collapsible > summary.rec-group-summary {
  list-style: none; cursor: pointer;
  display: flex; align-items: baseline; gap: 14px;
  padding: 16px 0 8px;
  transition: color 0.15s ease;
}
details.rec-group-collapsible > summary.rec-group-summary::-webkit-details-marker { display: none; }
details.rec-group-collapsible > summary.rec-group-summary:hover .rec-cat-head { color: var(--accent); }
.rec-cat-head {
  margin: 0; padding: 0; border: none;
  flex: 0 0 auto;
}
.rec-cat-count {
  font-family: "JetBrains Mono", monospace; font-size: 11px;
  color: var(--ink-faint); letter-spacing: 0.02em;
  flex: 1;
}
.rec-group-summary-right {
  display: flex; align-items: center; gap: 12px;
  margin-left: auto; flex-shrink: 0;
}
details.rec-group-collapsible[open] > summary.rec-group-summary .rec-chevron {
  transform: rotate(180deg); opacity: 1; color: var(--accent);
}

/* Item-level summary right side — significance pips + chevron together */
.rec-summary-right {
  display: flex; align-items: center; gap: 10px;
  margin-left: auto; flex-shrink: 0;
}
.rec-name { flex: 1 1 auto; min-width: 0; }

/* Significance indicator — pill + dots. Colored by level. Used on category
   summaries, item summaries, and as a field inside the expanded item body. */
.sig-indicator {
  display: inline-flex; align-items: center; gap: 8px;
  font-family: "Outfit", sans-serif; font-size: 10.5px; font-weight: 500;
  letter-spacing: 0.12em; text-transform: uppercase;
  padding: 4px 10px; border-radius: 11px;
  border: 1px solid var(--rule-faint);
  white-space: nowrap;
}
.sig-label { line-height: 1; }
.sig-pips { display: inline-flex; gap: 3px; }
.sig-pip {
  width: 6px; height: 6px; border-radius: 50%;
  background: var(--rule-faint); transition: background 0.15s ease;
}
.sig-indicator.sig-low    { color: var(--ink-faint); }
.sig-indicator.sig-low    .sig-pip-on { background: var(--ink-faint); }
.sig-indicator.sig-moderate { color: oklch(55% 0.14 75); border-color: oklch(78% 0.10 75 / 0.4); background: oklch(95% 0.04 75 / 0.5); }
.sig-indicator.sig-moderate .sig-pip-on { background: oklch(65% 0.14 75); }
.sig-indicator.sig-high   { color: var(--accent); border-color: oklch(from var(--accent) l c h / 0.35); background: var(--accent-soft-1); }
.sig-indicator.sig-high   .sig-pip-on { background: var(--accent); }
.sig-pct {
  font-family: "JetBrains Mono", monospace; font-size: 11px;
  color: var(--ink-faint); margin-left: 10px;
}

body[data-mode="dark"] .sig-indicator.sig-moderate { background: oklch(30% 0.06 75 / 0.5); color: oklch(78% 0.14 75); border-color: oklch(60% 0.12 75 / 0.45); }

/* §04 CLAUDE.md cards are always-visible <article>s (all fields shown);
   only the inner code block is click-to-expand via .rec-code-details below.
   §05 Environment cards remain fully <details>-wrapped (card-level collapse). */
details.rec-card-env { padding: 0; cursor: default; }
details.rec-card-env > summary.rec-head-toggle {
  list-style: none; cursor: pointer;
  margin: 0; padding: 16px 22px;
  display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
  transition: background 0.15s ease;
  border-radius: 0;
}
details.rec-card-env > summary.rec-head-toggle::-webkit-details-marker { display: none; }
details.rec-card-env > summary.rec-head-toggle:hover {
  background: color-mix(in oklch, var(--accent-soft-2) 12%, transparent);
}
details.rec-card-env[open] > summary.rec-head-toggle {
  border-bottom: 1px solid var(--rule-faint);
}
/* §04 card header — num + action badge + description, always visible */
.rec-card-cmd > .rec-head {
  padding: 16px 22px 12px;
  display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
  border-bottom: 1px solid var(--rule-faint);
  margin-bottom: 0;
}
.rec-desc {
  font-family: "Outfit", sans-serif; font-size: 14px; font-weight: 500;
  color: var(--ink); flex: 1; letter-spacing: 0.01em;
}
.rec-chevron {
  font-family: "JetBrains Mono", monospace; font-size: 14px;
  color: var(--ink-soft);
  transition: transform 0.18s ease;
  opacity: 0.65;
}
details.rec-card-env[open] .rec-chevron { transform: rotate(180deg); opacity: 1; color: var(--accent); }
details.rec-card-env > .rec-body-fields { padding: 16px 22px 18px; }
.rec-card-cmd > .rec-body-fields { padding: 16px 22px 18px; }

/* Target metadata line in §04 body */
.rec-target-meta {
  font-family: "Outfit", sans-serif; font-size: 11px; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--ink-faint);
  margin-bottom: 14px;
}
.rec-target-meta span {
  font-family: "JetBrains Mono", "Consolas", ui-monospace, monospace;
  font-size: 12px; color: var(--ink-soft); letter-spacing: 0;
  text-transform: none; margin-left: 6px;
}
.rec-body-fields-dl { margin: 16px 0 0; display: flex; flex-direction: column; gap: 14px; }

/* Collapsible code block inside a §04 card. The pre itself is what collapses;
   the rest of the card stays visible around it. */
details.rec-code-details {
  margin: 0 0 14px;
  border: 1px solid var(--rule-faint);
  border-radius: 4px;
  background: color-mix(in oklch, var(--ink) 2%, var(--paper));
  overflow: hidden;
}
details.rec-code-details > summary.rec-code-summary {
  list-style: none; cursor: pointer;
  display: flex; align-items: center; gap: 10px;
  padding: 10px 14px;
  transition: background 0.15s ease;
}
details.rec-code-details > summary.rec-code-summary::-webkit-details-marker { display: none; }
details.rec-code-details > summary.rec-code-summary:hover {
  background: color-mix(in oklch, var(--accent-soft-2) 15%, transparent);
}
details.rec-code-details[open] > summary.rec-code-summary {
  border-bottom: 1px solid var(--rule-faint);
}
.rec-code-toggle-label {
  font-family: "Outfit", sans-serif; font-size: 12px; font-weight: 500;
  letter-spacing: 0.04em; color: var(--ink-soft); flex: 1;
}
details.rec-code-details[open] .rec-code-toggle-label { color: var(--ink); }
details.rec-code-details > summary.rec-code-summary .rec-chevron {
  margin-left: auto;
}
details.rec-code-details[open] .rec-chevron {
  transform: rotate(180deg); opacity: 1; color: var(--accent);
}
.rec-code-details-body { padding: 12px 14px; }
.rec-code-details-body .rec-code { margin: 0; }
.rec-code-details-body .rec-diff .rec-code { margin: 0; }

body[data-mode="dark"] .rec-card { background: color-mix(in oklch, var(--accent-soft-2) 10%, var(--paper)); }
body[data-mode="dark"] .rec-code { background: color-mix(in oklch, var(--ink) 6%, var(--paper)); }
body[data-mode="dark"] .rec-badge.act-add    { background: oklch(62% 0.12 150); color: oklch(12% 0 0); }
body[data-mode="dark"] .rec-badge.act-modify { background: oklch(70% 0.14 75);  color: oklch(12% 0 0); }
body[data-mode="dark"] .rec-badge.act-remove { background: oklch(62% 0.18 25);  color: oklch(12% 0 0); }

/* ========== Recommendation toolbar (View-full-drafts button) ====== */

.rec-toolbar {
  display: flex; justify-content: flex-end; align-items: center;
  margin: -8px 0 18px;
}
.cmrw-open {
  display: inline-flex; align-items: center; gap: 8px;
  font-family: "Outfit", sans-serif; font-size: 13px; font-weight: 500; letter-spacing: 0.02em;
  padding: 8px 16px;
  background: var(--accent); color: var(--paper);
  border: none; border-radius: 2px; cursor: pointer;
  transition: filter 0.15s ease;
}
.cmrw-open:hover { filter: brightness(1.1); }
.cmrw-btn-count { font-size: 12px; opacity: 0.78; font-weight: 400; }
.cmrw-btn-arrow { font-size: 14px; opacity: 0.85; }

body[data-mode="dark"] .cmrw-open { color: oklch(8% 0 0); }

/* ========== CLAUDE.md rewrites modal =============================== */

body.cmrw-lock { overflow: hidden; }

.cmrw-modal {
  position: fixed; inset: 0; z-index: 9999;
  display: none; align-items: center; justify-content: center;
  padding: 32px;
}
.cmrw-modal.open { display: flex; }
.cmrw-backdrop {
  position: absolute; inset: 0;
  background: oklch(8% 0 0 / 0.62);
  backdrop-filter: blur(3px);
}
.cmrw-panel {
  position: relative;
  width: min(960px, 100%); max-height: calc(100vh - 64px);
  background: var(--paper); color: var(--ink);
  border: 1px solid var(--rule-faint); border-top: 3px solid var(--accent);
  display: flex; flex-direction: column;
  box-shadow: 0 30px 80px -20px oklch(0% 0 0 / 0.55);
}
.cmrw-head {
  display: flex; align-items: flex-start; justify-content: space-between; gap: 16px;
  padding: 22px 28px 16px;
  border-bottom: 1px solid var(--rule-faint);
}
.cmrw-eyebrow {
  font-family: "Outfit", sans-serif; font-size: 11px; font-weight: 600;
  letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-softer);
  margin-bottom: 4px;
}
.cmrw-title {
  font-family: "Newsreader", serif; font-weight: 450; font-size: 22px;
  margin: 0; color: var(--ink); letter-spacing: -0.01em;
}
.cmrw-close {
  background: transparent; border: 1px solid var(--rule-faint); color: var(--ink-softer);
  font-size: 24px; line-height: 1; width: 36px; height: 36px;
  cursor: pointer; padding: 0;
  transition: color 0.15s ease, border-color 0.15s ease;
}
.cmrw-close:hover { color: var(--ink); border-color: var(--accent); }
.cmrw-tabbar {
  display: flex; padding: 0 28px;
  border-bottom: 1px solid var(--rule-faint);
}
.cmrw-tab {
  font-family: "Outfit", sans-serif; font-size: 13px; font-weight: 500;
  padding: 12px 18px; background: transparent; border: none; cursor: pointer;
  color: var(--ink-softer); border-bottom: 2px solid transparent;
  margin-bottom: -1px;
}
.cmrw-tab:hover { color: var(--ink); }
.cmrw-tab.active {
  color: var(--ink); border-bottom-color: var(--accent);
}
.cmrw-body-wrap {
  flex: 1; min-height: 0; overflow: hidden;
  display: flex; flex-direction: column;
  background: color-mix(in oklch, var(--ink) 4%, var(--paper));
}
.cmrw-body {
  display: none; flex: 1; overflow: auto;
  font-family: "JetBrains Mono", "Consolas", ui-monospace, monospace;
  font-size: 13px; line-height: 1.6;
  margin: 0; padding: 22px 28px;
  white-space: pre-wrap; word-break: break-word;
  color: var(--ink);
}
.cmrw-body.active { display: block; }
.cmrw-foot {
  display: flex; align-items: center; justify-content: space-between; gap: 24px;
  padding: 16px 28px;
  border-top: 1px solid var(--rule-faint);
}
.cmrw-hint {
  font-family: "Outfit", sans-serif; font-size: 12.5px; color: var(--ink-softer);
  flex: 1; line-height: 1.4;
}
.cmrw-actions { display: flex; gap: 10px; flex-shrink: 0; }
.cmrw-btn {
  font-family: "Outfit", sans-serif; font-size: 13px; font-weight: 500;
  padding: 8px 16px; cursor: pointer;
  background: transparent; color: var(--ink); border: 1px solid var(--rule-faint);
  border-radius: 2px;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.cmrw-btn:hover { border-color: var(--accent); }
.cmrw-btn-primary { background: var(--accent); color: var(--paper); border-color: var(--accent); }
.cmrw-btn-primary:hover { filter: brightness(1.1); }

body[data-mode="dark"] .cmrw-panel { background: var(--paper); }
body[data-mode="dark"] .cmrw-body-wrap { background: color-mix(in oklch, var(--ink) 8%, var(--paper)); }
body[data-mode="dark"] .cmrw-btn-primary { color: oklch(8% 0 0); }

@media (max-width: 700px) {
  .cmrw-modal { padding: 12px; }
  .cmrw-foot { flex-direction: column; align-items: stretch; gap: 12px; }
  .cmrw-actions { justify-content: flex-end; }
}

/* ========== Priority interventions (Combined tab capstone) ======== */

.pi-stack { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 22px; }
.pi-card {
  display: grid; grid-template-columns: 72px 1fr; gap: 20px;
  padding: 22px 24px 24px 22px;
  border: 1px solid var(--rule-faint);
  border-top: 2px solid var(--accent);
  background: color-mix(in oklch, var(--accent-soft-2) 8%, var(--paper));
}
.pi-rank {
  font-family: "Fraunces", serif; font-weight: 400;
  font-variation-settings: "opsz" 72, "SOFT" 100;
  font-size: 52px; line-height: 0.9; color: var(--accent);
  letter-spacing: -0.04em; padding-top: 2px;
}
.pi-body { display: flex; flex-direction: column; gap: 12px; }
.pi-meta { display: flex; gap: 10px; align-items: center; }
.pi-source {
  font-family: "Outfit", sans-serif; font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
  padding: 3px 10px; text-transform: uppercase; border: 1px solid var(--rule-faint);
  color: var(--ink-softer);
}
.pi-source.pi-src-claude   { border-color: oklch(70% 0.08 280); color: oklch(45% 0.10 280); }
.pi-source.pi-src-skill    { border-color: oklch(70% 0.10 150); color: oklch(40% 0.12 150); }
.pi-source.pi-src-hook     { border-color: oklch(72% 0.12 75);  color: oklch(42% 0.12 75); }
.pi-source.pi-src-mcp      { border-color: oklch(70% 0.12 200); color: oklch(42% 0.12 200); }
.pi-source.pi-src-subagent { border-color: oklch(68% 0.13 320); color: oklch(42% 0.13 320); }
.pi-title {
  font-family: "Newsreader", serif; font-weight: 450; font-size: 24px;
  line-height: 1.2; color: var(--ink); margin: 0; text-wrap: balance;
}
.pi-field { display: flex; flex-direction: column; gap: 4px; margin-top: 4px; }
.pi-field dt {
  font-family: "Outfit", sans-serif; font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--ink-softer);
}
.pi-field dd { font-size: 15px; line-height: 1.6; color: var(--ink-soft); margin: 0; }
.pi-impact dd { color: var(--ink); font-style: italic; }

body[data-mode="dark"] .pi-card { background: color-mix(in oklch, var(--accent-soft-2) 12%, var(--paper)); }
body[data-mode="dark"] .pi-source.pi-src-claude   { color: oklch(82% 0.10 280); }
body[data-mode="dark"] .pi-source.pi-src-skill    { color: oklch(80% 0.12 150); }
body[data-mode="dark"] .pi-source.pi-src-hook     { color: oklch(82% 0.12 75); }
body[data-mode="dark"] .pi-source.pi-src-mcp      { color: oklch(82% 0.12 200); }
body[data-mode="dark"] .pi-source.pi-src-subagent { color: oklch(80% 0.13 320); }

/* ========== Responsive ============================================ */

@media (max-width: 900px) {
  .page { padding: 48px 24px 80px; }
  .study { grid-template-columns: 1fr; gap: 28px; }
  .margin-note { position: static; }
  .section-num { font-size: 48px; }

  .moments { grid-template-columns: 1fr; }
  .stack-item { grid-template-columns: 48px 1fr; }
  .stack-desc { grid-column: 2; }
  .field { grid-template-columns: 1fr; gap: 8px; }
  .hero-stats { grid-template-columns: repeat(3, 1fr); }
  .fingerprint-stats { grid-template-columns: repeat(2, 1fr); }
  .colophon-grid { grid-template-columns: 1fr 1fr; }
  .view-bar { overflow-x: auto; }
  .view-tab { padding: 10px 16px 12px; }
  .vignettes { grid-template-columns: 1fr; gap: 44px; }
  .ax-header { grid-template-columns: 44px 44px 1fr; grid-template-rows: auto auto; }
  .ax-header .ax-score { grid-column: 3; justify-self: end; }
  .instruments { grid-template-columns: 1fr; gap: 24px; }
  .div-grid { grid-template-columns: 1fr; gap: 16px; }
  .pilot-item { grid-template-columns: 48px 1fr; }
  .divg-cols { grid-template-columns: 1fr; gap: 20px; }
  .jump-wrap { padding: 0 12px; }
  .axis-quads { overflow-x: auto; }
  .func-radar { max-width: 100%; }
  .scroll-top { bottom: 20px; right: 16px; }
}

@media print {
  body { background: white; }
  .page { box-shadow: none; max-width: 100%; }
  .margin-note { position: static; }
  .view-bar { display: none; }
  .jump-wrap { display: none; }
  .scroll-top { display: none; }
  .view-panel[data-view="base"] { display: block !important; }
  .null-panel { display: none !important; }
}

/* ========== MBTI hero split ======================================== */

.hero--self-report { border-bottom: 1px solid var(--rule); padding-bottom: 56px; margin-bottom: 48px; }
.hero--self-report .hero-split {
  display: grid;
  grid-template-columns: 1fr 1.35fr;
  gap: 56px;
  align-items: center;
  padding-top: 32px;
}
@media (max-width: 860px) {
  .hero--self-report .hero-split { grid-template-columns: 1fr; }
  .hero-grid-col { display: none; }
}

"""


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: python render.py <profile.json> <output.html>", file=sys.stderr)
        sys.exit(1)
    in_path  = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    profile  = json.loads(in_path.read_text(encoding="utf-8"))
    html_out = render(profile)
    out_path.write_text(html_out, encoding="utf-8")
    print(f"Wrote {out_path} ({len(html_out):,} bytes)")


if __name__ == "__main__":
    main()
