---
name: mcp-app-design
description: >
  Design, user-journey, workspace-isolation, and security rules for building
  Model Context Protocol (MCP) Apps served as interactive ui:// HTML documents.
  Covers surface selection and AI vs. non-AI user journeys (global, side panel,
  inline, file viewer), side-panel interaction forms, four-zone layout, opaque
  theming, stateless worktree handling, and auth boundaries. Activate when
  designing, scaffolding, implementing, or reviewing an MCP App or its server.
license: Apache-2.0
metadata:
  category: design
  tags: "ui, architecture, workspaces, security, design-language"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.4"
  catalog: https://skills.danicat.dev
---

# MCP App design

An **MCP App** is a Model Context Protocol (MCP) tool that serves an interactive HTML document (`ui://` resource, media type `text/html;profile=mcp-app`) inside a sandboxed host iframe.

This skill defines the **language-agnostic design language, user experience, and opinionated behavioural contracts** for MCP Apps (complementing low-level SDK and packaging guides wherever choices are open). Keep every decision independent of programming language or runtime.

* **Non-UI and CLI-only plugins:** Plugins without an MCP App UI inherit only the packaging, read-only `${PLUGIN_ROOT}` / `${PLUGIN_DATA}`, and local path-safety rules; skip the UI layout zones, `ui://` rules, and the **Configure AI support** screen.

---

## 0. Confirm identity and subtract first

Before designing a new plugin or aligning an existing one, lock three decisions upfront:

1. **Single primary surface:** Commit to one primary surface below (Global, Side panel, Inline widget, or separate File viewer) instead of stretching one layout across multiple surfaces.
2. **AI model:** Choose one explicit mode: separate plugin-owned AI credentials, host chat AI only, or pure non-AI.
3. **Subtract first:** List any legacy surfaces, degraded fallback modes, redundant panels, or extra setup skills to delete before adding new features.

---

## 1. Pick one primary surface

Choose one primary surface from the user's task scope instead of stretching one layout across multiple surfaces:

| Surface | Entrypoint | Best suited for | Link to chat | AI sign-in (when used) | Typical shape |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Global app** | `global` | Work across projects, or managing the agent and its own files | None (separate from chat) | Needs its own sign-in | Full-page workspace (master-detail transitions or multi-pane) with no bottom chat bar |
| **Side panel app** | `aux_pane` | Iterative work inside one active project | Docked beside an active chat | Host model for chat; own sign-in for optional built-in AI | Narrow vertical workbench (`380` to `500 px` wide) with a bottom chat bar |
| **Inline widget** | None | Quick visuals or simple choices inside one turn | Embedded in a scrolling chat feed | Handled by the host agent | Compact, mostly read-only card (`≤ 450 px` target; `800 px` host cap) |
| **File viewer** | `file` (separate tool) | Viewing or editing a single opened file by extension | Optional (depends on where the file opened; may have no chat) | Host model when attached; own sign-in for optional built-in AI | Replaces the built-in viewer in a side panel file tab or artifact viewer |

* **Handle empty `{}` launches:** When a user opens a `global` or `aux_pane` app from the host UI, the host invokes its entrypoint tool with an empty JSON arguments object (`{}`). Make every argument optional so empty input opens a working default view right away.
* **Keep inline widgets compact and native:** Ship a native `ui://` inline tool rather than relying on ad-hoc inline HTML embeds (`generative_ui`), which enterprise hosts may block by default. Set `prefersBorder: false`, keep at most one compact control row with no nested scroll boxes, and emit `ui/notifications/size-changed` promptly. Decide upfront whether clicking stays local, attaches context (`ui/update-model-context`), or sends an immediate one-click reply (`ui/message`) for quick decisions (such as approve/reject, multiple choice, or run now vs. snooze).
* **Isolate `file` viewers on a separate tool:** Never combine `file` and `aux_pane` on one tool. File viewers are hidden from the model, receive an opaque host-managed URI instead of a disk path, and can be destroyed as soon as their tab closes, so save edits right away. Read [references/antigravity-host.md](references/antigravity-host.md) for the exact `antigravity-file://` read/write contract and host transfer caps.

---

## 2. Side panel architecture

### Four interaction forms

Every action inside a side panel belongs to one of four interaction forms. Two-way collaboration pairs Form 1 and Form 2 in a loop:

