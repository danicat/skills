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
  version: "0.1.0"
  catalog: https://skills.danicat.dev
---

# MCP App design

An **MCP App** is a Model Context Protocol (MCP) tool that serves an interactive HTML document (`ui://` resource, media type `text/html;profile=mcp-app`) inside a sandboxed host iframe. Follow these brand-neutral rules whenever you design, build, or review an MCP App or its server.

---

## 1. Pick one primary surface

Choose one primary surface from the user's task scope instead of stretching one layout across multiple host surfaces:

| Surface | Entrypoint | Best suited for | Link to chat | AI sign-in (when used) | Typical shape |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Global app** | `global` | Work across projects, or managing the agent and its own files | None (separate from chat) | Needs its own sign-in | Full-page workspace (master-detail transitions or multi-pane) with no bottom chat bar |
| **Side panel app** | `aux_pane` | Iterative work inside one active project | Docked beside an active chat | Host model for chat; own sign-in for optional built-in AI | Narrow vertical workbench (`380` to `500 px` wide) with a bottom chat bar |
| **Inline widget** | None | Quick visuals or simple choices inside one turn | Embedded in a scrolling chat feed | Handled by the host agent | Compact, mostly read-only card (`≤ 450 px` target; `800 px` host cap) |
| **File viewer** | `file` (separate tool) | Viewing or editing a single opened file by extension | Optional (depends on where the file opened; may have no chat) | Host model when attached; own sign-in for optional built-in AI | Replaces the built-in viewer in a side panel file tab or the artifact viewer |

* **Handle empty `{}` launches:** When a user opens a `global` or `aux_pane` app manually from the host UI, the host invokes its entrypoint tool with an empty JSON arguments object (`{}`). Make every argument optional so empty input opens a working default view right away.
* **Inline rendering and sizing:** Enterprise desktop sessions (Antigravity `v2.41.0+`) block ad-hoc inline HTML embeds (`generative_ui`) by default. Ship a native `ui://` inline tool when inline visuals must work reliably. Set `prefersBorder: false`, keep at most one compact control row with no nested scroll boxes, and emit `ui/notifications/size-changed` within `100 ms` (otherwise the host caps the widget height at a `150 px` fallback). Decide upfront whether clicking stays local, attaches context (`updateModelContext`), or sends an immediate one-click reply (`sendMessage`) for quick decisions (such as approve/reject, multiple choice, or run now vs. snooze) without typing a prompt.
* **File viewer (`file`) rules:** Put `file` (`{"type": "file", "extensions": [".psd", ".stl"]}`) on its own tool; never combine `file` and `aux_pane` on one tool. The host hides `file` tools from the model regardless of `visibility`. Unlike `global` and `aux_pane` views (which the host can keep alive in memory when hidden), the host destroys a file viewer iframe as soon as its tab closes, so save edits right away. The host passes `{"file": {"name", "resourceUri": "antigravity-file://<uuid>/..."}}` and hides the file's real disk path. Read bytes through `resources/read` (the host intercepts this call safely) and write local files through `com.google.antigravity/resources/write` only when `hostContext["com.google.antigravity/resources"]?.write` exists (non-local files omit this capability and stay read-only). Antigravity caps both reads and writes over `antigravity-file://` at `10 MiB` because payloads travel over JSON-RPC (`postMessage`); report that host limit clearly if exceeded. Do not validate `antigravity-file://` URIs against local directory allowlists, and show chat controls only when `app.getHostCapabilities()` confirms an active chat link.

---

## 2. Side panel architecture

### Four interaction forms

Every action inside a side panel belongs to one of four interaction forms. Two-way collaboration pairs Form 1 and Form 2 in a loop:

1. **Form 1 (Host agent operates the app):** The host agent calls a tool to update the open pane in place.
2. **Form 2 (User sends or attaches to host chat):** Show the bottom chat bar only when `app.getHostCapabilities()` supports it. Keep `Send` and `Attach` distinct, and never pass identical text to both (to avoid duplicate chat bubbles):
   * **Send (recommended shortcut `⌘↵`):** Sends an immediate plain-text turn via `app.sendMessage()` (`ui/message`). Pass optional `_meta: {"com.google.antigravity/message": {"target": "new"}}` to open a background thread. Leave attached context untouched, and always check `res?.isError` because detached views resolve to `{ isError: true }` instead of throwing.
   * **Attach (recommended shortcut `⇧⌘↵`):** Attaches context to the user's next chat message without firing a turn right away, using `app.updateModelContext()` (`ui/update-model-context`) with `_meta: {"com.google.antigravity/ui": {"label": "..."}}`. Show a visible **Attached** banner with a **Clear** button.
