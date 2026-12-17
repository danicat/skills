# Antigravity host contract

Use this reference when targeting **Google Antigravity** (Desktop App and `agy` CLI). Keep core design rules in [SKILL.md](../SKILL.md) host-neutral, and handle host-specific extensions gracefully on other MCP Apps hosts. For low-level transport and concurrency limits, consult the official public docs at https://antigravity.google/docs/mcp-apps.

---

## 1. Shipped Antigravity extensions

Use only the four Antigravity extensions that actually ship today. Handle JSON-RPC error `-32601` (`Method not found`) cleanly when running on non-Antigravity hosts:

| Extension | Purpose | Notes |
| :--- | :--- | :--- |
| `com.google.antigravity/ui` | Entrypoints (`global`, `aux_pane`, `file`), `hideFloatingComposer: true`, and chip `label` metadata on `updateModelContext` | Entrypoint launches invoke `global` and `aux_pane` tools with `{}` |
| `com.google.antigravity/resources` | File viewer local writes via `com.google.antigravity/resources/write` | Only active when `hostContext["com.google.antigravity/resources"]?.write` exists |
| `com.google.antigravity/toggle-aux-pane` | Opens a workspace `file://` URI in its own side panel tab | Not advertised in `hostCapabilities`; call via generic `app.request()` and handle `-32601` |
| `com.google.antigravity/message` | Optional `_meta: {"com.google.antigravity/message": {"target": "new"}}` on `ui/message` | Starts a background conversation in the same project and returns `conversationId` |

Do not rely on unshipped workspace-picker extensions or deprecated `roots/list`. Accept explicit optional workspace and target arguments on every tool call.

---

## 2. Host limits and lifecycle quirks

| Limit or behaviour | Value / rule | How to design for it |
| :--- | :--- | :--- |
| **`ui://` HTML bundle size** | `10 MiB` hard cap | Inline all CSS and JS into one self-contained HTML file under `10 MiB` |
| **Persisted `CallToolResult` size** | `1 MiB` cap in conversation history | Keep initial tool results compact; fetch layers, transcripts, or binaries via `visibility: ["app"]` tools |
| **Manual `+` `aux_pane` binding** | Manual `+` launches pass `{}` with no workspace in `hostContext`, and a later chat-triggered entrypoint call renders an open-in-side-pane button on the chat card instead of pushing `tool-result` into the already-open manual tab | Use the stateless **Connect Workspace** single-use `bind_token` rendezvous in [user-journeys.md](user-journeys.md) (short bounded sequential wait calls with instant wakeup, `60 s` TTL, earliest-expiring eviction, UI-gated, cancelled if `tool-result` arrives first); drop `bind_token` once the host forwards `tool-result` or workspace context natively |
| **Tool-call timeout** | `60 s` typical ceiling | Run long-running backend AI jobs as polled background jobs with live progress logs and `Cancel` |
| **No teardown notification** | Host never sends `ui/resource-teardown` | Save edits eagerly as they happen; frames can reload or close without warning and abort in-flight calls |
| **Inline height fallback** | `150 px` fallback after `100 ms`; `800 px` hard cap | Emit `ui/notifications/size-changed` within `100 ms` and design inline cards for `≤ 450 px` |
| **Enterprise inline policy (`v2.41.0+`)** | Ad-hoc `generative_ui` HTML embeds are blocked by default | Ship a native `ui://` inline MCP App tool (with no `global`, `aux_pane`, or `file` entrypoints) |
| **Detached `sendMessage()`** | Resolves `{ isError: true }` without throwing | Gate Zone 4 on `app.getHostCapabilities()` and always check `res?.isError` |
| **Antigravity CLI (`agy`)** | Ignores `_meta.ui.visibility` and exposes all tools to the model | Gate sensitive or token-fetching `visibility: ["app"]` tools on the client advertising `io.modelcontextprotocol/ui` |
| **MCP `initialize` handshake** | Still used to advertise `io.modelcontextprotocol/ui` | Keep `initialize` enabled via the official SDK while keeping every `tools/call` sessionless |

---

## 3. Custom file viewer (`file`) wire contract

Antigravity treats `file` (`{"type": "file", "extensions": [".psd", ".stl"]}`) as a fourth surface. It replaces the built-in viewer inside a side panel file tab or the artifact viewer:

* **Separate tool only:** Always put `file` on its own tool; never combine `file` and `aux_pane` on one tool. Any `file` tool is automatically hidden from the model regardless of `visibility`.
* **Immediate iframe teardown:** Unlike `global` and `aux_pane` views (which Antigravity can keep alive in memory when hidden), the host destroys a `file` viewer iframe as soon as its tab closes. Save edits eagerly.
* **Opaque URI input:** Instead of `{}` or a filesystem path, the host passes `{"file": {"name", "resourceUri": "antigravity-file://<uuid>/..."}}`. Never apply local directory allowlists to `antigravity-file://` URIs.
* **Reads and writes (`10 MiB` JSON-RPC cap):**
  * Read file bytes via `resources/read` (intercepted safely by the host, returning base64-encoded bytes).
  * Write local edits via `com.google.antigravity/resources/write` (`{ uri, text }` or `{ uri, blob }`) only when `hostContext["com.google.antigravity/resources"]?.write` is present. Non-local files omit this capability and stay read-only.
  * Antigravity caps **both reads and writes** over `antigravity-file://` at **`10 MiB`** because payloads travel over JSON-RPC (`postMessage`). If a file or edited payload exceeds `10 MiB`, display a clear error explaining the `10 MiB` host transfer limit.
* **Optional chat link:** Files can open outside a conversation or in a standalone window, so show `Attach` / `Send` controls only when `app.getHostCapabilities()` confirms `message` / `updateModelContext`.

---

## 4. Packaging (`mcp_config.json`) and host directories

* **`${PLUGIN_ROOT}` placement:** Place `${PLUGIN_ROOT}` **only** in `mcp_config.json` `args` or `env`, **never** in `command`. Antigravity does not expand `${PLUGIN_ROOT}` inside `command`; launch bundled binaries via `env` or `sh -c` / `bash`.
* **Persistent plugin data (`${PLUGIN_DATA}`):** Expands to `~/.gemini/antigravity/plugin_data/<plugin-name>`, surviving plugin upgrades. Store Layer 1 credentials in `${PLUGIN_DATA}/.env` (`0600`) and Layer 3 UI preferences in `${PLUGIN_DATA}/preferences.json`.
* **Worktree allowlist:** Include `~/.gemini/antigravity/worktrees` in local filesystem root checks so linked worktree sessions are not rejected by `$HOME` allowlists.
