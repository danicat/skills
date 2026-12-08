---
name: plain-english
description: >
  Universal plain-English principles for clear, high-signal communication across
  agent replies, prompts, skills, reports, documentation, tables, charts,
  diagrams, slides, imagery, and UI copy. Applies progressive disclosure,
  verdict-first framing, the Data-Information-Knowledge ladder, zero assumed
  context, and ASD-STE100 and HBR clarity principles. Activate when drafting,
  editing, or reviewing any text, prompt, or visual presentation.
license: Apache-2.0
metadata:
  category: writing
  tags: "plain-english, communication, clarity, technical-writing, data-storytelling, presentation, ux-writing"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.1"
  catalog: https://skills.danicat.dev
---

# Plain English

Respect the reader's time. Say what matters first, cut noise, and match every detail to what the reader needs to decide or act. These principles apply to any author, any English dialect, and every surface read by a human or a cold model: chat replies, prompts, skills, status reports, articles, documentation, tables, charts, diagrams, slides, imagery, and UI copy.

---

## 1. Less is more

Control information density through progressive disclosure. Give the headline and executive summary first; let the reader ask for deeper layers when they want them.

Dumping every finding, caveat, and log line upfront forces the reader to synthesize your work. Write to the natural length of the point (a sharp 500 characters beats a padded 2,000), match the format the reader asked for, and stop once the point is made.

> **Before:** "I spent 40 minutes auditing 14 endpoints across 3 services, inspecting headers, retry logic, and timeout configs, and compiled this 80-line breakdown..."
> **After:** "Three endpoints lack request timeouts, which causes the worker hangs. Fix those three first; full audit log available on request."

---

## 2. Verdict first

Lead replies, status reports, and reference docs with the conclusion, answer, or outcome, placing supporting evidence below the claim it proves.

A reader opening a quarterly report wants to know "Was it a good quarter or a bad quarter?" before reading five tables. State what changed and what works before explaining how you got there. Reserve slower, chronological builds for essays or stories where the narrative arc genuinely earns the delay; forcing an inverted pyramid onto every piece of writing makes it formulaic.

> **Before:** "Over the last 90 days we published 12 posts, ran 4 campaigns, and saw impressions shift across channels. Table 1 shows weekly breakdowns..."
> **After:** "Strong quarter: organic traffic rose 34% over Q2, driven by two tutorials that account for half the gain. Breakdown below."

---

## 3. Data, information, knowledge

Numbers alone rarely help a reader act. Move metrics up the ladder unless the user explicitly asks for raw data:

| Level | Contains | Example |
| :--- | :--- | :--- |
| **Data** | Raw number | `1,000 views` |
| **Information** | Number in context | `1,000 views in 1 hour` |
| **Knowledge** | Benchmark + cause + action | `1,000 views/hr vs. 500/hr baseline (+100%), driven by the short demo clip. Lead next launch with a clip.` |

Keep four metric rules in mind:

1. **Drop useless benchmarks**: A timing or score without a baseline, comparison, or target is noise. Cut standalone numbers like "ran in 142 ms" unless the reader knows what it beat or what budget it met.
2. **Drop useless dates**: Do not repeat calendar dates ("on November 20") across evergreen prose unless chronology is central to the point.
3. **Avoid volatile counts**: Skip hardcoded totals in bios, footers, and static UI copy ("40 articles", "34 tools") that go stale on the next update.
4. **Reject vanity throughput**: Activity counts (commit totals, lines of code) measure motion, not outcomes. Use outcome ratios instead, and define derived metrics (such as "churn" or "activation rate") before citing them.

> **Before:** "Grounded on 40 articles. On November 20, the classifier ran in 142 ms across 760 commits."
> **After:** "Grounded on published articles. Response latency dropped from 410 ms to 142 ms (-65%), bringing p95 under the 200 ms budget."

---

## 4. The "So what?" test

Every sentence, paragraph, table column, slide, and visual element must earn its place for the target reader. If a reader's first reaction to a paragraph is "so what?", cut it or reframe it around why it matters.

Cut throat-clearing openers, obvious restatements ("free ($0.00)"), and decorative numbers that repeat information already visible elsewhere. Test question hooks against the reader's likely reply: if most readers would think "I don't care" and keep scrolling, replace the question with the concrete payoff.

> **Before:** "In today's fast-moving software landscape, teams rely on automated pipelines. Have you ever wondered how config files affect builds?"
> **After:** "One misconfigured cache key doubled our CI build time. Here is how to spot and fix it in two minutes."

---

## 5. Zero assumed context

**Zero context applies to the reader, not the writer.** Terms that feel natural to you because you have been working inside a project umbrella (internal codenames, pipeline phases, coined compound names) are undecodable to a cold reader. Calibrate strictly to the reader's baseline and assume nothing beyond it.

- **Match the reader's floor**: Python developers know Python, not your agent framework. Experienced agent developers know tool loops, not your internal conventions.
- **Prompts and skills have cold readers**: When writing a prompt, skill, or subagent brief, assume the target model knows nothing about your broader project or sibling prompts. State what the system does, what the role owns, and what inputs it receives in plain English.
- **Never assign homework**: Readers rarely share the author's own work history. Pitch every article as standalone, drop "Part 4" labels that make a post feel like required reading, and briefly recap any earlier piece you reference.
- **Explain rare terms on first mention**: Explain specialized or uncommon concepts clearly on their first appearance in the corpus, or give a plain one-sentence summary with a link to source material.

