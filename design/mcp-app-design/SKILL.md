---
name: mcp-app-design
description: >
  Language-agnostic design language, decision trees, user-journey contracts,
  workspace-isolation, accessible dark mode, and security rules for building
  Model Context Protocol (MCP) Apps served as interactive ui:// HTML documents.
  Covers desktop-first zero-wall launches, surface selection, bound vs. unbound
  $HOME file flows, App AI vs. Host AI routing, two-tier settings, draft
  recovery, and fail-closed QA. Activate when designing, scaffolding,
  implementing, or reviewing an MCP App or its server.
license: Apache-2.0
metadata:
  category: design
  tags: "ui, architecture, workspaces, security, design-language, accessibility"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.3.2"
  catalog: https://skills.danicat.dev
---

# MCP App design

An **MCP App** is a Model Context Protocol (MCP) tool that serves an interactive HTML document (`ui://` resource, media type `text/html;profile=mcp-app`) inside a sandboxed host iframe.

This skill defines the **language-agnostic design language, user experience, and opinionated behavioural contracts** for MCP Apps. Keep every rule independent of programming language, framework, or product brand.

* **Non-UI and CLI-only plugins:** Plugins without an MCP App UI inherit only the packaging, read-only `${PLUGIN_ROOT}` / `${PLUGIN_DATA}`, and local path-safety rules; skip UI layout zones, `ui://` rules, and App AI screens.

---

## 0. Confirm identity, subtract first, and open zero-wall

Before designing or aligning a plugin, lock three choices and obey the **Desktop-First Zero-Wall Default**:

1. **Single primary surface:** Commit to one primary surface (Global, Side panel, Inline widget, or separate File viewer).
2. **AI model (canonical terminology):** Choose **Host AI** (IDE conversation agent via Zone 4 Send/Attach), **App AI** (independent plugin AI configured lazily in Settings `⌘,`), both, or pure non-AI. **Never** use `"Local AI"`, `"Local Gemini"`, or `"Local Fix"` in UI copy or docs, as those mislead users into expecting local/open-weights models.
3. **Subtract first:** List any legacy surfaces, modal walls, redundant panels, or extra setup skills to remove before adding features.
4. **Desktop-first zero-wall default:** Never block launch behind a Connect Workspace wall or a Configure App AI gate. Calling the entrypoint with `{}` must open an immediately usable interface right away.

---

## 1. Architecture decision trees

Use these four decision trees to lock surface, scope, unbound behaviour, and AI routing before writing code.

### Surface selection (Global vs. Side panel vs. Inline vs. File viewer)

```mermaid
flowchart TD
    Start["Task Scope"] --> SingleTurn{"One-turn card in chat?"}
    SingleTurn -->|Yes| Inline["Inline widget (no entrypoint, <= 450 px)"]
    SingleTurn -->|No| ByExt{"Triggered by file extension?"}
    ByExt -->|Yes| FileView["Separate file viewer (file entrypoint)"]
    ByExt -->|No| CrossProj{"Cross-project or detached from chat?"}
    CrossProj -->|Yes| Global["Global app (global entrypoint, no chat dock)"]
    CrossProj -->|No| SidePanel["Side panel app (aux_pane, 380-500 px, 4 zones)"]
```

### Bound vs. Unbound scope (single-file vs. workspace model)

```mermaid
flowchart TD
    Launch["Launch entrypoint"] --> HasWS{"Explicit workspace passed?"}
    HasWS -->|Yes| Bound["Bound mode: strictly confined to workspace/worktree"]
    HasWS -->|No| Unbound["Unbound mode: open immediately (zero wall)"]
    Unbound --> AppKind{"Single-file/creative vs. repo-runner?"}
    AppKind -->|"Creative / document app"| Scratch["scratch-resource + $HOME Open/Save via MCP server"]
    AppKind -->|"Repo-runner / build tool"| Preview["readonly-preview + safety envelope (no repo writes)"]
    Unbound -.->|"User clicks Zone 1 Bind icon"| Handshake["Lock UI (inert + Cancel) -> bind_token or bind_error"]
```

### App AI vs. Host AI routing

```mermaid
flowchart TD
    Action["User triggers AI action"] --> Who{"Needs repo/multi-file chat reasoning?"}
    Who -->|Yes| HostAI["Host AI: Zone 4 Attach / Send (IDE agent)"]
    Who -->|No| AppAI["App AI: Zone 2 or Global trigger (plugin backend)"]
    AppAI --> HasCreds{"App AI credentials configured?"}
    HasCreds -->|Yes| RunAppAI["Run App AI -> stage reversible preview (Accept/Reject)"]
    HasCreds -->|No| LazyPrompt["Open Configure App AI lazily (Enterprise/ADC or API Key)"]
```

