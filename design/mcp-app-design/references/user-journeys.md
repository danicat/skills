# Surface user journeys (Desktop-First, Bound vs. Unbound, App AI vs. Host AI)

Use these concrete user flows when designing, building, or auditing an MCP App. Every surface opens immediately usable (**Desktop-First Zero-Wall Default**): never block launch behind a Connect Workspace wall or a Configure App AI gate. Use canonical terminology strictly: **App AI** (plugin-owned backend credentials) vs. **Host AI** (IDE conversation agent). Never use `"Local AI"`, `"Local Gemini"`, or `"Local Fix"`.

---

## 1. Global app (`global` entrypoint)

Global apps run in a full-page workspace detached from any chat session. They serve cross-project workflows and tools that manage the agent or its saved files.

### Global app with App AI

1. **Zero-wall cold start and lazy App AI:**
   * Manual sidebar launches pass `{}`. Render a working default workspace immediately (local browsing, dashboards, offline tools) without blocking on cloud credentials.
   * When the user clicks an **App AI** action and credentials are missing, open the centered 2-tab **Configure App AI** screen lazily on demand. Also keep **Settings (`⌘,`) -> App AI Authentication -> Configure App AI** available anytime (see [auth-and-security.md](auth-and-security.md)).
2. **Full-page browse and inspect:**
   * Choose either **master-detail single-page transitions** (full-width list transitioning to full-width detail with `← Back`) or a **multi-pane split** when side-by-side comparison genuinely earns the space.
   * Adapt layouts with CSS `@container` queries and include **zero bottom chat bar** (no `Attach` or `Send` dock), because no conversation owns a global app.
3. **Long-running App AI jobs:**
   * Detached backend AI work can run longer than the `60 s` tool-call timeout.
   * Clear stale error banners on launch, run tasks as polled background jobs with live timestamped progress logs, show rate-limit backoff status when throttled, and keep a working `Cancel` button available until completion.
4. **Multi-select and reversible batch App AI actions:**
   * Selecting two or more items reveals a contextual action bar (visually distinct from any chat dock) with optional user guidance and a batch App AI action.
   * Keep mutations reversible by archiving originals instead of deleting them, and open the generated output right away.
5. **Detached handoff and native `$HOME` save/export:**
   * Never rely on `ui/message`, `ui/update-model-context`, or `<a download>` inside sandboxed webviews.
   * Provide native detached actions via the local MCP server: preview in-app, copy to clipboard, save/export under `$HOME` showing the real saved filesystem path, and track local promotion status.
6. **Two-tier Settings and hot reload:**
   * Place General defaults (`${PLUGIN_DATA}/settings.json`) and non-secret App AI settings inside the single `<dialog closedby="any">` Settings modal and apply changes via in-process hot reload without restarting the MCP server.

### Non-AI global app

1. **Instant cold start:** `{}` opens directly into the full-page workspace with no App AI card, credential check, or background job runner.
2. **Browse, filter, and inspect:** Real-time search, filtering, and inspection across repositories with zero bottom chat bar.
3. **Read-only worktree safety and native export:** Default to read-only inspection on linked Git worktrees so detached edits never clash with active conversation agents. Support clipboard copy and local MCP-server `$HOME` export showing real saved paths.

---

## 2. Side panel app (`aux_pane` entrypoint)

Side panel apps dock beside an active chat session for iterative work inside one project. They stack into four vertical zones (`380` to `500 px` wide) with `"hideFloatingComposer": true`.

### Desktop-first unbound launch (`scratch-resource` vs. `readonly-preview`)

Side panel apps opened manually from the host `+` or Plugins menu launch with `{}`. Never block the panel behind a full-screen Connect Workspace card:

* **Creative and document apps (`scratch-resource` mode):**
  * Open directly into an immediately writable blank target (`Untitled` document, blank canvas, or scratch workspace) with offline tools active.
  * Browse, open, and save files under `$HOME` through the local MCP server (with symlink and OS credential-dir containment) and display the **real saved filesystem path**. Never rely on webview `<a download>`.
  * Hand off unsaved scratch content to **Host AI** via a scratch MCP resource URI (`Resource:` line in the Zone 4 envelope) until saved or bound.