1. **Form 1 (Host agent operates the app):** The host agent calls a tool to update the open pane in place.
2. **Form 2 (User sends or attaches to host chat):** Gate the bottom chat bar on advertised host chat capabilities. Keep `Send` and `Attach` distinct, and never pass identical text to both (to avoid duplicate chat bubbles):
   * **Send (recommended shortcut `⌘↵`):** Sends an immediate plain-text turn via `ui/message`. Leave attached context untouched, and always check the response error flag because detached views return an error result without throwing.
   * **Attach (recommended shortcut `⇧⌘↵`):** Attaches context to the user's next message without sending a turn right away via `ui/update-model-context`. Show a visible **Attached** banner with a **Clear** button.
3. **Form 3 (Direct local edit):** Local edits and checks that run without calling any AI model.
4. **Form 4 (Optional built-in AI):** Fast, focused AI edits run by the plugin backend using its own credentials. Stage output as a reversible preview (`Accept` / `Reject` or one atomic undo step) and save accepted edits to disk right away so the host agent reads fresh files on its next turn.

### Four-zone layout

Stack side panel apps into four vertical zones so users always know whether a click edits locally or talks to chat:

* **Zone 1 (Top header):** App icon, bare target name (`proposal.md`, `hero.psd`), primary mode buttons, and Settings (`⌘,`). Keep raw metrics and shorthand text tags (such as `wt`) out of the header.
* **Zone 2 (Contextual strip):** Active tool options (Form 3) and **every Form 4 built-in AI helper**. Collapse this strip in read-only modes.
* **Zone 3 (Primary stage):** Main canvas, document, or viewport. Open file pickers, layer lists, and inspectors as inline drawers rather than popup dialogs.
* **Zone 4 (Agent Dock):** Reserved strictly for Form 2 (**Attach** and **Send**); keep Form 4 helpers out. Set `"hideFloatingComposer": true` on the `aux_pane` entrypoint so the host's floating chat input does not cover the dock.

### Plain-text message envelope

Programmatic `ui/message` turns render as plain text. Omit raw Markdown (`###`, `**`, triple backticks) and format messages with this envelope:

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

## 3. Surface user journeys (AI vs. non-AI)

Match the user's end-to-end flow to the chosen surface so detached apps never inherit chat-dock habits and non-AI apps never show dead AI controls. Read [references/user-journeys.md](references/user-journeys.md) for the complete AI-enabled and non-AI flows for all four surfaces.

* **Global apps stay detached:** Omit any bottom `Attach` / `Send` bar. Open a working default view on `{}` (or the centered 2-tab **Configure AI support** gate when the plugin uses its own AI credentials and none are configured), run `> 60 s` AI work as polled cancellable background jobs with live logs, keep batch AI actions reversible, export outputs natively without chat calls, and hot-reload non-secret Settings in-process.
* **Side panels separate local and chat AI:** Plugins with separate AI auth gate first launch behind the centered 2-tab **Configure AI support** screen (no degraded non-AI mode), keep Form 4 helpers in Zone 2, and reserve Zone 4 for host chat. Pure non-AI panels cover Forms 1 to 3 with no AI auth setup.
* **Inline widgets fit one turn:** Interactive widgets use one clear click model with no separate AI sign-in; read-only cards use native `ui://` tools with zero chat-bridge calls.
* **File viewers respect host-managed URIs:** Check host write capabilities before enabling save controls, handle host file-size transfer limits clearly, and gate optional chat controls on advertised host chat capabilities.

---

## 4. Visual, Settings, and runtime rules