* **Handle empty `{}` launches:** Make every entrypoint argument optional so `{}` opens a working view immediately.
* **Keep inline widgets compact and native:** Ship a native `ui://` inline tool (never ad-hoc HTML embeds), set `prefersBorder: false`, keep at most one compact control row with no nested scroll boxes, and emit `ui/notifications/size-changed` promptly.
* **Isolate `file` viewers on a separate tool:** Never combine `file` and `aux_pane` on one tool. Save edits eagerly because file viewer tabs destroy immediately on close (see [references/antigravity-host.md](references/antigravity-host.md)).

---

## 2. Side panel architecture

### Four interaction forms

1. **Form 1 (Host AI operates the app):** The host agent calls a tool to update the open pane in place.
2. **Form 2 (User collaborates with Host AI):** Gate Zone 4 on advertised host chat capabilities. Keep **Send** (`⌘↵`, immediate `ui/message`, checking response error flags) and **Attach** (`⇧⌘↵`, `ui/update-model-context` with an **Attached** banner and **Clear** button) distinct; never pass identical text to both.
3. **Form 3 (Direct local edit):** Local edits, previews, and deterministic checks with zero AI calls.
4. **Form 4 (Optional App AI):** Fast, focused AI edits run by the plugin backend using its own credentials (prompted lazily on first click). Stage output as a reversible preview (`Accept` / `Reject` or one atomic undo step) and save accepted edits to disk immediately.

### Four-zone layout (`380` to `500 px` wide)

* **Zone 1 (Top header):** App icon, bare target name (`proposal.md`, `hero.psd`, or `Untitled`), primary mode buttons, compact **Bind** icon (when unbound or showing linked-worktree branch icon), and **Settings (`⌘,`)**. Keep raw metrics and shorthand tags (`wt`) out of the header.
* **Zone 2 (Contextual strip):** Active tool options (Form 3) and **every Form 4 App AI helper**. Collapse in read-only modes.
* **Zone 3 (Primary stage):** Main canvas, editor, or viewport. Open pickers and inspectors as inline drawers, not popups.
* **Zone 4 (Agent Dock):** Reserved strictly for Form 2 (**Attach** and **Send** to **Host AI**); keep **App AI** out. Set `"hideFloatingComposer": true` on `aux_pane`.

### Plain-text message envelope (`ui/message`)

Omit raw Markdown (`###`, `**`, triple backticks) and format programmatic turns cleanly:

```text
[<App Name> · <Context Type>]
<Optional user note>
File: <relative or canonical path>
Worktree: <branch name> (linked)   # Include ONLY for linked worktrees
Resource: <optional mcp resource uri>
Target: <optional selection, layer, or line range>
Context: <concise structured summary>
```

---

## 3. Bound vs. Unbound files, Bind rejection, and Draft recovery

Read [references/user-journeys.md](references/user-journeys.md) for complete step-by-step flows across all four surfaces.

* **Unbound `$HOME` Open/Save (no `<a download>`):** In unbound mode, creative/document apps browse, open, and save files under `$HOME` through the local MCP server (with symlink and OS credential-dir containment) and display the **real saved filesystem path**. **Never** rely on `<a download>` inside sandboxed webviews. In bound mode, keep file access strictly inside the active workspace or linked Git worktree.
* **Unbound degraded modes:** Creative/document apps use `scratch-resource` mode (writable blank draft + scratch MCP resource handoff to **Host AI**). Repo-runner/build apps use `readonly-preview` mode with a clear safety envelope (inspect safely, no repo mutations until bound).
* **Explicit Bind rejection (`bind_error`):** Clicking the compact Zone 1 Bind icon locks interactive controls (`inert`) with a visible **Cancel** action while requesting a single-use `bind_token`. If the conversation has no active workspace, the host agent immediately replies with `bind_token` + `bind_error` so the UI unlocks right away with an inline notice instead of spinning.
* **Draft recovery (STD-1 & STD-2):** Never block launch with a recovery modal. Show a non-intrusive inline toolbar banner (`Open draft` / `Dismiss`) scoped to `<workspace>/.<app>/drafts/` when bound (**STD-1**) and `${PLUGIN_DATA}/drafts/` when unbound (**STD-2**).
* **Stateless per-request server:** Hold zero process-global active-workspace state, skip deprecated `roots/list`, keep `tools/list` and `resources/list` worktree-agnostic, and accept explicit optional `workspace` and `target` on every call. Global apps stay read-only on linked worktrees by default.