3. **Form 3 (Direct local edit):** Local edits and checks that run without calling any AI model.
4. **Form 4 (Optional built-in AI):** Fast, focused AI edits run by the plugin backend using its own credentials (the same auth setup as a global app). Stage output as a reversible preview (`Accept` / `Reject` or one atomic undo step). Write accepted edits to disk right away so the host agent reads fresh files on its next turn.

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

Match the user's end-to-end flow to the chosen surface so detached apps never inherit chat-dock habits and non-AI apps never show dead AI controls. Read [references/user-journeys.md](references/user-journeys.md) for the complete step-by-step AI-enabled and non-AI journeys for all four surfaces.

Key invariants across surfaces:

* **Global apps stay detached:** Never show a bottom `Attach` / `Send` bar. On `{}` launch, open a working default view without waiting for cloud credential checks. If AI auth is missing, keep local browsing usable and disable AI triggers with a clear setup hint. Run backend AI work that can exceed `60 s` as a polled background job with live logs, backoff status, and a working `Cancel` button. Keep batch AI mutations reversible (archive originals rather than deleting them), provide native export (preview, copy, save to disk), and hot-reload non-secret Settings inside the running server without restarting.
* **Side panels separate local and chat AI:** AI-enabled panels place Form 4 helpers in Zone 2 (disabled with a setup hint if credentials are missing) and reserve Zone 4 for host chat. Non-AI panels cover Forms 1 to 3 with no AI credentials or Form 4 buttons.
* **Inline widgets fit one turn:** Interactive pickers steer the next host turn using one explicit click mode and no separate AI sign-in. Read-only cards use native `ui://` tools with zero chat-bridge calls.
* **File viewers respect host-managed URIs:** Check `hostContext` before enabling writes (non-local files stay read-only), handle Antigravity's `10 MiB` JSON-RPC transfer cap for both reads and writes clearly, gate optional chat controls on `app.getHostCapabilities()`, and keep local browsing usable when optional built-in AI auth is absent.

---

## 4. Visual and runtime rules

1. **Opaque themes:** Apply host Light and Dark CSS tokens on connect and `host-context-changed`, with safe fallbacks. Back floating tooltips with 100% opaque inverse colours (`#f8fafc` text on `#18181b` in Light Mode; reversed in Dark Mode). Derive elevated drawer surfaces (`--ui-surface-highest`) from opaque `--ui-surface`, never from translucent tokens like `--color-background-tertiary`, so dark canvases never bleed through.
2. **Icons and container layout:** Draw inline `24x24` (`1.75px` stroke) monochrome SVG toolbar icons with zero operating-system emojis. Adapt layouts with CSS `@container` queries instead of viewport breakpoints. When embedding an inline SVG logo more than once, assign unique `<filter>` and `<linearGradient>` IDs per instance (duplicate IDs break rendering) and keep `overflow: visible` so drop shadows do not clip.
3. **One Settings dialog:** Reserve native `<dialog closedby="any">` strictly for Settings so clicking outside or pressing Escape closes it (add a backdrop-click fallback when `'closedBy' in HTMLDialogElement.prototype` is false). Separate three configuration layers and keep folder pickers and document actions out of Settings:
   * **Layer 1 (Host credentials and defaults):** Strictly read-only in the UI. Adopt `${PLUGIN_DATA}/.env` (`~/.gemini/antigravity/plugin_data/<plugin-name>/.env`, mode `0600`) as the single default source of truth for independent AI or external API credentials across all plugins (sandboxed harnesses and GUI-launched Antigravity processes do not guarantee forwarding shell environment variables, and plugin directories are overwritten on updates). Explicit process `env` overrides `.env` for CLI/CI runs; never silently auto-detect or fall back to hidden cross-plugin files that could bill the wrong account. For Google GenAI plugins, support the standard SDK variables (`GOOGLE_GENAI_USE_ENTERPRISE`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `GOOGLE_API_KEY` / `GEMINI_API_KEY`); the same `.env` pattern applies to any non-Google cloud or API. Pair this with a dedicated `skills/setup-ai/SKILL.md` + `scripts/setup-env.sh` helper (executable `0755`), one `suggestedPrompts` setup chip in `plugin.json`, and a thin trigger in `rules/AGENTS.md`. Never duplicate or override Layer 1 auth settings in the app's Settings dialog; show one read-only AI Authentication card displaying the active backend, resolved source, exact `.env` path, and an **Open `.env`** action (creating a commented template if absent). Never bucket two distinct options into one menu item, and state visually what files or settings any Settings selector reads or writes. Run the credential check in the background at server startup (using the exact same lookup function as live API calls) so opening Settings never stalls on cloud metadata timeouts.
   * **Layer 2 (Workspace overrides):** Per-repository settings keyed by repository identity so linked Git worktrees inherit repository config.
   * **Layer 3 (UI ergonomics):** Personal preferences saved in `${PLUGIN_DATA}/preferences.json`.