* **Repo-runner and build apps (`readonly-preview` mode):**
  * Open directly into an inspectable preview state with an explicit **safety envelope** (no repository writes or builds against guessed paths) until bound to an active workspace.

### Compact Zone 1 Bind handshake and explicit rejection (`bind_error`)

One MCP server can serve several open chats at once, including primary checkouts and linked Git worktrees side by side. Use this stateless handshake instead of `roots/list` or a global `LastWorkspace`:

1. **Compact Zone 1 Bind icon:** While unbound, display a compact **Bind** icon in Zone 1 (no full-screen wall).
2. **One-click request with UI lock:** Clicking **Bind** locks interactive controls (`inert`) and displays a visible **Cancel** button while sending a plain-text request to **Host AI** carrying a single-use random `bind_token`:

   ```text
   [<App Name> · Connect Workspace]
   Open this conversation's active workspace in <App Name> by calling <entrypoint_tool> with the active workspace path and bind_token "<token>".
   ```

3. **Two immediate agent outcomes (governed by `rules/AGENTS.md`):**
   * **Active workspace attached:** The host agent calls `<entrypoint_tool>` with the conversation's exact active workspace or linked Git worktree path and forwards `bind_token`. The panel unlocks, pins that workspace strictly in iframe memory, updates Zone 1 to the bare target name (plus monochrome branch icon and opaque `repo · branch` tooltip on linked worktrees), loads Workspace overrides (`<workspace>/.<app>/settings.json`), and confines file access strictly inside that workspace/worktree.
   * **No active workspace attached (explicit rejection):** The host agent immediately calls `<entrypoint_tool>` with the received `bind_token` and `bind_error` (plain-English rejection reason). The server wakes the waiting handshake right away so the panel unlocks out of `inert` immediately and shows a concise inline notice instead of spinning until timeout.
4. **Cancel or timeout recovery:** Clicking **Cancel** or hitting the wait ceiling unlocks controls immediately and returns cleanly to unbound mode with an actionable inline message.

#### Rendezvous behavioral contract (language-agnostic)

* **Stateless server:** Keep zero process-global active-workspace state. When `<entrypoint_tool>` runs with `{}`, return an unbound payload. Require every app-only tool to accept explicit `workspace` and `target` arguments.
* **Single-use, bounded rendezvous:**
  * Store resolved `workspace` OR `bind_error` in an ephemeral in-memory slot keyed by `bind_token` (`60 s` expiry, bounded capacity evicting earliest-expiring entries) and wake any waiting request immediately.
  * Expose one UI-gated app-only wait tool (`visibility: ["app"]`, gated on `io.modelcontextprotocol/ui`) accepting `bind_token` and a short bounded wait burst (`10` to `15 s`, under host timeouts).
  * Delete the slot on first pickup (strictly single-use), handle both arrival orders cleanly, issue wait bursts sequentially (never overlapping interval timers), and cancel remaining waits if a native `tool-result` binds first.
* **Standing `rules/AGENTS.md` rule:** Instruct the host agent to pass the conversation's exact active workspace or linked Git worktree path whenever opening `<App Name>` or replying to `[<App Name> · Connect Workspace]`, forward `bind_token`, never guess another repository path, and immediately call `<entrypoint_tool>` with `bind_token` + `bind_error` when no active workspace is attached.

### Draft recovery (STD-1 & STD-2)

* Never pop a blocking recovery modal on launch.
* When recoverable unsaved work exists, display a non-intrusive inline toolbar banner with **Open draft** and **Dismiss**.
* Scope drafts strictly by mode:
  * **STD-1 (Bound):** `<workspace>/.<app>/drafts/`
  * **STD-2 (Unbound):** `${PLUGIN_DATA}/drafts/`

### Side panel with App AI + Host AI (Forms 1 to 4)

