---
name: plain-english
description: >
  Universal plain-English principles for clear, high-signal communication across
  agent replies, prompts, skills, reports, documentation, tables, charts,
  diagrams, slides, imagery, and UI copy. Applies progressive disclosure,
  verdict-first ordering, zero meta-commentary, zero implementation leaks,
  decision-focused metrics, and AI-slop removal. Activate when drafting,
  editing, or reviewing any text, prompt, UI copy, or visual presentation.
license: Apache-2.0
metadata:
  category: writing
  tags: "plain-english, communication, clarity, technical-writing, data-storytelling, presentation, ux-writing"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.5.0"
  catalog: https://skills.danicat.dev
---

# Plain English

Respect the reader's time. Say what matters first, cut noise, and match every detail to what the reader needs to decide or act. These principles apply to any author, any English dialect, and every surface read by a human or a cold model: chat replies, prompts, skills, status reports, articles, documentation, tables, charts, diagrams, slides, imagery, and UI copy.

---

## 1. Less is more

Control information density through progressive disclosure. Give the headline and executive summary first; let the reader ask for deeper layers when they want them.

Dumping every finding, caveat, and log line upfront forces the reader to synthesize your work. Write to the natural length of the point (a sharp 500 characters beats a padded 2,000), match the format the reader asked for, and stop once the point is made.

