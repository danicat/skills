# Agent Skills

A curated collection of specialized skills for AI agents and pair programmers, organized by domain.

---

## Installation

### Install from GitHub
Install skills directly from this repository using `kungfu` or the Skills CLI:

```bash
# Stream or install a specific skill via KungFu:
kungfu load ebitengineer
kungfu learn godoctor

# Install a specific skill via npx skills:
npx skills add danicat/skills --skill godoctor -y
npx skills add danicat/skills --skill ebitengineer -y
npx skills add danicat/skills --skill skill-optimizer -y

# Install all skills from this repository:
npx skills add danicat/skills -y
```

---

## Agent Skills

### 🕹️ Games (`game-dev/`)
Specialized skills for designing and building 2D games in Go with Ebitengine, chiptune DSP, and procedural generation.

* **[`ebitengineer`](game-dev/ebitengineer/SKILL.md)**: Production-grade 2D game architecture, cycle timing, state machines, shaders, and audio sync for Go & Ebitengine (v2).
* **[`game-design`](game-dev/game-design/SKILL.md)**: Game concept ideation, structured design interviews, and Game Design Document (`GDD.md`) generation.
* **[`procedural-music`](game-dev/procedural-music/SKILL.md)**: Compose original chiptune game soundtracks with music-theory validation.
* **[`procedural-sfx`](game-dev/procedural-sfx/SKILL.md)**: Generate retro game sound effects from code with no external audio assets.
* **[`sprite-design`](game-dev/sprite-design/SKILL.md)**: Design, normalize, export, and animate 2D game sprites with visual QA.
* **[`vibe-game-developer`](game-dev/vibe-game-developer/SKILL.md)**: Master orchestrator and request router for 2D Go game development, asset pipelines, and WebAssembly deployment.

---

### 🎨 GenAI (`media/`)
Generate high-fidelity stereo music and soundtracks using Google AI models.

* **[`lyria`](media/lyria/SKILL.md)**: High-fidelity 44.1 kHz stereo music and soundtrack generation from text prompts and images using Google's Lyria 3.5 and Lyria 3 models.

---

### 💻 Engineering (`coding/`)
Compiler gates, mutation testing, open-source compliance, and language-specific tools.

* **[`godoctor`](coding/godoctor/SKILL.md)**: Go developer tooling and static analysis orchestrator with automatic compiler rollback gates, mutation testing, and test analytics.
* **[`google-oss`](coding/google-oss/SKILL.md)**: Apply and verify Google open-source compliance, Apache-2.0 license headers, copyright attributions, and repository disclaimers.

---

### 🔄 Workflows (`workflows/`)
Multi-agent swarm orchestration, evidence-first discovery, divergent ideation, philosophical abstraction, Agile spikes, radical simplification, and skill authoring workflows.

* **[`abstract`](workflows/abstract/SKILL.md)**: Distill concrete facts, evidence, and examples into general principles, causal laws, and portable concepts.
* **[`advocu`](workflows/advocu/SKILL.md)**: List, validate, update, and submit Google Developer Experts (GDE) activity drafts through Advocu.
* **[`brainstorm`](workflows/brainstorm/SKILL.md)**: Generate diverse, non-obvious options and testable ideas by breaking single-path LLM habits.
* **[`discovery`](workflows/discovery/SKILL.md)**: Evidence-first fact-finding and source-grounding workflow that investigates technical, business, or cultural problem spaces, maps empirical findings by evidence strength, and surfaces unknowns before planning or action.
* **[`double-diamond`](workflows/double-diamond/SKILL.md)**: Two-phase multi-agent orchestration for complex engineering initiatives separating problem space discovery from solution space implementation with human steering gates.
* **[`intercom`](workflows/intercom/SKILL.md)**: Discover and message active Antigravity agent sessions across projects.
* **[`less-is-more`](workflows/less-is-more/SKILL.md)**: Focus on the 1 to 3 essential elements that matter and execute them well across product choices, writing, architecture, and frontend interfaces.
* **[`parallel`](workflows/parallel/SKILL.md)**: General-purpose task parallelization and agent scaling engine across concurrent subagents.
* **[`skill-optimizer`](workflows/skill-optimizer/SKILL.md)**: Meta-skill for authoring, auditing, and optimizing Agent Skills according to the official specification, trigger evaluation, and MCP setup (`https://agentskills.io/mcp`).
* **[`spike`](workflows/spike/SKILL.md)**: Pragmatic Agile spike workflow for retiring technical, design, or functional risk before committing to implementation or estimates using spec/source audits, blast-radius traces, state-table walk-throughs, and throwaway probes.
* **[`swarm-coding`](workflows/swarm-coding/SKILL.md)**: Parallelized multi-agent swarm task decomposition and coordination for complex full-stack features and refactorings.
* **[`uno-reverse`](workflows/uno-reverse/SKILL.md)**: Radical simplification, red-teaming, and Occam's Razor devil's advocate for software architecture, PRDs, agent workflows, and technical designs.

