# Surface user journeys (AI-enabled vs. non-AI)

Use these concrete user flows when designing, building, or auditing an MCP App. Each surface covers both its **AI-enabled** variant and its **non-AI** variant so detached apps never inherit chat-dock habits and non-AI apps never expose dead AI controls.

---

## 1. Global app (`global` entrypoint)

Global apps run in a full-page workspace detached from any chat session. They serve cross-project workflows and tools that manage the agent or its saved files.

### AI-enabled global app

1. **Cold start and AI auth discovery:**
   * When a user opens a global app manually from the host sidebar, the host invokes its entrypoint tool with an empty JSON arguments object (`{}`). Render a useful default view right away instead of requiring input parameters.
   * Run the credential check in the background at server startup (using the exact same lookup function as live API calls) so initial render never stalls on cloud metadata timeouts.
   * When AI credentials are missing, gate initialization behind the centered 2-tab **Configure AI support** screen on first launch (no degraded non-AI mode), and always expose **Settings (`⌘,`) -> AI Authentication -> Configure AI support** so users can replace or fix credentials anytime (see [auth-and-security.md](auth-and-security.md)).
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
   * Because no owning chat exists, never rely on `ui/message` or `ui/update-model-context` to hand off AI outputs (such as a drafted skill or report).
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

Side panel apps opened manually from the host `+` or Plugins menu launch with an empty JSON arguments object (`{}`). One MCP server can serve several open chats at once, including primary checkouts and linked Git worktrees side by side. Use this stateless handshake instead of `roots/list`, a global `LastWorkspace`, or a freeform OS folder picker.

#### User journey

1. **Unbound launch:** The panel opens immediately into a clean empty state showing `Connect Workspace` in Zone 1 and a single unbound card in Zone 3 with a primary **Connect Workspace** button. Never load a previous project or offer a freeform OS folder picker. If the host cannot send chat messages, show plain text asking the user to open the project through chat.
2. **One-click request:** The user clicks **Connect Workspace**. The button switches to a visible **Connecting...** state while the panel sends a plain-text request to the owning chat carrying a single-use random `bind_token`:

   ```text
   [<App Name> · Connect Workspace]
   Open this conversation's active workspace in <App Name> by calling <entrypoint_tool> with the active workspace path and bind_token "<token>".
   ```

3. **Agent binds the active checkout:** Guided by the plugin's `rules/AGENTS.md`, the host agent calls `<entrypoint_tool>` with this conversation's exact active workspace or linked Git worktree path and forwards `bind_token`.
4. **Instant transition in place:** Whichever arrives first binds the open panel immediately: a native host `tool-result` update, or the single-use `bind_token` handoff. The panel pins that workspace strictly in its own memory, cancels the remaining wait path, updates Zone 1 to the bare target name (plus a monochrome branch icon and opaque `repo · branch` tooltip on linked worktrees), and loads the project in Zone 3.
5. **Clear timeout or error recovery:** If the agent has not replied before the wait window ends, or if a real error occurs, reset the button out of **Connecting...** and show an actionable message telling the user to retry or open the tool card in chat. Never swallow errors or hang silently.

#### Behavioral contract (language-agnostic)