1. **Opaque themes:** Apply host Light and Dark CSS tokens on connect and `host-context-changed`, with fallbacks. Back floating tooltips with 100% opaque inverse colours (`#f8fafc` text on `#18181b` in Light Mode; reversed in Dark Mode). Derive elevated drawer surfaces (`--ui-surface-highest`) from opaque `--ui-surface`, never from translucent tokens like `--color-background-tertiary`, so dark artwork never bleeds through.
2. **Icons, clean UI copy, and container layout:** Draw inline `24x24` (`1.75px` stroke) monochrome SVG toolbar icons with zero operating-system emojis. Enforce three absolute UI copy rules: never put design-spec meta-commentary (such as `Layer 1`, `Read-Only`, `mode 0600`, or `never stored through this UI`) in labels, banners, tooltips, or toasts; never volunteer internal file modes, backend plumbing, or protocol mechanics; and include zero vanity metrics (cut any stat, badge, or label that does not help the user decide or act). Adapt layouts with CSS `@container` queries instead of viewport breakpoints. Give repeated inline SVG logos unique `<filter>` and `<linearGradient>` IDs (duplicate IDs break rendering) and keep `overflow: visible` so drop shadows do not clip.
3. **One Settings dialog with clean controls:** Reserve a native `<dialog closedby="any">` strictly for Settings (add a backdrop-click fallback where light-dismiss is unsupported). Keep folder pickers and document actions out of Settings, never bucket two distinct options into one control, and show what each selector reads or writes. Separate three configuration layers:
   * **Layer 1 (Host credentials and defaults):** Store plugin-owned AI/API keys in `${PLUGIN_DATA}/.env` (`0600`), hot-reload managed keys into an isolated, concurrency-safe store without mutating process-global env, and ship `<plugin> setup auth` for terminal workflows. Never accept raw secrets in the iframe. Gate first launch behind the centered 2-tab **Configure AI support** screen (no degraded non-AI mode; never auto-closes before **Continue**) and always expose **Settings (`⌘,`) -> AI Authentication -> Configure AI support**. Omit `skills/setup-ai/SKILL.md` and `suggestedPrompts` setup chips; keep a 1-line `rules/AGENTS.md` credential rule (see [references/auth-and-security.md](references/auth-and-security.md)).
   * **Layer 2 (Workspace overrides):** Per-repository config keyed by repository identity so linked Git worktrees inherit repository settings.
   * **Layer 3 (UI ergonomics):** Personal preferences in `${PLUGIN_DATA}/preferences.json`.
4. **Save eagerly and guard co-editing:** Hosts can unload iframes without teardown warnings and abort in-flight calls, so persist edits right away. Guard concurrent human and agent disk edits by skipping unchanged writes, pausing sync polls while typing, or merging with increasing revision numbers.
5. **Single-file bundle and CLI parity:** Inline all CSS and JS into one HTML file without external Content Delivery Network (CDN) scripts unless allowlisted in `_meta.ui.csp`. Keep initial `CallToolResult` payloads lean (fetch large binaries via app-only calls) and always return useful plain-text `content` for CLI clients.
6. **Treat `${PLUGIN_ROOT}` as strictly read-only:** Never write downloaded binaries, caches, temp files, logs, or state into `${PLUGIN_ROOT}` (or relative to the executable) from launchers, servers, or hooks. Store all runtime writes in `${PLUGIN_DATA}`, cache compiled binaries in `${PLUGIN_DATA}/bin/` (falling back to an OS user cache directory, never a system temp directory, when `${PLUGIN_DATA}` is unset), and keep `${PLUGIN_ROOT}/bin/` as a read-only local dev override. Read [references/antigravity-host.md](references/antigravity-host.md) for the full host and packaging contract.

---

## 5. Workspaces and stateless requests

Keep tool calls **sessionless per request** and skip deprecated `roots/list`. The 2026-07-28 MCP spec removes protocol sessions, drops the mandatory handshake, and deprecates `roots/list`. Because current hosts still use MCP `initialize` to advertise `io.modelcontextprotocol/ui`, keep `initialize` enabled through the official SDK. Servers may still hold in-memory caches, layers, or undo stacks; key them by worktree rather than transport session or global working directory.

* **Vocabulary:** *Workspace* (conversation folder boundary), *Repository* (shared Git history), *Worktree* (one live checkout on disk: `primary` or `linked`), and *Target* (file or folder path relative to the worktree root).
* **Explicit scope per call and Connect Workspace handshake:** Accept optional `workspace` and `target` arguments on every call, and hold zero process-global active-workspace state on the server. When launched with `{}` and no `workspace`, return an unbound payload (`{ workspace: "", needsWorkspace: true }`) rather than falling back to the server's current working directory, a global last-opened workspace variable, or `'.'`. Never show a freeform OS folder picker in a side panel (`aux_pane`) app: pin `activeWorkspace` in iframe memory and bind it through a gesture-only **Connect Workspace** button carrying an app-level `bind_token` (see [references/user-journeys.md](references/user-journeys.md)).
* **Cacheable listings and single-worktree pinning:** Keep `tools/list` and `resources/list` worktree-agnostic. Pin each side panel and inline widget strictly to its owning conversation's worktree with no cross-worktree switcher.
* **Global apps default to read-only on worktrees:** Detached edits inside a linked worktree can clash with an active conversation's agent. Group and inspect across repositories without mutating worktrees directly.
* **Linked-worktree header cue:** On a primary checkout, show only the bare target name in Zone 1. On a linked worktree, add one monochrome branch icon (never raw `wt` text) with an opaque `repo · branch` tooltip; clicking opens a file picker scoped strictly to that same worktree.

---

## 6. Security and auth non-negotiables