---

## 4. Visual accessibility, Two-Tier Settings, and runtime rules

1. **Accessible Dark Mode (WCAG 2.2 AA + Material Design 3) & opaque surfaces:**
   * **Separate System mode from explicit Light/Dark overrides:** Apply host CSS theme tokens on connect and `host-context-changed` (with fallbacks) **only when the app is following the host theme (System mode)**. When the user selects an explicit Light or Dark override inside the app, ignore incoming host theme tokens and clear any mismatched host inline CSS variables on `:root` so a Light host never overwrites dark surfaces or breaks text contrast (and vice versa).
   * Use elevated dark neutral surfaces (`#181A20` to `#282C36`, never pure `#000` chrome with dim icons) and desaturated accents in Dark Mode.
   * Enforce **`>= 4.5:1`** text contrast (including secondary/metadata text and banners) and **`>= 3:1`** non-text UI contrast (icons, input borders, swatches, focus rings).
   * Back floating tooltips with 100% opaque inverse colours (`#f8fafc` on `#18181b` in Light; reversed in Dark), and derive elevated drawer surfaces (`--ui-surface-highest`) from opaque `--ui-surface`, never translucent tokens.
   * Isolate floating overlays, tooltips, and menus inside Shadow DOM roots (or scoped overlay roots) so document or canvas styles never bleed into app chrome.
2. **Icons, clean UI copy, and container layout:** Draw inline `24x24` (`1.75px` stroke) monochrome SVG icons with zero OS emojis. Enforce three copy rules: zero design-spec meta-commentary (`Layer 1`, `Read-Only`, `mode 0600`), zero volunteered plumbing/internals, and zero vanity metrics. Use CSS `@container` queries (not viewport breakpoints), unique inline SVG `<filter>`/`<linearGradient>` IDs, and `overflow: visible`.
3. **One Settings dialog with Two-Tier Settings + lazy App AI auth:** Reserve native `<dialog closedby="any">` strictly for Settings (with a backdrop-click fallback where unsupported). Keep folder pickers and document actions out of Settings, never bucket two distinct options into one control, and expose:
   * **General settings (`${PLUGIN_DATA}/settings.json`):** User-level defaults across sessions (never secrets).
   * **Workspace overrides (`<workspace>/.<app>/settings.json`):** Per-workspace settings visible alongside General with per-key override indicators and reset controls (never secrets; linked worktrees inherit repository identity).
   * **App AI credentials (`${PLUGIN_DATA}/.env`, `0600`):** Isolated, concurrency-safe in-process hot reload without mutating process-global env, plus `<plugin> setup auth` CLI and a 1-line `rules/AGENTS.md` rule (no `skills/setup-ai/SKILL.md` or setup chips). Show an **App AI Authentication** card in Settings opening the 2-tab **Configure App AI** screen (also opened lazily on first App AI click; never auto-closes before **Continue**). See [references/auth-and-security.md](references/auth-and-security.md).
4. **Save eagerly, single-file bundle, and read-only `${PLUGIN_ROOT}`:** Persist edits eagerly (hosts unload iframes without teardown warnings), guard concurrent agent/human edits, inline all CSS/JS into one HTML file without unapproved CDNs, return plain-text `content` for CLI parity, and treat `${PLUGIN_ROOT}` as **strictly read-only** (all runtime writes and binary caches go under `${PLUGIN_DATA}`; see [references/antigravity-host.md](references/antigravity-host.md)).

---

## 5. Security non-negotiables and fail-closed QA

Read [references/auth-and-security.md](references/auth-and-security.md) for full confinement, CSP, and loopback hardening rules.