* **Stateless server:** Keep zero process-global active-workspace state. When `<entrypoint_tool>` runs with `{}`, return an unbound state (`workspace: ""`). Require every app-only tool to accept explicit `workspace` and `target` arguments from the open panel. When `workspace` is provided, resolve and validate it (including Git worktree detection) and return those fields in `structuredContent`.
* **Single-use, bounded rendezvous:**
  * When `<entrypoint_tool>` receives both `workspace` and `bind_token`, store the resolved workspace in an ephemeral in-memory slot keyed by `bind_token` (`60 s` expiry, bounded capacity that evicts the earliest-expiring entry first) and wake any waiting request immediately.
  * Expose one UI-gated app-only wait tool (`visibility: ["app"]`, gated on `io.modelcontextprotocol/ui`) that accepts `bind_token` and a short bounded wait duration (for example `10` to `15 s`, safely under host tool-call timeouts).
  * Handle both arrival orders cleanly: if `<entrypoint_tool>` already fulfilled the token, return it right away; otherwise wait until fulfillment or the short burst expires. Delete the slot on first pickup so every token is strictly single-use.
  * On the UI side, generate cryptographically random tokens (validated on the server for length and safe characters) and issue wait bursts **sequentially** (never overlapping interval timers that can pile up against the host's concurrent RPC cap), stopping as soon as either the wait tool or a native `tool-result` binds the panel.
* **Standing `rules/AGENTS.md` rule:** Instruct the host agent to pass the conversation's exact active workspace or linked Git worktree path whenever opening `<App Name>` or replying to `[<App Name> · Connect Workspace]`, forward any `bind_token`, and never guess another repository path.

**Why `bind_token` is needed today:** `bind_token` is an **app-level rendezvous pattern**, not part of the MCP Apps spec (`SEP-1865`) or an Antigravity host extension. Plugins need it today only because three host gaps line up at once:
1. Manual `+` and Plugins menu `aux_pane` launches pass `{}` with no workspace path in `hostContext`.
2. MCP `roots/list` is deprecated.
3. Antigravity currently does not forward a later chat-triggered entrypoint call's `tool-result` into an already-open manual `+` tab (it renders an open-in-side-pane button on the chat card instead).

Once a host passes workspace context natively or forwards `tool-result` into existing manual `aux_pane` tabs, plugins can drop `bind_token` cleanly without changing the user journey.

### AI-enabled side panel app (Forms 1 to 4)

1. **Docked launch and live updates (Form 1):** Manual `{}` launches bind via the Connect Workspace handshake above; agent tool calls open directly into the bound view. Zone 3 loads the active target and Zone 1 displays its bare name (plus a monochrome branch icon on linked worktrees). Subsequent host agent tool calls update the open pane in place.
2. **Direct local edits (Form 3):** Users edit files, adjust layers, or run local checks in Zone 3 using active tool options in Zone 2. Edits save eagerly to disk while guarding against concurrent agent writes.
3. **Fast built-in AI helpers (Form 4):** Users trigger focused built-in AI actions from Zone 2 (never Zone 4), backed by pre-warmed Layer 1 credentials (see [auth-and-security.md](auth-and-security.md)). When a side panel plugin uses its own AI credentials, gate initialization behind the centered 2-tab **Configure AI support** screen when unconfigured (no degraded non-AI mode), and expose **Settings (`⌘,`) -> AI Authentication -> Configure AI support** to replace or fix credentials anytime. Built-in AI stages every result as a reversible preview (`Accept` / `Reject` or one atomic undo step) and writes accepted edits to disk right away so the host agent reads the latest file.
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
2. **One clear click model:** Gate chat calls on advertised host chat capabilities and fire them strictly inside a direct user click handler. Commit upfront to one click behaviour with clear button labels:
   * **One-click reply (`ui/message`):** Sends a concise plain-text decision right back to the host agent (such as approve/reject, multiple choice, or run now vs. snooze). The user acts without typing a follow-up prompt.
   * **Stage for next prompt (`ui/update-model-context`):** Attaches the selection as a context chip so the user can add notes before sending.
   * **Visual-only preview:** Highlights or filters items inside the card without touching chat.
3. **Host agent owns AI reasoning:** Because interactive widgets can pass user decisions straight back to the host agent, inline widgets never carry their own AI credentials or background job runners.

### Non-AI read-only inline widget

1. **Reliable rendering:** Uses a native `ui://` inline tool (never ad-hoc `generative_ui` embeds, which enterprise hosts can block) to display a diagram, table, chart, or status card.
2. **Zero side effects:** Makes no `ui/message` or `ui/update-model-context` calls, holds no unsaved edits, and assumes the card is read once before the feed moves on.

---

## 4. File viewer (`file` entrypoint, separate tool)

File viewers replace the built-in viewer for chosen file extensions (such as `.psd` or `.stl`) in a side panel file tab or artifact viewer. Register `file` on its own tool hidden from the model (see [antigravity-host.md](antigravity-host.md) for wire details).

### AI-enabled file viewer

1. **Opaque file open:** Opening a matching file passes an opaque host-managed URI (such as `antigravity-file://<uuid>/...`) with no disk path. Load file bytes through `resources/read` without applying local directory allowlists to the URI, and report host size-limit errors clearly if a file exceeds the host transfer cap.
2. **Capability-gated writes and chat:** Enable edit and save controls only when `hostContext` advertises write support (non-local files stay read-only). Show optional `Attach` / `Send` controls only when advertised host chat capabilities confirm an active chat link, hiding them cleanly in standalone windows.
3. **Reversible built-in AI and eager save:** Built-in AI helpers use pre-warmed Layer 1 credentials, gating first launch behind the centered 2-tab **Configure AI support** screen when unconfigured (no degraded non-AI mode) with **Settings (`⌘,`) -> AI Authentication -> Configure AI support** always available. Stage reversible previews and write accepted local edits immediately through the host write method. Because the host destroys file viewer iframes when the tab closes, never rely on background frame caching to keep unsaved edits.

### Non-AI file viewer

1. **Immediate inspection without AI setup:** Opens matching files through `resources/read` with no Layer 1 AI auth, credential check, or background job runner.
2. **Clean read-only, editable, and size-limit states:** Non-local files (where `hostContext` omits write support) open in read-only mode with edit and save actions disabled. Editable local files save eagerly on change so closing the tab never loses work. If a read or write payload exceeds the host transfer limit, report the cap clearly instead of failing silently.


