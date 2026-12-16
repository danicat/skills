# Surface user journeys (AI-enabled vs. non-AI)

Use these concrete user flows when designing, building, or auditing an MCP App. Each surface lists both its **AI-enabled** variant and its **non-AI** variant so detached apps never inherit chat-dock habits and non-AI apps never expose dead AI controls.

---

## 1. Global app (`global` entrypoint)

Global apps run in a full-page workspace detached from any chat session. They serve multi-repository workflows and tools that manage the agent or its saved assets.

### AI-enabled global app

1. **Cold start and AI auth discovery:** When a user opens a global app manually from the host sidebar, the host invokes its entrypoint tool with an empty JSON arguments object (`{}`). Render a useful default view right away for empty input instead of requiring parameters. Do not block initial render on cloud credential checks; run those checks in the background at server startup using the same lookup function as live API calls. Load Layer 1 credentials from `${PLUGIN_DATA}/.env` (`~/.gemini/antigravity/plugin_data/<plugin-name>/.env`, mode `0600`, with explicit process `env` overrides for CLI/CI and zero silent auto-detection). Inside Settings, show one read-only AI Authentication card displaying the active backend, resolved source, exact `.env` path, and an **Open `.env`** button (creating a commented template if absent); never accept secrets through an iframe input or chat prompt, and pair the plugin with `skills/setup-ai/SKILL.md`, `scripts/setup-env.sh` (`0755`), and one `suggestedPrompts` setup chip in `plugin.json`. Keep local browsing fully usable when AI auth is absent, and disable AI triggers cleanly with an explanation.
2. **Full-page browse and inspect:** Users browse repositories or agent assets across a full-page layout using either **master-detail single-page transitions** (full-width list/stage transitioning cleanly to a full-width detail view with `← Back`, avoiding empty placeholder panes) or a **multi-pane split** when side-by-side comparison genuinely earns the space, adapting via CSS `@container` queries. Include **zero bottom chat bar** (no `Attach` or `Send` dock), because no conversation owns a global app.
3. **Long-running in-app AI jobs:** Detached backend AI work (pipelines, deep dives, synthesis) can run longer than the `60 s` tool-call timeout. When a user starts a job, clear stale error banners right away and run the task as a polled background job. Stream live timestamped progress logs, show rate-limit backoff status when throttled, and keep a working `Cancel` button available until completion.
4. **Multi-select and reversible batch AI actions:** Selecting two or more items reveals a contextual action bar (visually distinct from any chat dock) offering optional user guidance and a batch AI action (such as combining items). Keep mutations reversible by archiving originals instead of deleting them, and open the newly generated output right away.
5. **Detached handoff and export:** Because no owning chat exists, never depend on `sendMessage()` or `updateModelContext()` to hand off AI outputs (such as a drafted skill or report). Provide native detached actions instead: preview in-app, copy to clipboard, save or export to disk, and track export or promotion status locally.
6. **Model, thinking, and runtime settings:** Put non-secret AI settings inside the single `<dialog closedby="any">` Settings modal: a live-queried model list with a free-text override, thinking level, schedules, and custom prompts. Apply saved changes through in-process hot reload so the user never has to restart the MCP server process.

### Non-AI global app

1. **Instant cold start:** Launching with `{}` opens directly into the full-page workspace (master-detail or multi-pane dashboards, asset managers, telemetry viewers) with no AI auth section, no credential probe, and no background job runner.
2. **Browse, filter, and inspect:** Users search, filter, sort, and inspect items across repositories in real time with zero bottom chat bar.
3. **Read-only worktree safety and export:** Default to read-only inspection on linked Git worktrees so detached edits never clash with active conversation agents. Support local copy and disk export natively.

---

## 2. Side panel app (`aux_pane` entrypoint)

Side panel apps dock beside an active chat session for iterative work inside one project. They stack into four vertical zones (`380` to `500 px` wide) with `"hideFloatingComposer": true`.

### AI-enabled side panel app (Forms 1 to 4)

1. **Docked launch and live updates (Form 1):** Opening from the UI (`{}`) or an agent tool call loads the active target into Zone 3 and shows the bare target name in Zone 1 (with a monochrome branch icon only for linked worktrees). Subsequent host agent tool calls update the live pane in place.
2. **Direct local edits (Form 3):** Users edit files, adjust layers, or run local checks in Zone 3 using active tool options in Zone 2. Edits save eagerly to disk while guarding against concurrent agent writes.
3. **Fast built-in AI helpers (Form 4):** Users trigger focused built-in AI actions from Zone 2 (never Zone 4), backed by pre-warmed Layer 1 credentials. If credentials are missing, Forms 1 to 3 keep working normally and Form 4 buttons disable with a setup hint. Built-in AI stages every result as a reversible preview (`Accept` / `Reject` or one atomic undo step) and writes accepted edits to disk right away so the host agent reads the latest file.
4. **Escalation to the host agent (Form 2):** For multi-file or reasoning-heavy tasks, users use Zone 4 (**Attach** to stage context for their next message, or **Send** to fire an immediate plain-text envelope). Never send identical text to both actions.