Apply these baseline guardrails on every MCP App. For full `.env` scaffolding, path confinement, Content Security Policy (CSP), and loopback server rules, read [references/auth-and-security.md](references/auth-and-security.md).

1. **Zero secrets in conversation history, chat, or iframes:** Never place tokens or keys in `CallToolResult.content`, never ask users to paste raw secrets into chat, and never accept or store Layer 1 credentials from the iframe.
2. **Gate sensitive app-only tools on UI capability:** Mark UI-only, Form 4, and token-fetching tools with `visibility: ["app"]`, **and** verify that the client advertised `io.modelcontextprotocol/ui` because CLI clients may ignore `visibility`.
3. **Validate remote auth per request:** Remote Streamable HTTP servers must check OAuth 2.1 / Bearer tokens and workspace authorisation on every request.
4. **Gesture-only chat bridge and escaped text:** Call `ui/message` and `ui/update-model-context` only inside direct user click or keystroke handlers, never on page load or tool-result arrival. Escape all untrusted text (render as plain text rather than raw HTML).
5. **Strict path confinement and CSP:** Enforce an explicit allowed root directory (preferring OS- or runtime-native kernel-enforced root confinement) on all local file access, keep default `default-src 'none'` CSP, and bind any local loopback server strictly to `127.0.0.1` with a per-process bearer token.
6. **Protect worktrees from silent deletion:** Never delete a primary worktree from an MCP App, and require an inline confirmation step before removing a linked worktree with uncommitted changes.

---

## 7. Pre-ship checklist

- [ ] **Identity and surface fit:** One primary surface and AI model locked, legacy surfaces/fallbacks removed first, `{}` opens a working view (or the 2-tab **Configure AI support** gate for plugins with separate AI auth), and any `file` viewer runs on its own hidden tool.
- [ ] **Global app flows (when applicable):** No bottom chat bar, `> 60 s` AI jobs run as polled cancellable tasks with live logs, outputs export natively, and Settings hot-reload in-process.
- [ ] **Side-panel boundaries:** Four zones respected, `hideFloatingComposer: true` set, Form 4 in Zone 2, and Zone 4 gates on host chat capabilities, checks response error flags, and avoids duplicate `Attach` / `Send` text.
- [ ] **Visual and Settings hygiene:** Single HTML bundle without unapproved CDNs, opaque tooltips and `--ui-surface-highest`, `@container` layout, `24x24` SVG icons with unique filter IDs, zero OS emojis, Light/Dark and narrow-width verified, and one `<dialog closedby="any">` Settings modal.
- [ ] **Stateless state and host caps:** Sessionless per request with zero process-global workspace state (no `roots/list`, `LastWorkspace`, or `'.'`), unbound `aux_pane` uses the Connect Workspace handshake plus a `rules/AGENTS.md` rule, co-editing guarded, host limits respected, and plain-text `content` returned for CLI clients.
- [ ] **Security and Layer 1 auth:** App-only tools gated on `io.modelcontextprotocol/ui`, zero secrets in model output/chat/iframe, separate-AI plugins use `${PLUGIN_DATA}/.env` (`0600`), isolated hot reload, 2-tab **Configure AI support** gate + **Settings (`⌘,`)** entry, `<plugin> setup auth`, and a 1-line `rules/AGENTS.md` rule (no `setup-ai` skill), plus gesture-only chat bridge, escaped strings, and confined paths.
- [ ] **Read-only install boundary:** Zero runtime writes to `${PLUGIN_ROOT}`, neither `PLUGIN_ROOT` nor `PLUGIN_DATA` redeclared in `mcp_config.json` `env`, binaries cached in `${PLUGIN_DATA}/bin/` (OS user-cache fallback), and built release archives verified under a read-only install root in a clean environment.

---

## Detailed references

* **Surface user journeys:** [references/user-journeys.md](references/user-journeys.md) (AI vs. non-AI flows for global, side panel, inline, and file viewer apps).
* **Auth and security playbook:** [references/auth-and-security.md](references/auth-and-security.md) (`${PLUGIN_DATA}/.env`, isolated hot reload, `<plugin> setup auth`, 2-tab **Configure AI support**, path confinement, CSP, loopback HTTP).
* **Antigravity host contract:** [references/antigravity-host.md](references/antigravity-host.md) (extensions, host limits, `antigravity-file://` `10 MiB` contract, `v2.41.0+` inline policy, `agy` CLI, read-only `${PLUGIN_ROOT}` vs. `${PLUGIN_DATA}`, compiled-binary distribution).
