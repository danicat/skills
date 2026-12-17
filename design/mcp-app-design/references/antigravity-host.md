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
| **`toggle-aux-pane` in Global views** | No-op in detached Global views | Never ship an `Open .env` button; show the exact path with a **Copy path** button instead |
| **`agentapi` in stdio MCP servers** | `ANTIGRAVITY_LS_ADDRESS` is unset in stdio subprocesses | Never ship a `Launch setup chat` button; rely on `suggestedPrompts` + `rules/AGENTS.md` |
| **Dual-auth `variables` / `sampling`** | Plugin UI rejects empty `mcpServers.<server>.variables` fields; `sampling/createMessage` returns `-32601` | Store dual-auth credentials in `${PLUGIN_DATA}/.env` (`0600`) via `<plugin> setup auth` and call model APIs directly from the plugin backend |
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

## 4. Packaging (`mcp_config.json`), binary distribution, and host directories

* **`${PLUGIN_ROOT}` placement:** Place `${PLUGIN_ROOT}` **only** in `mcp_config.json` `args` or `env`, **never** in `command`. Antigravity does not expand `${PLUGIN_ROOT}` inside `command`.
* **Persistent plugin data (`${PLUGIN_DATA}`):** Expands to `~/.gemini/antigravity/plugin_data/<plugin-name>`, surviving plugin upgrades. Store Layer 1 credentials in `${PLUGIN_DATA}/.env` (`0600`) and Layer 3 UI preferences in `${PLUGIN_DATA}/preferences.json`.
* **Worktree allowlist:** Include `~/.gemini/antigravity/worktrees` in local filesystem root checks so linked worktree sessions are not rejected by `$HOME` allowlists.

### Compiled-binary plugin distribution (`bin/launch.mjs`)

For Go, Rust, or other compiled MCP App plugins, ship a zero-dependency Node 18+ trampoline (`bin/launch.mjs`) with version-pinned SHA-256 auto-bootstrap so clean machines install with `agy plugin install https://github.com/<owner>/<repo>` and need no local compiler toolchain:

1. **Cross-platform `mcp_config.json` entrypoint:** Invoke `node` with `["${PLUGIN_ROOT}/bin/launch.mjs", "mcp"]`. Works identically on macOS, Linux, and Windows, avoids bash scripts, and keeps `${PLUGIN_ROOT}` out of `command`.
2. **Binary resolution order:**
   1. `${PLUGIN_ROOT}/bin/<name>[.exe]` (local dev build always wins with zero network traffic).
   2. `${PLUGIN_ROOT}/bin/<name>-v<version>-<os>-<arch>[.exe]` matching `version` in `plugin.json`.
   3. `${PLUGIN_ROOT}/bin/<name>-<os>-<arch>[.exe]` (manually placed platform binary).
3. **First-run auto-bootstrap (built-in `fetch` + `node:crypto`, zero npm deps):**
   * Read `version` and `repository` from `plugin.json`.
   * Download `checksums.txt` from `https://github.com/<owner>/<repo>/releases/download/v<version>/checksums.txt` with `AbortSignal.timeout()`.
   * Download `<name>-<os>-<arch>[.exe]` and verify its SHA-256 digest strictly against `checksums.txt` (refuse to write unverified bytes on mismatch).
   * Write to a PID-scoped temp file, `chmod 0755` on Unix, atomically rename into `bin/` (safe under concurrent MCP + hook startup and Apple Silicon code signing), and prune older cached `v*` binaries for that platform.
   * Write progress and errors strictly to `stderr` (never `stdout`, which carries MCP stdio JSON-RPC).
   * Use `fs.realpathSync()` when checking direct entrypoint execution so macOS `/var` -> `/private/var` and symlinked plugin directories resolve cleanly.
   * Fail fast with HTTP status, URL, and a local build fallback hint if offline, unsupported OS/arch, or checksum mismatch.
4. **CI and release pairing:** Pair with `.github/workflows/release.yml` cross-compiling `darwin/arm64`, `darwin/amd64`, `linux/amd64`, `linux/arm64`, and `windows/amd64` plus `sha256sum checksums.txt` on every `v*` tag, and run `node --test bin/launch.test.mjs` in CI.
