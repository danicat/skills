---
name: mcp-app-design
description: >
  Language- and brand-agnostic standard for Model Context Protocol (MCP) Apps
  served as ui:// HTML documents. Covers zero-wall launches, surface choices,
  100% UI-to-AI tool parity, live state sync, direct Folder Switcher and $HOME
  file access, App AI vs. Host AI handoffs, Light/Dark overrides, settings,
  error copy, security, and fail-closed QA. Use when designing, building, or
  auditing an MCP App.
license: Apache-2.0
metadata:
  category: design
  tags: "ui, architecture, workspaces, security, design-language, accessibility, tool-parity"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.7.0"
  catalog: https://skills.danicat.dev
---

# MCP App design

An **MCP App** is a Model Context Protocol (MCP) tool that serves an interactive HTML document (`ui://`, media type `text/html;profile=mcp-app`) inside a sandboxed host iframe.

This standard defines **language- and brand-agnostic UX, tool parity, and security rules** for MCP Apps.

* **Non-UI and CLI-only plugins:** Follow only packaging, read-only `${PLUGIN_ROOT}` / `${PLUGIN_DATA}`, and local path-safety rules. Skip UI zones, `ui://` rules, and App AI screens.

---

## 0. Core launch rules

Lock four choices before coding:

1. **One primary surface:** Pick Global, Side panel, Inline widget, or a separate File viewer.
2. **Exact AI labels:** Call the IDE chat agent **Host AI** and plugin-owned backend AI **App AI** (configured lazily in Settings `⌘,`). Never write `"Local AI"`, `"Local Fix"`, `"coding agent"`, or `"Configure AI support"`.
3. **Subtract first:** Cut extra surfaces, launch walls, redundant panels, and per-plugin setup skills before adding features.
4. **Open zero-wall on `{}`:** Never block launch behind a Connect Workspace screen or an App AI auth gate. Calling the entrypoint with `{}` opens a working view right away (honoring optional size or tab params). If opened outside an MCP host, show a plain standalone notice instead of blank loaders.

---

## 1. Architecture decision trees

### Surface choice

```mermaid
flowchart TD
    Start["Task Scope"] --> SingleTurn{"One-turn card in chat?"}
    SingleTurn -->|Yes| Inline["Inline widget (no entrypoint, <= 450 px)"]
    SingleTurn -->|No| ByExt{"Opened by file extension?"}
    ByExt -->|Yes| FileView["Separate file viewer (file entrypoint)"]
    ByExt -->|No| CrossProj{"Cross-project or detached from chat?"}
    CrossProj -->|Yes| Global["Global app (global entrypoint, no chat dock)"]
    CrossProj -->|No| SidePanel["Side panel app (aux_pane, 380-500 px, 4 zones)"]
```

### Folder scope and zero-wall launch

```mermaid
flowchart TD
    Launch["Launch entrypoint"] --> HasWS{"Explicit workspace passed?"}
    HasWS -->|Yes| OpenWS["Open workspace/worktree directly (full access under $HOME)"]
    HasWS -->|No| ZeroWall["Open right away on {} (zero wall, even in a new chat)"]
    ZeroWall --> AppKind{"App kind?"}
    AppKind -->|"Creative / doc app"| Scratch["Writable blank draft + $HOME Open/Save + Folder Switcher"]
    AppKind -->|"Project / repo app"| Switcher["Top-bar Folder Switcher (Browse... + Recent) + optional demo"]
    Switcher --> OpenLocal["User picks any folder under $HOME -> immediate full access"]
```

### App AI vs. Host AI routing

```mermaid
flowchart TD
    Action["User triggers AI action"] --> Who{"Needs repo or multi-file reasoning?"}
    Who -->|Yes| HostAI["Host AI: Zone 4 Attach / Send (IDE agent)"]
    Who -->|No| AppAI["App AI: Zone 2 or Global trigger (plugin backend)"]
    AppAI --> HasCreds{"App AI credentials ready?"}
    HasCreds -->|Yes| RunAppAI["Run App AI -> preview or background job"]
    HasCreds -->|No| LazyPrompt["Open Configure App AI lazily (ADC or API Key)"]
```

* **Inline widgets and mini-apps:** Ship a native `ui://` inline tool (never raw HTML embeds). Set `prefersBorder: false` and `scrollable: false`, keep at most one control row with no inner scroll boxes, and emit `ui/notifications/size-changed` within `100 ms`. Interactive mini-apps (checklists, batch reviews) never mutate server state directly. On **Submit / Send**, post one structured plain-text envelope via `ui/message` and lock the card read-only right away so scrollback cards cannot fire duplicate writes (see [references/user-journeys.md](references/user-journeys.md)).
* **File viewers:** Put `file` on its own tool (never mixed with `aux_pane`). Save edits eagerly because file viewer tabs destroy right when closed (see [references/antigravity-host.md](references/antigravity-host.md)).

