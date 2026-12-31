# UI-to-AI Tool Parity and Live State Sync

Use this guide when designing an MCP App tool surface, auditing human-vs-AI parity, or wiring live sync between an open view and **Host AI**.

---

## 1. The 100% UI-to-AI tool parity rule

Every core action a human can run against server state needs a matching **model-visible** MCP tool backed by the **same server handler**. Never split business rules between UI-only handlers and AI handlers.

### Tool visibility matrix

| Action bucket | Examples | Visibility | Guardrails |
| :--- | :--- | :--- | :--- |
| **Reads and search** | List items, paginate boards, full-text search, inspect graph, sample pixels, run unified checks | **Model + App** | Keep payloads compact; paginate long lists. |
| **State edits** | Create, rename, edit, move, connect, undo/redo, set schedule slot, manage drafts, export copy | **Model + App** | Pass explicit scope (`workspace` or document ID); bump `revision` on every write. |
| **Destructive actions** | Permanent delete, bulk purge, remove linked worktree | **Model + App** | Pair a read-only `preview` step with `confirmed: true` on execution; require human sign-off in `rules/AGENTS.md`. |
| **Background jobs** | Start build, sweep, or pipeline; poll status; list jobs; cancel job | **Model + App** | Share one job manager so Host AI runs stream live in open UI views and cancel from either side. |
| **Settings and readiness** | Read/edit non-secret config, reset override, list models, test model, read secret-free `auth: { configured, backend }` | **Model + App** | Zero secrets. Bump a settings revision so open UI views update live. |
| **App AI pipelines** | Image edit, video extract, deep research, batch curation | **Model + App** (when used headless) or **App-only** | Check secret-free readiness first; fail fast pointing to Settings -> **Configure App AI** if missing. |
| **Secrets and tokens** | `app_configure_enterprise_auth`, `app_refresh_auth`, upload tokens | **App-only (`app_*`)** | Mark `visibility: ["app"]` **and** gate on `io.modelcontextprotocol/ui`. |
| **Client gestures & local pickers** | Pan/zoom/fit, fullscreen, mic capture, clipboard, native file/folder picker, image proxy | **App-only (`app_*`)** or client-only | Valid UI plumbing. List each exception in your pre-ship parity table. |

---

## 2. Tool naming, grouping, and ergonomics

Deliver full parity without flooding model `<tools>` context with 20+ tiny tools:

1. **Action-multiplexed tools (default for rich apps):** Ship **1 eager entrypoint** (`open_<app>`) plus **4 to 8 lazy domain tools** shaped as `<app>_<resource>(action: ...)` (like `<app>_board`, `<app>_item`, `<app>_draft`, `<app>_job`, `<app>_config`). Keep action enums short and clear.
2. **Verb-noun CRUD (good for small graphs):** For flat object graphs, plain `snake_case` verbs (`get_<domain>`, `add|update|delete_<entity>`, `connect_<entities>`) map 1:1 to edits.
3. **Strict `app_*` prefix for UI-only tools:** Reserve `app_*` only for `visibility: ["app"]` plumbing (`app_sync_state`, `app_list_recent_folders`, auth tools).
4. **Rich navigation on the entrypoint:** Let `open_<app>` accept optional target params (`workspace`, `target`, `tab`, `view`, `item_id`) so Host AI can open or refresh the exact screen in view.
5. **Check reverse parity:** When an AI tool adds richer options (like fit modes or anchor points) ahead of the UI, add matching UI controls or note the gap clearly.
6. **Prefer MCP over CLI in hybrid plugins:** When a plugin ships both an MCP server and a CLI, agents call MCP tools by default so open views and jobs stay in sync. Keep CLI commands for scripts, cron, and headless runs.
7. **Dynamic Settings-gated optional tools (`tools/list_changed`):** Gate optional inline mini-apps or overlapping companion tools behind a non-secret Settings boolean in `${PLUGIN_DATA}/settings.json` (**default: enabled** so standalone installs ship complete). When toggled off in Settings (via UI or `<app>_config`), dynamically unregister the gated tool(s) from the active MCP server, bump `settingsRevision`, and emit `notifications/tools/list_changed` so Host AI immediately stops seeing disabled tools with no restart. Re-register and emit `notifications/tools/list_changed` when toggled back on. Keep primary entrypoints and core CRUD tools always registered.

---

## 3. Canonical state registry and live UI-to-server sync

### Per-workspace state registry

One MCP server often serves several open chats and linked Git worktrees at once. Never store one process-global active workspace or singleton canvas:

* Keep canonical in-memory state in a **bounded registry keyed by explicit `workspace` (or document ID)**, plus a `"scratch"` slot for unsaved drafts without an open project folder.
* Require every read and write tool to pass that explicit scope key.

### Concurrent human and AI edits (`revision` + tombstones)

Stop Form 1 (Host AI) and Form 3 (human UI) edits from overwriting each other:

1. **Monotonic revision:** Attach an integer `revision` (plus `updatedAt`) to server state and serialize writes with a lock.
2. **Save with tombstones:** UI saves send `baseRevision` and explicit deletion tombstones (`deletedIds` per entity type).
3. **Safe merge:** If an agent bumped `revision` while the human typed, merge non-conflicting remote additions without wiping human edits or reviving deleted items, then return the merged snapshot and new `revision`.

### Dual-path live refresh (data AND settings)

Hosts do not push model `tool-result` events into manually opened tabs. Combine two refresh paths so open views never drift:

1. **In-place entrypoint refresh:** When Host AI calls `open_<app>(...)` after edits, apply the new snapshot **in place**. Never flash a full-screen loading spinner on an in-place refresh.
2. **Visibility-gated revision sync:** Run a light `app_sync_*` poll (e.g. every `2 s` when visible) or long-poll wait that returns updates **only when `dataRevision` or `settingsRevision` rises**:
   * Carry **both** data and settings updates so `update_settings` from Host AI takes effect live.
   * Pause merges while the user types, drags, or saves, then apply when idle.
   * Show a calm inline reconnect notice on repeated sync failure; never swallow errors with empty `.catch(() => {})`.

---

## 4. Copy-ready pre-ship 1:1 parity table

Fill this table before shipping any new MCP App or major refactor:

```markdown
| UI Surface | Human Action | Model-Visible Tool | Status (Covered / Partial / Missing / UI-only) | Justification (if UI-only) or Follow-up |
| :--- | :--- | :--- | :--- | :--- |
| Zone 1 | Open / switch folder or target | `open_<app>` | Covered | None |
| Zone 3 | Create / edit / delete item | `<app>_item` | Covered | None |
| Settings | Read / update non-secret config | `<app>_config` | Covered | None |
| Auth | Save credentials / refresh `.env` | *(none)* | UI-only | Security boundary: secrets stay out of chat |
| Viewport | Pan / zoom / fit canvas | *(none)* | UI-only | Pure client camera gesture |
```