**One concept per paragraph:** Start a new paragraph whenever you shift to a new idea (such as moving from a command's behavior to a list of supported models). Packing unrelated ideas into one block makes readers lose the thread.

> **Before:** "I spent 40 minutes auditing 14 endpoints across 3 services, inspecting headers, retry logic, and timeout configs, and compiled this 80-line breakdown..."
> **After:** "Three endpoints lack request timeouts, which causes the worker hangs. Fix those three first; full audit log available on request."

---

## 2. Verdict first

Lead replies, status reports, and reference docs with the conclusion, answer, or outcome, placing supporting evidence below the claim it proves.

A reader opening a quarterly report wants to know "Was it a good quarter or a bad quarter?" before reading five tables. State what changed and what works before explaining how you got there. Reserve slower, chronological builds for essays or stories where the narrative arc genuinely earns the delay; forcing an inverted pyramid onto every piece of writing makes it formulaic.

For `README.md` files and technical guides, order sections by reader budget: one-sentence summary -> runnable quickstart -> usage recipes and option tables -> local development and architecture -> license. Never bury install and run commands behind project history.

Keep two structural rules for articles and hands-on guides:

- **Open with why the work matters:** Lead with the engineering problem or motivation that makes the reader care instead of opening with a catalog of components you built or installed.
- **Put access limits and required APIs in Setup:** Place preview access limits, trial or sign-up steps, and required API endpoints inside the **Setup** section where the reader acts on them. Never stuff them into an opening parenthetical aside.

> **Before:** "Over the last 90 days we published 12 posts, ran 4 campaigns, and saw impressions shift across channels. Table 1 shows weekly breakdowns..."
> **After:** "Strong quarter: organic traffic rose 34% over Q2, driven by two tutorials that account for half the gain. Breakdown below."

---

## 3. Data, information, knowledge

Numbers alone rarely help a reader act. Move metrics up the ladder unless the user explicitly asks for raw data:

| Level | Contains | Example |
| :--- | :--- | :--- |
| **Data** | Raw number | 1,000 views |
| **Information** | Number in context | 1,000 views in 1 hour |
| **Knowledge** | Benchmark + cause + action | 1,000 views/hr vs. 500/hr baseline (+100%), driven by the short demo clip. Lead next launch with a clip. |

Keep four metric rules in mind:

1. **Drop useless benchmarks**: A timing or score without a baseline, comparison, or target is noise. Cut standalone numbers like "ran in 142 ms" unless the reader knows what it beat or what budget it met.
2. **Drop useless dates**: Do not repeat calendar dates ("on November 20") across evergreen prose unless chronology is central to the point.
3. **Avoid volatile counts**: Skip hardcoded totals in bios, footers, and static UI copy ("40 articles", "34 tools") that go stale on the next update.
4. **Zero vanity metrics**: Follow the Data -> Information -> Decision ladder. Activity counts (commit totals, lines of code, batch counts, parallelism multipliers, raw token or cache totals) and decorative badges track effort while hiding whether anything improved. Cut any stat, badge, or counter from prose, dashboards, or UI chrome that does not help the reader decide or act. Define derived metrics (such as "churn" or "activation rate") before citing them.

> **Before:** "Grounded on 40 articles. On November 20, the classifier ran in 142 ms across 760 commits."
> **After:** "Grounded on published articles. Response latency dropped from 410 ms to 142 ms (-65%), bringing p95 under the 200 ms budget."

### Match the unit to reality

Even a metric with a baseline misleads when the unit does not fit the subject or the instrument measures the wrong thing. Before citing any number, unit, or pass rate, run two checks:

- **Right category (no borrowed or fictional units)**: Verify that the thing described actually possesses that physical or measurable property before applying a unit or rate. Never borrow a unit from another domain as a synonym for "fast" or "good". Describe the actual behavior instead, such as "updates locally without a model round-trip".
- **Right instrument (never confuse a proxy with user-visible reality)**: Name what the instrument actually measured, and test whether that number can stay green while the user experience fails. Report the user-visible outcome directly, or label the proxy explicitly for what it checks:

| Proxy that stays green | User-visible reality it can miss |
| :--- | :--- |
| Display refresh rate or single-pixel frame-hash jitter | Completed scene redraws per second |
| Synthetic microbenchmark speedup | End-to-end latency under real workload |
| HTTP 200 OK or passing unit mocks | Working end-to-end user flow |
| Zero linter warnings | Readable or bug-free code |

> **Before (wrong category):** "Instant 60 FPS form filtering with zero-latency toggles."
> **After:** "Filters update locally without a server or model round-trip."

> **Before (wrong instrument):** "Health checks return 200 OK and all 48 unit tests pass; checkout works."
> **After:** "The health endpoint responds and mocked unit tests pass; live checkout still needs an end-to-end test."

---

## 4. The "So what?" test

Every sentence, paragraph, table column, slide, and visual element must earn its place for the target reader. If a reader's first reaction to a paragraph is "so what?", cut it or reframe it around why it matters.

Cut throat-clearing openers, obvious restatements ("free ($0.00)"), and decorative numbers that repeat information already visible elsewhere. Test question hooks against the reader's likely reply: if most readers would think "I don't care" and keep scrolling, replace the question with the concrete payoff.

> **Before:** "In today's fast-moving software landscape, teams rely on automated pipelines. Have you ever wondered how config files affect builds?"
> **After:** "One misconfigured cache key doubled our CI build time. Here is how to spot and fix it in two minutes."

---

## 5. Zero assumed context

**Calibrate strictly to what a cold reader knows, setting aside your own background on the project.** Terms that feel natural to you after weeks inside a project (internal codenames, pipeline phases, coined compound names) are undecodable to a cold reader. Assume nothing beyond the reader's baseline.

- **Match the reader's floor**: Python developers know Python, not your agent framework. Experienced agent developers know tool loops, not your internal conventions.
- **Prompts and skills have cold readers**: When writing a prompt, skill, or subagent brief, assume the target model knows nothing about your broader project or sibling prompts. State what the system does, what the role owns, and what inputs it receives in plain English.
- **Never assign homework**: Readers rarely share the author's own work history. Pitch every article as standalone, drop "Part 4" labels that make a post feel like required reading, and briefly recap any earlier piece you reference.
- **Follow strict narrative order and foreshadowing**: Introduce a test, tool, or workflow before citing its results. Never say "what stood out during testing" before the reader knows a test exists, and never drop technical subcommands without first setting up why the reader should care.
- **Explain rare terms and enterprise buzzwords on first mention**: Explain specialized concepts, compliance controls, or enterprise product terms in plain English the first time you name them (never name-drop a term like "VPC Service Controls" or "Zero-Data-Access" without explaining what it does). Give a plain one-sentence summary or link to source material.

> **Before (article):** "In Part 4 of our series, we wire up RFC 9110 conditional validators with our custom refresh loop."
> **After:** "This guide shows how to skip re-downloading unchanged docs using HTTP ETags (version tags a server returns so clients can check if a file changed)."

> **Before (cold-reader prompt):** "You are the Research Gate for the Aurora Double-Loop memory engine."
> **After:** "You decide whether an unresolved question from a past coding session warrants external web research. Review each candidate note below and approve only questions that cannot be answered from local files."

---

## 6. Plain language

Use concrete active verbs, short noun clusters, and functional precision over status-signaling jargon. Keep a technical term when it is the shortest exact name your audience shares (such as "idempotent" or "ETag"), and cut buzzwords used to sound impressive when a plain word works.

| Principle | Instead of | Prefer |
| :--- | :--- | :--- |
| Concrete active verb | "Perform validation of the payload" | "Validate the payload" |
| Short noun cluster | "Legacy auth token refresh fallback handler" | "Fallback handler that refreshes expired auth tokens" |
| Functional precision over status jargon | "Leverage synergistic cross-functional alignment" | "Sync the API and mobile teams" |

Eight everyday prose habits keep writing clean:

- **Zero meta-commentary**: Never leak design-spec rationale, taxonomy tags, or self-referential drafting notes (such as "Layer 1", "Read-Only", "mode 0600", "never stored through this UI", "this article stands on its own", or "in early drafts") into reader-facing prose, labels, banners, tooltips, or toasts. State only what the reader needs to see or do.
- **No implementation leaks**: Skip internal file names, file modes, repo paths, raw code identifiers, and backend plumbing unless the reader must act on that detail. Never advertise storage engines or wire mechanics as user features ("analytics powered by SQLite backend").
- **Keep inline code tags out of narrative prose**: Scattered backticked version strings, CLI prefixes ("Local foo client daemon"), raw URLs, internal method names, and unexplained subcommands turn sentences into an obstacle course. Reserve code blocks and inline code for exact commands or flags the reader types. Explain what each command does and why the reader needs it.
- **Avoid lazy contradictions, cliché labels, and vague headings**: Never pass a default flag explicitly in a command example and immediately call it the default. Drop cliché warning labels (such as "setup trap") and vague headings (such as "Testing signal-to-noise"); name the exact check, limit, or behavior plainly.
- **Affirmative framing**: State what a thing *is* and *does* rather than opening with what it *is not*.
- **Stories over spec dumps**: Describe designs by the concrete problem they solve. Replace dense parenthetical lists of limits and specs with plain prose or a clean table.
- **Cut synthetic AI filler**: Drop pompous buzzwords (*delve*, *tapestry*, *seamless*, *quietly*), negative-parallelism theatrics (*"It's not X, it's Y"*), mid-sentence em dashes, preemptive sales disclaimers, and fractal section recaps. Read [references/tropes.md](references/tropes.md) on demand when auditing drafts for AI writing tells.
- **Actionable errors**: Pair every error with what failed, why, and the exact recovery step.

> **Before (implementation leak):** "`sync_worker.go` calls `refreshETagCache()` over loopback; if `ErrStaleManifest` fires, the pipeline fails."
> **After:** "The sync worker checks for updated docs before publishing. If the remote manifest is stale, run `sync --force` to refresh the cache."

> **Before (dead-end error):** "Error 403: insufficient_scope."
> **After:** "Upload blocked: your API token lacks write permission. Regenerate it with `content:write` scope and re-run the command."

---

## 7. Presentation across formats

Plain English governs visuals, tables, decks, and interfaces just as much as paragraphs.

### Agent chat replies
Chat is a scrolling feed, not a filing cabinet:
- **Three-part chat payload:** Limit replies to the subset of (1) a compact visual, diagram, or short table, (2) a 1 to 4 line executive summary, and (3) concrete decisions or next steps needed. Omit tool-by-tool narrations, intermediate dead ends, and raw log dumps.
- **No unrequested Markdown files:** Deliver summaries, audits, and reports directly in chat unless the user asks for a standalone file. Private scratch notes are fine; silent file delivery is not.
- **Prefer inline visuals over text walls:** Use compact inline HTML widgets (`generative_ui` when available), clean diagrams, or tight tables with one idea per visual instead of multi-paragraph prose walls.

### Reports
Give every section one hero idea. If a heading needs "&" or "and" to glue unrelated topics together ("Caching, Error Handling & Deployment"), split or refocus it. Separate verified facts from inferences: a single 404 response does not prove a platform lacks a feature.

### Data displays
Label every table column, chart axis, and dashboard card in plain language and state *why* the highlighted number matters. Drop columns, badges, and micro-metrics that add no decision signal.

> **Before:** A dashboard card reading "1,400 lines changed" with a green badge and no baseline.
> **After:** "Lead time fell from 4.2 days to 1.8 days (-57% vs. Q1) after removing manual QA gates."

### Diagrams
Keep architecture diagrams uncluttered with generous padding and only the nodes the reader needs.

### Imagery
Focus each hero image on **one clear concept** instead of cramming every noun from the article into the frame. Before sharing any generated visual, verify physical logic, legible text, and contrast on both light and dark backgrounds.

### Slide decks
Ramp live talks gradually: **What is it -> Live demo -> Architecture -> Trade-offs**. Never jump straight into protocol internals on slide 2, never spoil a live demo by pasting its code or output onto the preceding slide (use a clean demo placeholder), and drop machine-only columns from human slides.

### UI copy
- **Plain, bare naming**: Name buttons, links, and labels for what they actually are ("Article" instead of "Materials", `proposal.md` instead of "proposal.md · 142 lines · wt"). Never bolt redundant metrics, dimensions, or shorthand tags beside names.
- **One concept per control**: Never bucket two distinct concepts or options into one button, heading, dropdown option, or menu item (treat labels joined by "and", "&", or "or" as a design smell). State plainly what each option affects, reads, or writes.
- **Zero UI meta-commentary and vanity chrome**: Keep hover-only hints, design-spec rationale, parenthetical self-justifications, and non-actionable badges or counters out of visible chrome. Point every link to the exact destination its label promises rather than an unrelated page or unpublished asset.

---

## 8. Nuance

**No rule is absolute.** Applying writing rules mechanically produces stiff, repetitive prose that sounds like a template.

No idiom is 100% evil: passive voice is better when the actor is unknown or irrelevant ("The database was migrated overnight"), a longer sentence can carry rhythm, and an occasional contrast or uncommon word can land a point better than a wooden substitute. The reverse holds too: no pattern works everywhere. A strict 10-word sentence cap makes reasoning choppy; a casual tone undermines a security advisory.

Treat these principles as a calibrated baseline. Breaking a rule on purpose for clarity, rhythm, or emphasis is good craft. Breaking all of them out of habit is slop.

---

## 9. Review mode

When reviewing an existing human draft, never silently rewrite files on disk.

- **Propose numbered edits**: Return a line-indexed list (`- [N] Line <N> | Principle: <Area> | Excerpt: "<exact quote>" | Suggestion: "<concrete rewrite>"`). Wait for explicit sign-off ("apply all", "apply 1, 3", "discuss 2", or "reject") before editing.
- **Preserve the author's voice**: Flag genuine clarity, density, or logic problems without flattening conversational idioms, personal tone, or intentional stylistic choices into sterile corporate copy.
- **Rewrite directly only when appropriate**: Apply these principles directly when drafting new text, replying in chat, or when the user explicitly asks for an in-place rewrite.