---

### 🏃 Agentic Agile (`agentic-agile/`)
Tool-agnostic Agile ceremonies and multi-agent operating rules for AI agent teams: fleet orchestration, backlog refinement, live and automated QA, narrated product showcases, and 4-phase fleet retrospectives.

* **[`fleet-orchestration`](agentic-agile/fleet-orchestration/SKILL.md)**: Multi-layer fleet ways of working covering parent-verifies-child review, cross-project messaging, review and deploy lifecycles, and board discipline.
* **[`planning`](agentic-agile/planning/SKILL.md)**: Backlog triage, story refinement to a strict Definition of Ready (DoR), change-matched verification planning, and paused sprint handoff across any Kanban board or issue tracker.
* **[`qa-session`](agentic-agile/qa-session/SKILL.md)**: Fail-closed live human-guided QA and sandboxed automated verification with change-matched review proof and verifiable bug reports.
* **[`retrospective`](agentic-agile/retrospective/SKILL.md)**: 4-phase multi-agent retrospective facilitation with strict phase isolation, reactive waiting, and plain-English visual reports.
* **[`showcase`](agentic-agile/showcase/SKILL.md)**: Agile Showcase workflow for recording stakeholder-grade, narrated product demo videos with 4-layer production sandboxing, shared-clock `1.0x` WebAudio capture, and `206` Range gallery playback.

---

### ✍️ Writing (`writing/`)
Editorial guidelines, Inverted Pyramid hierarchy, AI slop removal, social copy, and developer documentation.

* **[`buffer`](writing/buffer/SKILL.md)**: Manage, draft, schedule, and publish social media content across connected channels using the Buffer CLI.
* **[`my-voice`](writing/my-voice/SKILL.md)**: Daniela Petruzalek's personal writer voice reference (stance, British English diction, cadence, figurative posture, and personal filter), shared as a template for building your own voice skill.
* **[`plain-english`](writing/plain-english/SKILL.md)**: Universal plain-English principles for clear, high-signal communication across prose, docs, reports, slides, and UI copy, including verdict-first ordering, zero meta-commentary, zero implementation leaks, and AI-slop removal.
* **[`seo-optimizer`](writing/seo-optimizer/SKILL.md)**: Technical SEO and Generative Engine Optimization (GEO) for developer blogs and documentation, including metadata split (summary vs. description), heading hierarchies, and `llms.txt` generation.
* **[`social-copy`](writing/social-copy/SKILL.md)**: Draft, audit, and optimize high-performing technical and developer social media copy across LinkedIn, Twitter/X, Bluesky, Instagram, Reddit, and Threads.

---

### 📊 Analytics (`analytics/`)
Analytics ingestion and reporting for search performance, web traffic, social distribution, and skill usage.

* **[`buffer-analytics`](analytics/buffer-analytics/SKILL.md)**: Sync and analyze Buffer social post history and engagement metrics across LinkedIn, Twitter/X, and Bluesky.
* **[`google-analytics`](analytics/google-analytics/SKILL.md)**: Sync and analyze Google Analytics 4 (GA4) traffic, dwell time, localization performance, and outbound clicks with pre-built or ad-hoc SQL reports.
* **[`pagespeed-insights`](analytics/pagespeed-insights/SKILL.md)**: Run and debug Mobile and Desktop Lighthouse audits and 28-day CrUX Core Web Vitals (`LCP`, `INP`, `CLS`).
* **[`search-analytics`](analytics/search-analytics/SKILL.md)**: Sync and analyze Google Search Console organic search traffic, clicks, impressions, CTR, and keyword rankings.
* **[`skill-analytics`](analytics/skill-analytics/SKILL.md)**: Mine Agent Skill usage, prompt-tax and cache-adjusted ROI, and trigger attribution from conversation transcripts across all installed skill tiers.

---

### 🖌️ Design (`design/`)
Visual design languages, sticker plugin icons, and side-pane UI styling.

* **[`cat-verse-design`](design/cat-verse-design/SKILL.md)**: Visual design language for Daniela Petruzalek's Cat-Verse properties (sticker icons, side-pane UI, and shared styling rules), shared as a template for building your own design-system skill.
* **[`mcp-app-design`](design/mcp-app-design/SKILL.md)**: Design, user-journey, workspace-isolation, and security rules for building interactive Model Context Protocol (MCP) Apps.

---

## Freshness