1. **Zero-wall launch and live updates (Form 1):** Opens directly usable on `{}` or bound directly when invoked by **Host AI**. Subsequent host agent tool calls update the open pane in place.
2. **Direct local edits (Form 3):** Users edit files, adjust layers, or run offline checks in Zone 3 using Zone 2 options, saving eagerly while guarding against concurrent writes.
3. **Lazy App AI helpers (Form 4):** Focused **App AI** actions live in Zone 2 (never Zone 4). When credentials are absent, Forms 1 to 3 work with zero friction; clicking any **App AI** button opens **Configure App AI** lazily. Every **App AI** result stages as a reversible preview (`Accept` / `Reject` or one atomic undo step) and saves accepted edits to disk right away.
4. **Escalation to Host AI (Form 2):** Multi-file or reasoning-heavy tasks go through Zone 4 (**Attach** or **Send** plain-text envelope). Never send identical text to both actions.

### Non-AI / Host-AI-only side panel (Forms 1 to 3)

1. **Zero-wall launch without App AI:** Opens directly usable on `{}` or bound from a tool call, with no App AI auth card and no Form 4 buttons in Zone 2.
2. **Local iteration (Form 3):** Zone 2 holds only local tool options and rule-based checks (collapsed in read-only modes).
3. **Two-way Host AI loop (Forms 1 and 2):** Users attach selections or send structured plain-text envelopes from Zone 4 so **Host AI** performs edits and pushes live updates back into the pane.

---

## 3. Inline widget (no entrypoint)

Inline widgets live inside a single turn of a scrolling chat feed (`≤ 450 px`, `prefersBorder: false`, `ui/notifications/size-changed` emitted promptly).

### Interactive host-turn inline widget

1. **Compact visual or decision card:** Native `ui://` inline tool rendering a visual picker, layout comparison, approval card, or quick decision prompt with at most one compact control row and no nested scroll boxes.
2. **One clear click model:** Gate chat calls on advertised host chat capabilities and fire them strictly inside direct user click handlers:
   * **One-click reply (`ui/message`):** Sends a concise plain-text decision directly back to **Host AI**.
   * **Stage for next prompt (`ui/update-model-context`):** Attaches the selection as a context chip for the user's next turn.
   * **Visual-only preview:** Highlights or filters items locally without touching chat.
3. **Host AI owns reasoning:** Inline widgets never carry separate **App AI** credentials or background job runners.

### Non-AI read-only inline widget

1. **Reliable rendering:** Native `ui://` inline tool (never ad-hoc HTML embeds) displaying a diagram, table, chart, or status card.
2. **Zero side effects:** No `ui/message` or `ui/update-model-context` calls and no unsaved edits.

---

## 4. File viewer (`file` entrypoint, separate tool)

File viewers replace the built-in viewer for chosen file extensions (such as `.psd` or `.stl`) in a side panel file tab or artifact viewer. Register `file` on its own tool hidden from the model (see [antigravity-host.md](antigravity-host.md)).

### File viewer with App AI

1. **Opaque file open:** Receives an opaque host-managed URI (such as `antigravity-file://<uuid>/...`) with no disk path. Load bytes via `resources/read` without applying local directory allowlists to the URI, and report host size-limit errors clearly.
2. **Capability-gated writes and Host AI link:** Enable save controls only when `hostContext` advertises write support (non-local files stay read-only). Show optional `Attach` / `Send` controls only when advertised host chat capabilities confirm an active chat link.
3. **Lazy App AI and eager save:** **App AI** helpers open **Configure App AI** lazily when credentials are missing (also reachable via **Settings (`⌘,`)**), stage reversible previews, and write accepted local edits immediately through the host write method because file viewer iframes destroy immediately when their tab closes.

### Non-AI file viewer

1. **Immediate inspection without App AI:** Opens matching files via `resources/read` with no App AI auth card or background job runner.
2. **Clean read-only, editable, and size-limit states:** Non-local files stay read-only; editable local files save eagerly on change; payloads over the host transfer cap show a clear size-limit error.
