# Surface user journeys (AI-enabled vs. non-AI)

Use these concrete user flows when designing, building, or auditing an MCP App. Each surface covers both its **AI-enabled** variant and its **non-AI** variant so detached apps never inherit chat-dock habits and non-AI apps never expose dead AI controls.

---

## 1. Global app (`global` entrypoint)

Global apps run in a full-page workspace detached from any chat session. They serve cross-project workflows and tools that manage the agent or its saved files.

### AI-enabled global app

1. **Cold start and AI auth discovery:**
   * When a user opens a global app manually from the host sidebar, the host invokes its entrypoint tool with an empty JSON arguments object (`{}`). Render a useful default view right away instead of requiring input parameters.
   * Run the credential check in the background at server startup (using the exact same lookup function as live API calls) so initial render never stalls on cloud metadata timeouts.
   * Keep local browsing fully usable when AI credentials are missing, and disable AI triggers cleanly with a short explanation pointing to Settings or the plugin's `setup-ai` flow (see [auth-and-security.md](auth-and-security.md)).
2. **Full-page browse and inspect:**
   * Choose either **master-detail single-page transitions** (a full-width list or stage that transitions cleanly to a full-width detail view with `← Back`, avoiding empty placeholder panes) or a **multi-pane split** when side-by-side comparison genuinely earns the space.
   * Adapt layouts with CSS `@container` queries and include **zero bottom chat bar** (no `Attach` or `Send` dock), because no conversation owns a global app.
3. **Long-running in-app AI jobs:**
   * Detached backend AI work (pipelines, deep dives, synthesis) can run longer than the `60 s` tool-call timeout.
   * When a user starts a job, clear stale error banners right away and run the task as a polled background job. Stream live timestamped progress logs, show rate-limit backoff status when throttled, and keep a working `Cancel` button available until completion.
4. **Multi-select and reversible batch AI actions:**
   * Selecting two or more items reveals a contextual action bar (visually distinct from any chat dock) with optional user guidance and a batch AI action (such as combining items).
   * Keep mutations reversible by archiving originals instead of deleting them, and open the newly generated output right away.
5. **Detached handoff and export:**
   * Because no owning chat exists, never rely on `sendMessage()` or `updateModelContext()` to hand off AI outputs (such as a drafted skill or report).
   * Provide native detached actions instead: preview in-app, copy to clipboard, save or export to disk, and track export or promotion status locally.
6. **Model, thinking, and runtime settings:**
   * Place non-secret AI settings inside the single `<dialog closedby="any">` Settings modal: a live-queried model list with a free-text override, thinking level, schedules, and custom prompts.
   * Apply saved changes through in-process hot reload so the user never has to restart the MCP server process.

### Non-AI global app

1. **Instant cold start:** Manual sidebar launches pass an empty arguments object (`{}`) and open directly into the full-page workspace (master-detail or multi-pane dashboards, asset managers, telemetry viewers) with no AI auth card, credential check, or background job runner.
2. **Browse, filter, and inspect:** Users search, filter, sort, and inspect items across repositories in real time with zero bottom chat bar.
3. **Read-only worktree safety and export:** Default to read-only inspection on linked Git worktrees so detached edits never clash with active conversation agents. Support local copy and disk export natively.

---

## 2. Side panel app (`aux_pane` entrypoint)

Side panel apps dock beside an active chat session for iterative work inside one project. They stack into four vertical zones (`380` to `500 px` wide) with `"hideFloatingComposer": true`.

### Unbound cold start ("Connect Workspace" handshake)

Side panel apps opened manually from the host `+` or Plugins menu launch with an empty JSON arguments object (`{}`). One MCP server can serve several open chats at once, including primary checkouts and linked Git worktrees side by side. Use this stateless three-part handshake instead of `roots/list`, a global `LastWorkspace`, or an OS folder picker:

1. **Server side (stateless per request):**
   * The `aux_pane` entrypoint tool accepts optional `workspace` and `target` parameters.
   * When invoked with `{}` (no `workspace`), return an unbound payload (`workspace: ""`, `needsWorkspace: true`) instead of falling back to the server's current working directory, `'.'`, `roots/list`, or a process-global last-workspace variable.
   * Keep zero process-global active-workspace state on the server. Every app-only tool accepts explicit `workspace` and `target` arguments from the iframe so parallel checkouts and linked worktrees never cross-contaminate.
   * When `workspace` is supplied, resolve and validate the path (including Git worktree detection: `isWorktree`, `mainRepo`, `branch`) and return those fields in `structuredContent`.
2. **UI side (iframe):**
   * Pin `activeWorkspace` strictly in iframe JavaScript memory. Never offer a freeform OS folder picker in a side panel app.
   * While unbound (`!activeWorkspace`), display `Connect Workspace` in Zone 1 and a single unbound card in Zone 3 with a primary **Connect Workspace** button gated on `app.getHostCapabilities().message`. When `message` is unavailable, render plain text telling the user to ask the host agent in chat.
   * Clicking **Connect Workspace** (strictly inside a direct user click handler) calls `app.sendMessage()` (checking `res?.isError`) with this plain-text envelope:

     ```text
     [<App Name> · Connect Workspace]
     Open this conversation's active workspace in <App Name> by calling <entrypoint_tool> with the active workspace path.
     ```

   * When the host agent replies by calling `<entrypoint_tool>({ workspace: "<exact path>" })`, the host delivers the new `tool-result` into the already-open iframe. The iframe stores `activeWorkspace` in memory and switches to the bound view. Zone 1 then shows the bare target name, plus a monochrome branch icon and opaque `repo · branch` tooltip on linked worktrees.