Every skill in [skills.danicat.dev](https://skills.danicat.dev/freshness/) displays a freshness score based on recent commits.

## Graveyard

Retired skills live in the **[Graveyard](https://skills.danicat.dev/graveyard/)**:

| Skill | Lifespan | Why It Was Killed | Replacement | Command |
| :--- | :--- | :--- | :--- | :--- |
| `go-best-practices` | Feb 14 - Feb 16, 2026 | Merged into `godoctor` | [`godoctor`](coding/godoctor/SKILL.md) | `kungfu forget go-best-practices && kungfu learn godoctor` |
| `go-project-setup` | Feb 14 - Feb 16, 2026 | Merged into `godoctor` | [`godoctor`](coding/godoctor/SKILL.md) | `kungfu forget go-project-setup && kungfu learn godoctor` |
| `a2ui-developer-guide` | Feb 14 - Feb 21, 2026 | Factually incorrect (produced botched implementations) | None | `kungfu forget a2ui-developer-guide` |
| `find-examples` | Feb 14 - Mar 14, 2026 | Never used in real life | None | `kungfu forget find-examples` |
| `google-codelab-authoring` | Feb 14 - Mar 19, 2026 | Never used in real life | None | `kungfu forget google-codelab-authoring` |
| `agy-extensions` | Mar 23 - Mar 26, 2026 | Replaced by official `agy-customizations` skill | `agy-customizations` | `kungfu forget agy-extensions` |
| `experiment-analyst` | Mar 15 - Apr 7, 2026 | Niche analysis skill not meant for general use | None | `kungfu forget experiment-analyst` |
| `catalog` | Feb 14 - Apr 2026 | Unnecessary; replaced by `kungfu list` and `kungfu find` | `kungfu list` / `kungfu find` | `kungfu forget catalog` |
| `google-blog-style` | Feb 2026 - Nov 2026 | Never used in real life | None | `kungfu forget google-blog-style` |
| `veo` | Oct 2026 - Nov 2026 | Model deprecated (successor `gemini-omni` later retired) | None | `kungfu forget veo` |
| `router` | Nov 2026 | Replaced by built-in Orchestrator | Orchestrator (built-in) | `kungfu forget router` |
| `latest-version` | Feb 2026 - Nov 2026 | Obsolete | None | `kungfu forget latest-version` |
| `engineering-flow` | Aug 2026 - Nov 2026 | Superseded by dedicated workflow skills | [`discovery`](workflows/discovery/SKILL.md), [`spike`](workflows/spike/SKILL.md), [`less-is-more`](workflows/less-is-more/SKILL.md) | `kungfu forget engineering-flow` |
| `adr-template` | Jul 2026 - Nov 2026 | Merged into `design-docs` (later retired) | None | `kungfu forget adr-template` |
| `rfc-template` | Jul 2026 - Nov 2026 | Merged into `design-docs` (later retired) | None | `kungfu forget rfc-template` |
| `pyhd` | Feb 2026 - Nov 2026 | Obsolete | None | `kungfu forget pyhd` |
| `procedural-art` | Aug 2026 - Nov 2026 | Consolidated into `sprite-design` | [`sprite-design`](game-dev/sprite-design/SKILL.md) | `kungfu forget procedural-art && kungfu learn sprite-design` |
| `sprite-animation` | Aug 2026 - Nov 2026 | Consolidated into `sprite-design` | [`sprite-design`](game-dev/sprite-design/SKILL.md) | `kungfu forget sprite-animation && kungfu learn sprite-design` |
| `procedural-composer` | Aug 2026 - Nov 2026 | Split into `procedural-sfx` and `procedural-music` | [`procedural-sfx`](game-dev/procedural-sfx/SKILL.md), [`procedural-music`](game-dev/procedural-music/SKILL.md) | `kungfu forget procedural-composer && kungfu learn procedural-sfx && kungfu learn procedural-music` |
| `inverted-pyramid` | Aug 2026 - Dec 2026 | Merged into `plain-english` | [`plain-english`](writing/plain-english/SKILL.md) | `kungfu forget inverted-pyramid && kungfu learn plain-english` |
| `deslopify` | Aug 2026 - Dec 2026 | Merged into `plain-english` | [`plain-english`](writing/plain-english/SKILL.md) | `kungfu forget deslopify && kungfu learn plain-english` |
| `nano-banana` | Aug 2026 - Dec 2026 | Replaced by Antigravity native image generation | Native image generation | `kungfu forget nano-banana` |
| `gemini-omni` | Oct 2026 - Dec 2026 | Immature and untested | None | `kungfu forget gemini-omni` |
| `design-docs` | Nov 2026 - Dec 2026 | Keeping ADRs/RFCs in repos did more harm than good for coding agents | None | `kungfu forget design-docs` |
| `show-me-the-money` | Oct 2026 - Dec 2026 | Replaced by the Dreams plugin | Dreams plugin | `kungfu forget show-me-the-money` |

---

## Disclaimer

This is not an officially supported Google product.