---

## 2. Side panel layout and Host AI handoffs

### Four interaction forms

1. **Form 1 (Host AI drives the app):** Host AI calls model-visible tools to update server state and refresh the open pane in place.
2. **Form 2 (User collaborates with Host AI):** Gate Zone 4 on host chat capabilities. Keep **Send** (`⌘↵`, `ui/message`) and **Attach** (`⇧⌘↵`, `ui/update-model-context` with chip `label` metadata and an **Attached / Clear** banner) distinct. Never pass identical text to both.
3. **Form 3 (Direct local edits):** Local edits and checks with zero AI calls.
4. **Form 4 (Optional App AI):** Plugin-backend AI configured lazily on first click.
   * **Reversible edits:** Stage edits to user-authored content (docs, canvases, assets) as `Accept` / `Reject` previews or one atomic undo step, saving accepted edits right away. Background metadata jobs (summaries, tags) may write derived fields directly.
   * **Cancellable runs:** Any App AI call over `5 s` (Global or Side panel) needs a working `Cancel` button, using a polled background job when runs can near the `60 s` tool ceiling.

### Four-zone layout (`380` to `500 px` wide)

* **Zone 1 (Header):** Never repeat `[App icon] <App Name>` inside Zone 1 directly beneath the host tab bar (which already renders the plugin icon and app name).
  * **Document-scoped side panels:** Show `App icon` + bare active target name (`proposal.md`, `hero.psd`, or `Untitled`) without repeating the app name.
  * **Global apps and non-document side panels** (such as companion panes with no active file target): Show the bespoke wordmark logo (or the active view or item title) instead of repeating `[App icon] <App Name>`.
  * Follow the header identity with `optional compact file actions` (`New`/`Open`/`Save`) · `mode buttons` · `Folder Switcher` (`Browse...` + Recent folders; shows monochrome `branch icon` with opaque `repo · branch` tooltip on linked worktrees) · `Settings (⌘,)`. Keep raw metrics, worktree tags, `Preview` badges, and `Bind to Workspace` buttons out. Use CSS `@container` queries, never `@media` viewport breakpoints.
* **Zone 2 (Contextual strip):** Active local options (Form 3) and **all Form 4 App AI buttons**. Collapse in read-only views.
* **Zone 3 (Stage):** Main canvas, editor, or viewport. Open pickers as inline drawers, not popups. Provide a local create fallback if `+ New` normally sends `ui/message` and chat is unavailable.
* **Zone 4 (Agent Dock):** Strictly Form 2 (**Attach** and **Send** to **Host AI**). Keep App AI out and set `"hideFloatingComposer": true` on `aux_pane`.

### Distinct `Attach` vs. `Send` payloads (plain text, zero Markdown)

Format plain-text lines cleanly (`File:`, `Worktree:` only for linked worktrees, `Resource:`, `Target:`, `Context:`) and follow **one canonical pointer by file ownership** (never mix `File:` and `Resource:` for the same item, and never emit raw `file://` URLs in chat text):

* **User-owned files on disk** (any opened project folder, linked worktree, or saved `$HOME` file): emit `File:` only (plus `Workspace:` when a project-scoped app has no single active file). Flush pending UI edits to disk before firing **Attach** or **Send** so Host AI reads exact live bytes with native file tools (`read_file`, `edit_file`, `git`). Do not register `resources/read` handlers for regular workspace files.
* **Plugin-owned scratch state** (unsaved scratch drafts under `${PLUGIN_DATA}/scratch/`): emit `Resource: <app>://scratch/...` only (never an internal `File:` path). On **Attach** (`ui/update-model-context`), include a `{ type: "resource_link" }` block gated on `hostCapabilities.updateModelContext.resourceLink` and collapse `text` + `resource_link` into one composer pill via `_meta["com.google.antigravity/ui"].group`.
* **Staged local binaries** (PNG, MP4): emit `File: <absStagedPath>` so Host AI inspects images and video directly in one `read_file` call without base64 offload limits (add `resource_link` only when explicitly targeting remote hosts without local file access).