### Non-AI side panel app (Forms 1 to 3)

1. **Docked launch without extra credentials:** Opens cleanly on `{}` or an agent tool call with no Layer 1 AI auth check and no Form 4 buttons in Zone 2.
2. **Local iteration (Form 3):** Zone 2 holds only local tool options and deterministic checks (collapsed in read-only modes). Users inspect or edit directly in Zone 3 with eager disk saves.
3. **Two-way host chat loop (Forms 1 and 2):** Users attach selections or send structured plain-text envelopes from Zone 4 so the host agent performs edits and pushes live updates back into the pane.

---

## 3. Inline widget (no entrypoint)

Inline widgets live inside a single turn of a scrolling chat feed. They cannot be docked, scroll out of view on the next reply, and must stay compact (`≤ 450 px`, `prefersBorder: false`, `size-changed` emitted within `100 ms`).

### Interactive host-turn inline widget

1. **Compact comparison or decision:** The host agent calls a native `ui://` inline tool with turn arguments to render a visual picker, layout comparison, approval card, or quick decision prompt with at most one compact control row and no nested scroll boxes.
2. **Direct choice-to-agent handoff:** Gate chat actions on `app.getHostCapabilities()`, fire them strictly inside a direct user click handler, and commit to one upfront click model with clear button labels:
   * **One-click reply (via `app.sendMessage()`):** Immediately sends a concise plain-text decision or action to the host agent (such as approving or rejecting a proposal, picking among options, or choosing to run now vs. snooze) so the user acts without typing a follow-up prompt.
   * **Stage for next prompt (via `app.updateModelContext()`):** Attaches the user's selection as a context chip so they can add extra instructions before sending.
   * **Visual-only preview:** Highlights or filters items locally inside the card without touching chat.
3. **Host agent owns AI reasoning:** Because interactive widgets can hand user choices straight back to the host agent through `sendMessage()` or `updateModelContext()`, inline widgets never run their own AI sign-in, model credentials, or background job runners.

### Non-AI read-only inline widget

1. **Reliable enterprise rendering:** Uses a native `ui://` inline tool (never ad-hoc `generative_ui` embeds, which enterprise desktop sessions block by default) to display a diagram, table, chart, or status card.
2. **Zero side effects:** Makes no `sendMessage()` or `updateModelContext()` calls, stores no unsaved edits, and assumes the widget is read once before the chat feed moves on.

---

## 4. File viewer (`file` entrypoint, separate tool)

File viewers replace the built-in viewer for chosen file extensions (such as `.psd` or `.stl`) in a side panel file tab or the artifact viewer. Always register `file` on its own tool hidden from the model.

### AI-enabled file viewer

1. **Opaque file open:** Clicking a matching file passes `{"file": {"name", "resourceUri": "antigravity-file://<uuid>/..."}}` with no disk path. The app loads file bytes through `resources/read` (intercepted safely by the host) without running local filesystem path allowlists against the URI. Antigravity caps `antigravity-file://` reads and writes at `10 MiB` because file payloads travel as UTF-8 text or base64 blobs over JSON-RPC (`postMessage`); if a source file exceeds `10 MiB`, show a clear error explaining this host transfer limit.
2. **Capability-gated read/write and chat controls:** Check `hostContext["com.google.antigravity/resources"]?.write` before enabling write controls (non-local files omit this capability and stay read-only). Check `app.getHostCapabilities()` before rendering optional `Attach` or `Send` controls, hiding them cleanly when the file opens outside an active chat or in a standalone window.
3. **Reversible built-in AI and eager save:** Optional built-in AI helpers use pre-warmed Layer 1 credentials (gracefully disabled with a setup hint when absent), stage reversible previews, and write accepted local edits immediately via `com.google.antigravity/resources/write` (checking that the saved payload stays within the host's `10 MiB` transfer limit). Because the host destroys file viewer iframes as soon as the tab closes, never rely on background frame caching to preserve unsaved work.

### Non-AI file viewer

1. **Immediate inspection without AI setup:** Opens matching extensions through `resources/read` with no Layer 1 AI auth, no Settings credential probe, and no job runner.
2. **Clean read-only, editable, and size-limit states:** Non-local files (where `hostContext` omits write support) open in read-only mode with edit and save actions clearly disabled. Editable local files save eagerly through `com.google.antigravity/resources/write` so closing the tab never loses work. If a file to read or a modified payload to write exceeds Antigravity's `10 MiB` JSON-RPC transfer cap, report the host size limit clearly instead of failing silently.