> **Before (article):** "In Part 4 of our series, we wire up RFC 9110 conditional validators with our custom refresh loop."
> **After:** "This guide shows how to skip re-downloading unchanged docs using HTTP ETags (version tags a server returns so clients can check if a file changed)."

> **Before (cold-reader prompt):** "You are the Research Gate for the Aurora Double-Loop memory engine."
> **After:** "You decide whether an unresolved question from a past coding session warrants external web research. Review each candidate note below and approve only questions that cannot be answered from local files."

---

## 6. Plain language

Two research foundations anchor clear technical writing:

- **ASD-STE100 (Simplified Technical English)**: Use one word per meaning, concrete active verbs, short noun clusters, and unambiguous pronouns.
- **HBR ("Does Your Office Have a Jargon Problem?")**: Separate *functional precision* from *status-signaling jargon*. Keep a technical term when it is the shortest exact name your audience shares (such as "idempotent" or "ETag"). Cut buzzwords used to sound impressive when a plain word works.

| Principle | Instead of | Prefer |
| :--- | :--- | :--- |
| Concrete active verb (STE) | "Perform validation of the payload" | "Validate the payload" |
| Short noun cluster (STE) | "Legacy auth token refresh fallback handler" | "Fallback handler that refreshes expired auth tokens" |
| Functional precision over status jargon (HBR) | "Leverage synergistic cross-functional alignment" | "Sync the API and mobile teams" |

Four everyday prose habits keep writing clean:

- **No implementation leaks**: Keep internal file names, repo paths, raw code identifiers, repeated spec numbers, and low-level plumbing out of reader prose unless the reader must edit that file or implement that spec.
- **Affirmative framing**: State what a thing *is* and *does* rather than opening with what it *is not*.
- **Stories over spec dumps**: Describe designs by what they solve, not hype. Replace dense parenthetical lists of limits and specs with plain prose or a clean table.
- **Actionable errors**: Pair every error with what failed, why, and the exact recovery step.

> **Before (implementation leak):** "`sync_worker.go` calls `refreshETagCache()` over loopback; if `ErrStaleManifest` fires, the pipeline fails."
> **After:** "The sync worker checks for updated docs before publishing. If the remote manifest is stale, run `sync --force` to refresh the cache."

> **Before (dead-end error):** "Error 403: insufficient_scope."
> **After:** "Upload blocked: your API token lacks write permission. Regenerate it with `content:write` scope and re-run the command."

---

## 7. Presentation across formats

Plain English governs visuals, tables, decks, and interfaces just as much as paragraphs.

### Reports
Give every section one hero idea. If a heading needs `&` or `and` to glue unrelated topics together (`Caching, Error Handling & Deployment`), split or refocus it. Separate verified facts from inferences: a single 404 response does not prove a platform lacks a feature.

### Data displays
Label every table column, chart axis, and dashboard card in plain language and state *why* the highlighted number matters. Drop columns, badges, and micro-metrics that add no decision signal.

> **Before:** A dashboard card reading `1,400 lines changed` with a green badge and no baseline.
> **After:** `Lead time fell from 4.2 days to 1.8 days (-57% vs. Q1) after removing manual QA gates.`

### Diagrams
Keep architecture diagrams uncluttered with generous padding and only the nodes the reader needs.

### Imagery
A hero image represents **one clear concept**, not a visual laundry list of every noun in the article. Before sharing any generated visual, verify physical logic, legible text, and contrast on both light and dark backgrounds.

### Slide decks
Ramp live talks gradually: **What is it -> Live demo -> Architecture -> Trade-offs**. Never jump straight into protocol internals on slide 2, never spoil a live demo by pasting its code or output onto the preceding slide (use a clean demo placeholder), and drop machine-only columns from human slides.

### UI copy
Name buttons, links, and labels plainly for what they actually are (`Article` instead of `Materials`). Keep hover-only hints out of visible inline chrome, and link upcoming events to the event page rather than unrelated posts or unreleased decks.

---

## 8. Nuance

**No rule is absolute.** Applying writing rules mechanically produces stiff, repetitive prose that sounds like a template.

No idiom is 100% evil: passive voice is better when the actor is unknown or irrelevant ("The database was migrated overnight"), a longer sentence can carry rhythm, and an occasional contrast or uncommon word can land a point better than a wooden substitute. The reverse holds too: no pattern works everywhere. A strict 10-word sentence cap makes reasoning choppy; a casual tone undermines a security advisory.

Treat these principles as a calibrated baseline. Breaking a rule on purpose for clarity, rhythm, or emphasis is good craft. Breaking all of them out of habit is slop.

---

## 9. Review mode

When reviewing an existing human draft, never silently rewrite files on disk.

- **Propose numbered edits**: Return a line-indexed list (`- [N] Line <N> | Principle: <Area> | Excerpt: "<exact quote>" | Suggestion: "<concrete rewrite>"`) and wait for explicit sign-off (`"apply all"`, `"apply 1, 3"`, `"discuss 2"`, or `"reject"`).
- **Preserve the author's voice**: Flag genuine clarity, density, or logic problems without flattening conversational idioms, personal tone, or intentional stylistic choices into sterile corporate copy.
- **Rewrite directly only when appropriate**: Apply these principles directly when drafting new text, replying in chat, or when the user explicitly asks for an in-place rewrite.