| Control | Wire method | Example payload |
| :--- | :--- | :--- |
| **Attach (`⇧⌘↵`)** | `ui/update-model-context` (+ chip `label`; grouped `resource_link` for scratch) | `[App · Context]`<br>`File: docs/guide.md`<br>`Target: Section 2 (lines 40-62)`<br>`Context: Active draft attached for reference.` |
| **Send (`⌘↵`)** | `ui/message` (text-only on Antigravity; check error flag) | `[App · Request]`<br>`Tighten the opening paragraph for clarity.`<br>`File: docs/guide.md`<br>`Target: Section 2 (lines 40-62)` |

---

## 3. 100% UI-to-AI tool parity and live state sync

Read [references/tool-parity.md](references/tool-parity.md) for full patterns and the copy-ready 1:1 parity table.

### Tool visibility matrix

Share one backend handler between the UI and model-visible tools so behavior never drifts:

| Action bucket | Visibility | Rule |
| :--- | :--- | :--- |
| **Core data & workflow actions** (list, search, read, create, edit, delete, schedule, analytics, drafts, export, jobs) | **Model + App** | Always expose to Host AI. Require a preview step + explicit `confirmed: true` on destructive actions (permanent delete, worktree removal, bulk purge). |
| **Non-secret settings & AI readiness** (`get`, `set`, `reset`, `list_models`, `test_model`) | **Model + App** | Expose non-secret config plus secret-free `auth: { configured, backend }` so Host AI can check readiness before calling App AI tools. |
| **Specialized App AI pipelines** (media, research, batch runs) | **Model + App** (when headless/automation needs them) or **App-only** | Keep secrets out of model tools. Fail fast pointing to Settings -> **Configure App AI** when unconfigured. |
| **Credentials & client gestures** (auth writes, upload tokens, pan/zoom/fit, live mic, clipboard, file/folder picker, image proxy) | **App-only (`app_*`)** | Mark `visibility: ["app"]` **and** gate on `io.modelcontextprotocol/ui`. |

* **Compact tool surface:** Prefer **4 to 8 action-multiplexed tools** (`<app>_<domain>(action: ...)`) plus `open_<app>`, or small verb-noun CRUD tools (`add|update|delete_<entity>`). Prefix UI-only tools with `app_*`.
* **Reverse parity:** When an AI tool gains richer options before the UI does, either add matching UI controls or note the gap explicitly.
* **MCP over CLI:** In hybrid CLI+MCP plugins, agents call model-visible MCP tools by default so open views and running jobs stay in sync. Reserve CLI commands for scripts or cron.
* **Settings-gated optional tools (`tools/list_changed`):** Gate optional inline mini-apps or overlapping tools behind a non-secret Settings toggle (**default: enabled**). Standalone installs work out of the box. When toggled, dynamically unregister or re-register the gated tool(s) and emit `notifications/tools/list_changed` so Host AI sees the update with no restart (see [references/tool-parity.md](references/tool-parity.md)).

### State registry and live UI-to-server sync

1. **Per-workspace and multi-scope state registry:** Never hold one process-global singleton canvas or workspace. Key canonical in-memory state by explicit `workspace` (or scope/document ID) in a bounded registry and pass that key on every call. In multi-scope Global apps (multiple boards, projects, or repos), never let a human's active UI dropdown silently redirect an agent's write; require an explicit scope ID (or unique item-prefix routing) and fail fast when omitted across multiple scopes.
2. **Concurrent edit merge:** Track a monotonic integer `revision` (plus `updatedAt`) under a server lock. UI saves pass `baseRevision` and deletion tombstones so concurrent AI additions merge without wiping human edits or reviving deletions.
3. **Dual-path live refresh (data AND settings):**
   * Calling `open_<app>(...)` refreshes an open pane **in place** without flashing a full-screen loader.
   * Run a lightweight visibility-gated revision sync (`app_sync_*`) carrying **both data and settings revisions** so headless edits and `update_settings` apply live in manually opened tabs. Pause while the user types or saves, and show a calm reconnect notice on failure (never empty `.catch(() => {})`).

---

## 4. Direct Folder Switcher, `$HOME` files, and draft recovery

Read [references/user-journeys.md](references/user-journeys.md) for complete surface flows.