1. **Zero secrets in model output, chat, iframes, or settings JSON:** Never place keys/tokens in `CallToolResult.content`, chat transcripts, iframes, or `settings.json`.
2. **Gate sensitive app-only tools on UI capability:** Mark UI-only, App AI, and token tools `visibility: ["app"]` **and** verify `io.modelcontextprotocol/ui` on `initialize`.
3. **Gesture-only chat bridge and escaped text:** Fire `ui/message` and `ui/update-model-context` strictly inside direct user click/keystroke handlers; render untrusted text safely (never raw HTML).
4. **Strict path confinement, CSP, and loopback servers:** Keep `default-src 'none'` CSP, prefer OS/runtime kernel-enforced root confinement (blocking real OS credential stores like `.ssh`, `Library/Keychains`), and bind any loopback server strictly to `127.0.0.1` with strict `Host` validation, an automatic per-session token (iframe memory only), and `Access-Control-Allow-Origin: *`.
5. **Programmatic tool parity for automated QA and co-editing:** Because embedded MCP App webviews live inside sandboxed IDE iframes, any MCP App intended for automated agent-driven QA or full **Host AI** co-editing MUST expose programmatic MCP tools mirroring core human actions against canonical server-owned state rather than trapping state exclusively in client-side click handlers. Apps exposing this parity support automated QA cleanly, while client-only visual gestures remain human-guided.
6. **Fail-closed real-Chromium QA:** Run automated Playwright checks in real Chromium covering Light and Dark mode WCAG contrast (`>= 4.5:1` text, `>= 3:1` non-text), including explicit Dark Mode while the host runs in Light Mode, narrow panel widths, unbound `$HOME` open/save, `bind_error` rejection, draft recovery, and zero console/page errors. Fail closed on missing browsers or failing checks; never silently skip.

---

## 6. Pre-ship checklist

- [ ] **Zero-wall desktop default:** `{}` opens immediately usable with no Connect Workspace or Configure App AI launch wall; App AI prompts lazily on first click and uses strictly **App AI** / **Host AI** labels (never `"Local AI"` / `"Local Fix"`).
- [ ] **Surface, unbound & Bind contracts:** Single primary surface locked, unbound uses `scratch-resource` (`$HOME` Open/Save via MCP server, zero `<a download>`) or `readonly-preview`, Zone 1 Bind locks with `inert` + Cancel and handles `bind_error` immediately, and `rules/AGENTS.md` enforces exact workspace binding/rejection.
- [ ] **Two-tier Settings & draft recovery:** One `<dialog closedby="any">` Settings modal separates General (`${PLUGIN_DATA}/settings.json`) and Workspace (`<workspace>/.<app>/settings.json`) with zero secrets; draft recovery uses an inline banner (`Open draft` / `Dismiss`) scoped to `<workspace>/.<app>/drafts/` (bound) or `${PLUGIN_DATA}/drafts/` (unbound).
- [ ] **Accessible Dark Mode & isolation:** Host theme tokens applied only in System mode (mismatched host inline CSS variables cleared or ignored under explicit Light/Dark overrides), `#181A20`-`#282C36` dark surfaces, `>= 4.5:1` text / `>= 3:1` non-text contrast verified in real Chromium (including Dark Mode while the host is running in Light Mode), opaque tooltips and `--ui-surface-highest`, Shadow-DOM overlay isolation, `@container` layout, `24x24` SVG icons, zero OS emojis.
- [ ] **Security, packaging, tool parity & fail-closed QA:** `io.modelcontextprotocol/ui`-gated app-only tools, zero secrets in chat/iframe/settings, programmatic MCP tool parity for server-owned state (when supporting automated QA or full Host AI co-editing), read-only `${PLUGIN_ROOT}` (no `PLUGIN_ROOT`/`PLUGIN_DATA` in `mcp_config.json` `env`, binaries in `${PLUGIN_DATA}/bin/`), loopback `127.0.0.1` + strict `Host` + per-session token + `ACAO: *`, and fail-closed real-Chromium Playwright QA passing.

---

## Detailed references

* **Surface user journeys:** [references/user-journeys.md](references/user-journeys.md) (desktop-first unbound/bound flows, `bind_error` handshake, draft recovery, and AI vs. non-AI journeys across all 4 surfaces).
* **Auth and security playbook:** [references/auth-and-security.md](references/auth-and-security.md) (`${PLUGIN_DATA}/.env`, lazy **Configure App AI**, isolated hot reload, `<plugin> setup auth`, path confinement, CSP, loopback HTTP, and Shadow-DOM isolation).
* **Antigravity host contract:** [references/antigravity-host.md](references/antigravity-host.md) (extensions, host limits, `antigravity-file://` `10 MiB` contract, `v2.41.0+` inline policy, read-only `${PLUGIN_ROOT}` vs. `${PLUGIN_DATA}`, compiled-binary distribution, and fail-closed Chromium QA).
