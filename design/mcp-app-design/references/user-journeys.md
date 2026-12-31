# Surface User Journeys (Zero-Wall, Folder Switcher, App AI vs. Host AI)

Use these concrete user flows when designing, building, or auditing an MCP App. Every surface opens ready to use right away (**Desktop-First Zero-Wall Default**): never block launch behind a Connect Workspace wall or an App AI auth screen. Use exact labels everywhere: **App AI** (plugin backend credentials) vs. **Host AI** (IDE chat agent).

---

## 1. Global app (`global` entrypoint)

Global apps open in a full-page view detached from any chat session. They fit cross-project dashboards and tools that manage saved data across repos.

### Global app with App AI

1. **Zero-wall launch and lazy App AI:**
   * Sidebar launches pass `{}`. Show a working workspace right away (browsing, search, offline tools) with no upfront auth gate.
   * If opened outside an MCP host, show a plain standalone notice instead of blank loading skeletons.
   * When the user clicks an **App AI** button without credentials, open the 2-tab **Configure App AI** screen lazily. Keep **Settings (`⌘,`) -> App AI Authentication -> Configure App AI** available anytime (see [auth-and-security.md](auth-and-security.md)).
2. **Full-page browse and inspect:**
   * Use either master-detail transitions (full-width list to detail with `← Back`) or a multi-pane split when side-by-side comparison earns the space.
   * Adapt layouts with CSS `@container` queries and include **zero bottom chat bar** (no `Attach` or `Send` dock).
3. **Long-running App AI jobs:**
   * Detached AI work can run past the `60 s` tool-call limit. Clear stale error banners on start, run work as polled background jobs with live progress logs, show backoff status when rate-limited, and keep a working `Cancel` button until finished.
   * Share the same job manager with model-visible job tools so runs started by Host AI stream live in the UI.
4. **Reversible content edits vs. derived metadata:**
   * Keep multi-select batch edits reversible (for example, archiving originals instead of deleting them) and open the new output right away.
   * Background metadata enrichment (such as summaries or tags) may write non-destructive derived fields directly without an `Accept` / `Reject` bar.
5. **Detached handoff and `$HOME` export:**
   * Never rely on `ui/message`, `ui/update-model-context`, or `<a download>` inside sandboxed webviews.
   * Offer native actions through the local MCP server: in-app preview, clipboard copy, and `$HOME` save/export showing the **real saved path**.
6. **Single-Tier General Settings:**
   * Global apps have no bound workspace. Show **General** (`${PLUGIN_DATA}/settings.json`) only inside the `<dialog closedby="any">` Settings modal (including `System | Light | Dark` theme), omit the workspace scope bar, and apply changes via in-process hot reload.

### Non-AI global app

1. **Instant launch:** `{}` opens straight into the full-page view with no App AI card or job runner.
2. **Browse, filter, and inspect:** Real-time search and inspection across projects with zero bottom chat bar and Single-Tier General Settings (including `System | Light | Dark` theme).
3. **Read-only worktree safety and native export:** Keep linked Git worktrees read-only by default. Support clipboard copy and local MCP `$HOME` export showing the real saved path.

---

## 2. Side panel app (`aux_pane` entrypoint)

Side panel apps dock beside an active chat for iterative work in one project. They stack into four vertical zones (`380` to `500 px` wide) with `"hideFloatingComposer": true`.

### Zero-wall launch and direct Folder Switcher

Manual launches from the host `+` or Plugins menu pass `{}`, including in a brand-new chat with zero messages sent. Never block the panel behind a Connect Workspace wall, never show a disabled `Bind to Workspace` button, and never restrict manual launches to a read-only `Preview` mode:

* **Creative and document apps:** Open straight into a writable blank target (`Untitled` doc or blank canvas) with offline tools ready. Browse, open, and save files under `$HOME` via the local MCP server showing the **real saved path** (never `<a download>`). Hand off unsaved scratch drafts to Host AI using a scratch MCP resource URI (`Resource:` line in Zone 4).
* **Project and repo apps:** Show an always-active **Folder Switcher** (`Browse...` + Recent folders) in Zone 1 and in the empty state (alongside an optional built-in demo). Picking any folder under `$HOME` opens it right away with full read, write, build, and save access (confined to `$HOME` via `pathguard`), loads `<workspace>/.<app>/settings.json` overrides, and remembers the folder in the Recent list persisted under `${PLUGIN_DATA}`.

### Silent Host AI workspace routing and multi-worktree isolation

One MCP server often serves several chats at once across primary checkouts and linked Git worktrees. Keep routing stateless without `roots/list`, `bind_token`, or a process-global `LastWorkspace`:

1. **Silent `workspace` on chat launches:** When Host AI calls `<entrypoint_tool>` with an explicit `workspace` (primary checkout or linked Git worktree), open or switch the pane straight to that folder, update Zone 1 to the active target (showing the monochrome branch icon and opaque `repo · branch` tooltip on linked worktrees), and load Workspace overrides (`<workspace>/.<app>/settings.json`).
2. **Explicit scope on every tool call:** Require every read and write tool to pass explicit `workspace` (or document ID) and `target` arguments so concurrent chats and linked worktrees never collide.
3. **Automatic folder context in Zone 4 handoffs:** When the user clicks **Attach** or **Send** in the Agent Dock, include the currently open folder or file path (`File:` / `Workspace:`) automatically in the plain-text envelope so Host AI acts on the exact project without any prior bind handshake.

### Inline draft recovery (`STD-1` & `STD-2`)

* Never pop a blocking recovery modal on launch.
* Show an inline toolbar banner (`Open draft` / `Dismiss`) when recoverable work exists, scoped to `<workspace>/.<app>/drafts/` when a project folder is open (**STD-1**) and `${PLUGIN_DATA}/drafts/` for scratch drafts (**STD-2**).

### Side panel with App AI + Host AI (Forms 1 to 4)

1. **Zero-wall launch and live refresh (Form 1):** Opens ready on `{}` or directly on `workspace` when called by Host AI. Later Host AI mutations refresh the open pane **in place** (no full-screen reload flash) via `open_<app>` or lightweight revision sync (see [tool-parity.md](tool-parity.md)).
2. **Direct local edits (Form 3):** Users edit content or run offline checks in Zone 3 using Zone 2 controls, saving eagerly with revision-safe concurrency. If a `+ New` button normally asks Host AI via `ui/message`, keep a direct local create fallback when chat is unavailable.
3. **Lazy App AI helpers (Form 4):** Place all **App AI** triggers in Zone 2 (never Zone 4). Open **Configure App AI** lazily when keys are missing. Stage edits to user-authored content as reversible previews (`Accept` / `Reject` or one atomic undo step) and save accepted edits right away. Any App AI action that can run over `5 s` must expose a working `Cancel` button (and use polled background jobs when approaching `60 s`).
4. **Distinct Host AI handoffs (Form 2):** Send multi-file or reasoning tasks through Zone 4 using distinct payloads: **Attach** (`ui/update-model-context` + chip `label`) stages passive reference context; **Send** (`ui/message`) sends a direct user request. Never pass identical text to both.

### Non-AI / Host-AI-only side panel (Forms 1 to 3)

1. **Zero-wall launch without App AI:** Opens usable on `{}` or directly on `workspace`, with no App AI auth card and no Form 4 buttons in Zone 2.
2. **Local work (Form 3):** Zone 2 holds only local options and checks (collapsed in read-only modes).
3. **Two-way Host AI loop (Forms 1 and 2):** Users attach context or send plain-text requests from Zone 4 while Host AI calls model-visible tools and refreshes the pane live.

---

## 3. Inline widget and mini-app (no entrypoint)

Inline widgets live inside one turn of a scrolling chat feed (`<= 450 px`, `prefersBorder: false`, `scrollable: false`, `ui/notifications/size-changed` emitted within `100 ms`).

* **Interactive inline mini-app:** Native `ui://` inline tool showing a compact picker, triage checklist, comparison, or approval card with at most one control row and no inner scroll boxes. Gate chat calls on host capabilities and fire them only on direct clicks (`ui/message` for one-shot structured plain-text decision envelopes on **Submit / Send**, `ui/update-model-context` to stage a chip). Never mutate server state directly from an inline decision card, lock the card read-only immediately on Submit so scrollback cards cannot fire duplicate writes, and never bundle separate App AI credentials or background job runners inside an inline widget.
* **Feature-flagged yielding (default: enabled):** When an inline mini-app overlaps with an optional specialized sibling hub, gate its MCP tool behind a Settings boolean (**default: enabled**). Disabling the toggle dynamically unregisters the tool and emits `notifications/tools/list_changed` so Host AI switches cleanly without tool collisions or restarts (see [tool-parity.md](tool-parity.md)).
* **Read-only widget:** Native `ui://` inline tool rendering a diagram, table, chart, or status card with zero chat side effects.

---

## 4. File viewer (`file` entrypoint, separate tool)

File viewers replace the built-in viewer for chosen extensions (like `.psd` or `.stl`) in a file tab or artifact viewer. Put `file` on its own tool hidden from the model (see [antigravity-host.md](antigravity-host.md)).

* **Opaque URI open:** Receives an opaque host URI (`antigravity-file://<uuid>/...`) with no disk path. Read bytes via `resources/read` without applying local path allowlists, and report `10 MiB` host transfer-limit errors clearly.
* **Capability-gated writes and chat:** Enable Save only when `hostContext` advertises write support (non-local files stay read-only). Show `Attach` / `Send` only when host chat capabilities are advertised.
* **Lazy App AI and eager save:** Open **Configure App AI** lazily when credentials are missing, stage reversible previews, and write accepted local edits right away because file viewer iframes destroy immediately when closed. Non-AI file viewers omit App AI cards completely.