* **No `Bind to Workspace` or `Preview` vs. `Bound` split:** Never ship a `Bind to Workspace` button, `bind_token` / `bind_error` chat handshake, or artificial read-only `Preview` mode. Opening a side-panel app from the sidebar in a brand-new chat (before any chat message is sent) must work immediately on frame 1 with zero handshake friction.
* **Direct Folder Switcher (`Browse...` + Recent folders):** Place an always-active **Folder Switcher** in Zone 1 (and in project empty states) so users can open or switch to any folder under `$HOME` via `Browse...` or 1-click **Recent folders** (persisted under `${PLUGIN_DATA}`). Opening a folder grants immediate full read, write, and run access (confined to `$HOME` via `pathguard`) and loads `<workspace>/.<app>/settings.json` overrides.
* **Silent Host AI routing:** Model-visible tools (including `open_<app>`) still accept an explicit optional `workspace` argument so chat-launched panes open straight onto the active project or linked worktree. Side-panel Agent Dock handoffs (**Attach** / **Send**) include the currently open folder or file path automatically in the plain-text envelope.
* **Local `$HOME` Open/Save:** Creative and document apps browse, open, and save under `$HOME` via the local MCP server (never `<a download>`) and show the **real saved path**.
* **Draft recovery (`STD-1` / `STD-2`):** Show an inline toolbar banner (`Open draft` / `Dismiss`) scoped to `<workspace>/.<app>/drafts/` when a project folder is open (**STD-1**) or `${PLUGIN_DATA}/drafts/` for scratch drafts (**STD-2**). Never pop a blocking modal on launch.
* **Stateless routing:** Skip `roots/list`; keep `tools/list` and `resources/list` worktree-agnostic. Global apps stay read-only on linked worktrees by default.
* **Migration notes for existing side-panel apps (`game-studio`, `paint-studio`, `speedgrapher`, `ghostwriter`, `purrcast`):** Delete `bind_token`, `bind_error`, `app_wait_workspace_bind`, `Preview` badges, disabled `Bind to Workspace` tooltips/toasts, and `[App · Connect Workspace]` rules from `rules/AGENTS.md`; replace them with the shared **Folder Switcher** (`Browse...` + Recent folders).

---

## 5. Light/Dark overrides, Settings, and error copy

### Accessible Light and Dark Mode (WCAG 2.2 AA)

* **`System | Light | Dark` in every app:** Every MCP App (AI or non-AI, Global or Side panel) exposes a Theme picker labeled **`System`**, **`Light`**, and **`Dark`** (never `"Host"` or `"Follow Host"`).
* **Isolate explicit overrides:** Apply host `ctx.styles.variables` and `ctx.styles.css` **only in `System` mode**. Under explicit **Light** or **Dark** (including after async preference load), ignore host theme updates and strip prior host inline `--color-*` variables from `:root.style`.
* **Elevated surfaces and contrast:** Use `#181A20` to `#282C36` neutral dark surfaces. Hold **`>= 4.5:1`** text contrast (pair accent fills with `--ui-on-accent`) and **`>= 3:1`** non-text contrast (never dim active icons to `opacity: 0.45`).
* **Opaque Shadow-DOM overlays:** Mount floating tooltips (`#f8fafc` on `#18181b` in Light; reversed in Dark), HUDs, and `--ui-surface-highest` drawers as opaque surfaces inside Shadow DOM. Replace native `title="..."` attributes with opaque tooltips.
* **Icons and layout:** Inline `24x24` (`1.75px` stroke) monochrome SVGs, unique `<filter>`/`<linearGradient>` IDs, `overflow: visible`, zero OS emojis, and CSS `@container` queries.

### Settings contract (Global Single-Tier vs. Side Panel Two-Tier)

Use one `<dialog closedby="any">` Settings modal (one concept per card; never `&` headings like `"Models & Paths"`):

1. **Match tiers to surface:** Side panels show **General** (`${PLUGIN_DATA}/settings.json`) and **This Workspace** (`<workspace>/.<app>/settings.json`) with override badges and resets. Global apps show **General** only and omit the workspace bar (multi-scope Global apps may pair global defaults with per-scope overrides). Where an app lets users pick an AI model, ship one sensible default model ID plus optional free-text per-scope override inputs (blank inherits default) rather than hardcoded model dropdowns or allowlists.
2. **One canonical file and save model:** Store all non-secret settings in `${PLUGIN_DATA}/settings.json` (never split into `preferences.json` or drift UI vs. tool keys; zero secrets). Pick either **all eager-save** (show `"Saved"` only after an edit) or **one bottom Save bar**; never stack multiple Save buttons or hide side effects behind toggles.
3. **Lazy App AI auth (`${PLUGIN_DATA}/.env`, `0600`):** Hot-reload credentials into an isolated in-process store. Ship `<plugin> setup auth` CLI plus a 1-line `rules/AGENTS.md` rule (no `skills/setup-ai/SKILL.md`). Show an **App AI Authentication** card opening the 2-tab **Configure App AI** screen (also opened lazily on first App AI click; never auto-closes before **Continue**). See [references/auth-and-security.md](references/auth-and-security.md).