3. **Plugin `rules/AGENTS.md` rule:**
   * Add one standing rule instructing the host agent to pass the conversation's exact active workspace or linked Git worktree path whenever opening `<App Name>` or answering a `[<App Name> · Connect Workspace]` message, and never guess another repository path.

### AI-enabled side panel app (Forms 1 to 4)

1. **Docked launch and live updates (Form 1):** Manual `{}` launches bind via the Connect Workspace handshake above; agent tool calls open directly into the bound view. Zone 3 loads the active target and Zone 1 displays its bare name (plus a monochrome branch icon on linked worktrees). Subsequent host agent tool calls update the open pane in place.
2. **Direct local edits (Form 3):** Users edit files, adjust layers, or run local checks in Zone 3 using active tool options in Zone 2. Edits save eagerly to disk while guarding against concurrent agent writes.
3. **Fast built-in AI helpers (Form 4):** Users trigger focused built-in AI actions from Zone 2 (never Zone 4), backed by pre-warmed Layer 1 credentials (see [auth-and-security.md](auth-and-security.md)). If credentials are missing, Forms 1 to 3 keep working normally and Form 4 buttons disable with a setup hint. Built-in AI stages every result as a reversible preview (`Accept` / `Reject` or one atomic undo step) and writes accepted edits to disk right away so the host agent reads the latest file.
4. **Escalation to the host agent (Form 2):** For multi-file or reasoning-heavy tasks, users use Zone 4 (**Attach** to stage context for their next message, or **Send** to fire an immediate plain-text envelope). Never send identical text to both actions.

### Non-AI side panel app (Forms 1 to 3)

1. **Docked launch without extra credentials:** Binds via the same Connect Workspace handshake on `{}` or opens directly from an agent tool call, with no Layer 1 AI auth check and no Form 4 buttons in Zone 2.
2. **Local iteration (Form 3):** Zone 2 holds only local tool options and rule-based checks (collapsed in read-only modes). Users inspect or edit directly in Zone 3 with eager disk saves.
3. **Two-way host chat loop (Forms 1 and 2):** Users attach selections or send structured plain-text envelopes from Zone 4 so the host agent performs edits and pushes live updates back into the pane.

---

## 3. Inline widget (no entrypoint)

Inline widgets live inside a single turn of a scrolling chat feed. They cannot be docked, scroll out of view on the next reply, and must stay compact (`≤ 450 px`, `prefersBorder: false`, `size-changed` emitted promptly).

### Interactive host-turn inline widget

1. **Compact visual or decision card:** The host agent calls a native `ui://` inline tool with turn arguments to render a visual picker, layout comparison, approval card, or quick decision prompt. Keep at most one compact control row with no nested scroll boxes.
2. **One clear click model:** Gate chat calls on `app.getHostCapabilities()` and fire them strictly inside a direct user click handler. Commit upfront to one click behaviour with clear button labels:
   * **One-click reply (`app.sendMessage()`):** Sends a concise plain-text decision right back to the host agent (such as approve/reject, multiple choice, or run now vs. snooze). The user acts without typing a follow-up prompt.
   * **Stage for next prompt (`app.updateModelContext()`):** Attaches the selection as a context chip so the user can add notes before sending.
   * **Visual-only preview:** Highlights or filters items inside the card without touching chat.
3. **Host agent owns AI reasoning:** Because interactive widgets can pass user decisions straight back to the host agent, inline widgets never carry their own AI credentials or background job runners.

### Non-AI read-only inline widget

1. **Reliable rendering:** Uses a native `ui://` inline tool (never ad-hoc `generative_ui` embeds, which enterprise hosts can block) to display a diagram, table, chart, or status card.
2. **Zero side effects:** Makes no `sendMessage()` or `updateModelContext()` calls, holds no unsaved edits, and assumes the card is read once before the feed moves on.

---

## 4. File viewer (`file` entrypoint, separate tool)

File viewers replace the built-in viewer for chosen file extensions (such as `.psd` or `.stl`) in a side panel file tab or artifact viewer. Register `file` on its own tool hidden from the model (see [antigravity-host.md](antigravity-host.md) for wire details).

### AI-enabled file viewer

1. **Opaque file open:** Opening a matching file passes an opaque host-managed URI (such as `antigravity-file://<uuid>/...`) with no disk path. Load file bytes through `resources/read` without applying local directory allowlists to the URI, and report host size-limit errors clearly if a file exceeds the host transfer cap.
2. **Capability-gated writes and chat:** Enable edit and save controls only when `hostContext` advertises write support (non-local files stay read-only). Show optional `Attach` / `Send` controls only when `app.getHostCapabilities()` confirms an active chat link, hiding them cleanly in standalone windows.
3. **Reversible built-in AI and eager save:** Optional built-in AI helpers use pre-warmed Layer 1 credentials (disabled cleanly with a setup hint when absent), stage reversible previews, and write accepted local edits immediately through the host write method. Because the host destroys file viewer iframes when the tab closes, never rely on background frame caching to keep unsaved edits.

### Non-AI file viewer

1. **Immediate inspection without AI setup:** Opens matching files through `resources/read` with no Layer 1 AI auth, credential check, or background job runner.
2. **Clean read-only, editable, and size-limit states:** Non-local files (where `hostContext` omits write support) open in read-only mode with edit and save actions disabled. Editable local files save eagerly on change so closing the tab never loses work. If a read or write payload exceeds the host transfer limit, report the cap clearly instead of failing silently.