4. **Save eagerly, guard co-editing, and respect host caps:** Hosts can unload iframes without sending `ui/resource-teardown` and abort in-flight calls, so save edits right away. Guard concurrent human and agent disk edits by skipping unchanged writes, pausing sync polls while typing, or merging with increasing revision numbers. Keep initial `CallToolResult` under `1 MiB` (the host's saved history cap) and fetch large payloads through app-only calls. Stay within Antigravity's `4` concurrent calls per view, and always return plain-text `content` for CLI clients.
5. **Single-file bundle and launch config:** Inline all CSS and JS into one HTML file (`< 10 MiB`) without external Content Delivery Network (CDN) scripts unless allowlisted in `_meta.ui.csp`. In `mcp_config.json`, place `${PLUGIN_ROOT}` only in `args` or `env`, never in `command` (Antigravity does not expand it in `command`, so invoke bundled binaries via `env` or `sh -c`).

---

## 5. Workspaces and stateless requests

Keep tool calls **sessionless per request** and skip deprecated `roots/list`. The 2026-07-28 MCP spec removes protocol-level sessions, drops the mandatory handshake, and deprecates `roots/list`. Because current hosts including Antigravity App still use MCP `initialize` to advertise `io.modelcontextprotocol/ui`, keep `initialize` enabled through the official SDK. Servers may still hold in-memory caches, open layers, or undo stacks; key them by worktree rather than transport session or global working directory.

**Shipped Antigravity extensions:** Use only `com.google.antigravity/ui`, `com.google.antigravity/resources`, `com.google.antigravity/toggle-aux-pane`, and `com.google.antigravity/message`. Handle `-32601` (`Method not found`) cleanly on other hosts.

* **Vocabulary:** *Workspace* (conversation folder boundary), *Repository* (shared Git history), *Worktree* (one live checkout on disk: `primary` or `linked`), and *Target* (file or folder path relative to the worktree root).
* **Explicit scope per call:** Accept optional workspace and target arguments on every call. On `{}` with no selected worktree, show an empty state or folder picker. Never fall back to the server's current working directory, a global last-opened workspace variable, or `'.'` from an unbound iframe.
* **Cacheable listings and single-worktree pinning:** Keep `tools/list` and `resources/list` worktree-agnostic. Pin each side panel and inline widget strictly to its owning conversation's worktree with no cross-worktree switcher.
* **Global apps default to read-only on worktrees:** Detached edits inside a linked worktree can clash with an active conversation's agent. Group and inspect across repositories without mutating worktrees directly.
* **Linked-worktree header cue:** On a primary checkout, show only the bare target name in Zone 1. On a linked worktree, add one monochrome branch icon (never raw `wt` text) with an opaque `repo · branch` tooltip. Clicking opens a file picker scoped strictly to that same worktree.

---

## 6. Security and auth guardrails

1. **Keep secrets out of conversation history:** Never place API keys, bearer tokens, or upload tokens in `CallToolResult.content` or any model-visible output.
2. **Do not rely on `visibility: ["app"]` as a security boundary:** Antigravity CLI (`agy`) ignores `_meta.ui.visibility` and exposes every listed tool to the model. Still mark UI-only, Form 4, and token-fetching tools with `visibility: ["app"]` for UI hosts, **and** gate sensitive or token-fetching tools on the client advertising `io.modelcontextprotocol/ui`.
3. **Read-only credentials with zero secrets in chat or iframe:** Never accept, store, or override Layer 1 auth settings from the iframe, and never ask users to paste raw API keys or tokens into chat (where they persist in transcripts). Store plugin credentials in `${PLUGIN_DATA}/.env` (mode `0600`) via a dedicated `skills/setup-ai/SKILL.md` + `scripts/setup-env.sh` workflow: agents may write non-secret config (such as provider choice or Google Cloud project/location), while secrets are entered directly by the user into the `0600` `.env` file or via a silent-stdin terminal prompt (`read -rs`), then verified with a secret-free `--check` command. The read-only Settings auth card must invoke the exact same credential resolver used by live API calls.
4. **Per-request remote auth:** Remote Streamable HTTP servers must validate OAuth 2.1 / Bearer tokens and workspace authorisation on every request instead of caching auth per session.
5. **Prevent untrusted content from steering chat:** Call `ui/message` and `ui/update-model-context` only inside direct user click or keystroke handlers, never automatically on page load or `tool-result`. Escape all untrusted strings before inserting into HTML or SVG (prefer `textContent` over `innerHTML`).
6. **Contain every local file path:** Always enforce an explicit allowed root directory (never leave root checks unset by default). Allow `~/.gemini/antigravity/worktrees` so naive `$HOME` allowlists accept worktree sessions. Reject null bytes, absolute target paths, `..` traversal, OS system folders, credential directories (`.ssh`, `.gnupg`, `.aws`, `.kube`, `.docker`, `.azure`, `.gcp`, `.config/gcloud`, `.git-credentials`, `.netrc`, `.npmrc`, `keychains`), and symlink escapes (resolving symlinks on the deepest existing ancestor for new output files).
7. **Lock down Content Security Policy (CSP) and loopback HTTP:** Keep the iframe's default `default-src 'none'` policy and route backend calls through `tools/call` instead of relaxing `connectDomains`. For local loopback servers (such as WebAssembly runners or upload handlers), bind strictly to `127.0.0.1`, require a per-process random bearer token fetched only via an `io.modelcontextprotocol/ui`-gated app-only tool, validate `Origin` and `Host`, and never store tokens in `localStorage`.
8. **Protect worktrees from silent deletion:** Never remove a primary worktree from an MCP App. If a global app offers deleting a linked worktree with uncommitted changes, require an inline confirmation step first.

---

## 7. Pre-ship checklist

- [ ] **Surface fit:** One primary surface chosen. Manual `{}` launches open cleanly without blocking on auth. Any `file` viewer lives on its own hidden tool using `antigravity-file://`.
- [ ] **Global app flows (when applicable):** Zero bottom chat bar. AI jobs over `60 s` run as polled, cancellable tasks with live logs. Outputs export natively without chat calls. Settings hot-reload in-process.
- [ ] **Side-panel boundaries:** Four zones respected and `hideFloatingComposer: true` set. Form 4 stays in Zone 2. Zone 4 checks `getHostCapabilities()`, inspects `res?.isError`, and never duplicates `Attach` / `Send` text.
- [ ] **Visual and bundle hygiene:** Single HTML file under `10 MiB` with no external CDNs. Opaque tooltips and `--ui-surface-highest`. CSS `@container` layout, `24x24` inline SVG icons with unique filter IDs, zero OS emojis, and one `<dialog closedby="any">` Settings modal.
- [ ] **Stateless state and caps:** Sessionless per request (no `roots/list`, global last-workspace state, or `'.'`). Concurrent disk edits guarded. Initial result `≤ 1 MiB`, `≤ 4` concurrent calls per view, plain-text `content` returned, and `${PLUGIN_ROOT}` used only in `args`/`env`.
- [ ] **Security & Layer 1 auth gates:** Sensitive app-only tools gated on `io.modelcontextprotocol/ui`. Zero secrets in model output, chat prompts, or iframe inputs. AI-enabled plugins use `${PLUGIN_DATA}/.env` (`0600`) as the single default source of truth with `skills/setup-ai/SKILL.md`, `scripts/setup-env.sh` (`0755`), one `suggestedPrompts` setup chip in `plugin.json`, a `rules/AGENTS.md` trigger, and a read-only Settings auth card with **Open `.env`**. Gesture-only chat bridge, escaped untrusted strings, and confined local paths with worktree allowlist and ancestor symlink checks.

---

## Detailed references

- **Surface user journeys (AI vs. non-AI):** [references/user-journeys.md](references/user-journeys.md) walks through concrete end-to-end user flows for all four surfaces (`global`, `aux_pane`, inline widget, and `file` viewer) across both AI-enabled and non-AI variants.