### Actionable plain-English errors and toasts

* **Explicit tones:** Pass `info`, `success`, `warning`, or `danger` explicitly. Never guess toast tone with regex on message text.
* **Cause + next step:** State what failed, why, and the recovery step (no dead-end `"Copy failed"` or `"Unexpected error"`).
* **Zero plumbing leaks:** Keep raw OS errors, RPC names (`ui/message`), internal block IDs, API enums, HTTP headers, wrong-OS names (`"Finder"` on Linux/Windows), `launchd`, `mode 0600`, `"Layer 1"`, `"scratch sessions"`, and raw stack traces out of visible chrome.

---

## 6. Security rules and fail-closed QA

Read [references/auth-and-security.md](references/auth-and-security.md) for full hardening details.

1. **Zero secrets in model output, chat, iframes, or settings JSON.**
2. **Gate sensitive `app_*` tools on `io.modelcontextprotocol/ui`** in addition to `visibility: ["app"]`.
3. **Gesture-only chat bridge and escaped text:** Fire `ui/message` and `ui/update-model-context` only inside direct user click/key handlers; never render untrusted HTML.
4. **Confinement, CSP, read-only `${PLUGIN_ROOT}`, shared data, and loopback HTTP:** Keep `default-src 'none'` CSP, prefer kernel-enforced roots (blocking `.ssh`, `Library/Keychains`), treat `${PLUGIN_ROOT}` as **strictly read-only** (binary caches, host-local runtime files, and non-shared plugin state stay under `${PLUGIN_DATA}`), and bind any loopback server to `127.0.0.1` with strict `Host` checks, a per-session token (iframe memory only), and `Access-Control-Allow-Origin: *`. Use `~/.agents/<plugin-name>` **only** for persistent data that must be shared between Antigravity App and `agy` CLI, or across multiple agent hosts (such as Antigravity and Claude), overridable via `--data-dir` or `<PLUGIN>_DATA_DIR`; keep everything else in `${PLUGIN_ROOT}` and `${PLUGIN_DATA}`.
5. **Browser-free CI and direct host verification:**
   * **Automated CI (browser-free):** Run bundle checks, manifest validation, unit tests, server confinement/parity tests, and zero-secret checks on every push.
   * **Direct visual verification in the MCP host (pre-ship):** Inspect WCAG `>= 4.5:1` / `>= 3:1` contrast and live behavior directly inside the MCP host across System Light, System Dark, explicit Light/Dark overrides, narrow `@container` layouts, direct Folder Switcher (`Browse...` + Recent folders) in a brand-new chat, `$HOME` Open/Save, and draft recovery.

---

## 7. Pre-ship checklist

- [ ] **Zero-wall launch & canonical copy:** `{}` opens usable right away (including in a brand-new chat with zero messages sent); uses **App AI**, **Host AI**, **Configure App AI**, and **System**; explicit toast tones and plain recovery copy.
- [ ] **100% UI-to-AI tool parity & live sync:** Completed 1:1 parity matrix (see [references/tool-parity.md](references/tool-parity.md)), per-workspace state registry, and dual-path live refresh for data and settings.
- [ ] **Folder Switcher, `$HOME` files, Settings, & drafts:** Always-active Zone 1 **Folder Switcher** (`Browse...` + Recent folders, zero `Bind to Workspace` or `Preview` split), `$HOME` Open/Save via MCP (no `<a download>`), Single-Tier (Global) or Two-Tier (Side panel) `settings.json` with one save model, secret-free `auth` readiness in `get_settings`, and inline draft banners (`STD-1`/`STD-2`).
- [ ] **Theme isolation & security:** Explicit Light/Dark strips host inline CSS vars and `ctx.styles.css`, `#181A20`-`#282C36` dark surfaces, opaque Shadow-DOM tooltips/HUDs, `io.modelcontextprotocol/ui`-gated `app_*` tools, read-only `${PLUGIN_ROOT}` (`${PLUGIN_DATA}/bin/` cache), browser-free CI passing, and direct visual verification in the MCP host (System Light, System Dark, explicit Light/Dark overrides, narrow `@container` layouts, Folder Switcher in a new chat, `$HOME` Open/Save, and draft recovery).

---

## Detailed references

* **Tool parity & live sync:** [references/tool-parity.md](references/tool-parity.md)
* **Surface user journeys:** [references/user-journeys.md](references/user-journeys.md)
* **Auth, Settings, & security:** [references/auth-and-security.md](references/auth-and-security.md)
* **Antigravity host contract:** [references/antigravity-host.md](references/antigravity-host.md)
