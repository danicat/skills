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
| **`agentapi` in stdio MCP servers** | `ANTIGRAVITY_LS_ADDRESS` is unset in stdio subprocesses | Never ship a `Launch setup chat` button; handle first-launch AI onboarding in the centered 2-tab **Configure AI support** screen with a 1-line `rules/AGENTS.md` credential rule (no `skills/setup-ai/SKILL.md` or `suggestedPrompts` setup chip) |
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

Per the Antigravity plugin contract (https://antigravity.google/docs/build-plugins), hosts provide two distinct directories to plugin MCP servers and hooks as both environment variables and `${...}` placeholders in `mcp_config.json`:

* **`${PLUGIN_ROOT}` is strictly read-only:** Holds installed plugin code, manifests, skills, and static assets. Never write to `${PLUGIN_ROOT}` at runtime (nor relative to `os.Executable()`, `import.meta.url`, `import.meta.dirname`, or `__dirname`) from launchers, MCP servers, hooks, or bundled scripts. Writing into `${PLUGIN_ROOT}` fails with `EROFS` or `EACCES` on read-only, symlinked, managed, or container installs, loses cached binaries on docs- or skill-only updates, breaks old-version pruning across staged updates, and dirties local dev checkouts. Place `${PLUGIN_ROOT}` **only** in `mcp_config.json` `args` or `env`, **never** in `command` (Antigravity does not expand it inside `command`).
* **`${PLUGIN_DATA}` is read-write:** Dedicated host-managed persistent directory (`<app_data_dir>/plugin_data/<plugin-dir-name>`, such as `~/.gemini/antigravity/plugin_data/<plugin-name>`), created automatically on enable, preserved across disable/re-enable and plugin updates, and deleted automatically on uninstall. Pass it for writable runtime state (such as `--data_dir ${PLUGIN_DATA}` or `env`), and store cached executables in `${PLUGIN_DATA}/bin/`, Layer 1 credentials in `${PLUGIN_DATA}/.env` (`0600`), Layer 3 UI preferences in `${PLUGIN_DATA}/preferences.json`, and any databases, logs, or caches inside `${PLUGIN_DATA}`.
* **Worktree allowlist:** Include `~/.gemini/antigravity/worktrees` in local filesystem root checks so linked worktree sessions are not rejected by `$HOME` allowlists.

### Compiled-binary plugin distribution (`bin/launch.mjs`)

For Go, Rust, or other compiled MCP App plugins, ship a zero-dependency Node 18+ trampoline (`bin/launch.mjs`) with version-pinned SHA-256 auto-bootstrap so clean machines install with `agy plugin install https://github.com/<owner>/<repo>` and need no local compiler toolchain:

1. **Cross-platform `mcp_config.json` entrypoint:** Invoke `node` with `${PLUGIN_ROOT}` strictly for read-only script paths and `${PLUGIN_DATA}` for writable state (for example `["${PLUGIN_ROOT}/bin/launch.mjs", "mcp", "--data_dir", "${PLUGIN_DATA}"]`, or pass `PLUGIN_DATA` via `env`). Works identically on macOS, Linux, and Windows, avoids bash scripts, and keeps `${PLUGIN_ROOT}` out of `command`.
2. **Step 1: Local dev override (read-only check):** Check `${PLUGIN_ROOT}/bin/<name>[.exe]` first (and any companion helper binary, such as a macOS recording helper). If present, launch it directly with zero network traffic. Never write to or delete files in `${PLUGIN_ROOT}/bin/`. Local build targets (such as `make install-plugin`) can still build into the local repository's `bin/` directory to trigger this dev override.
3. **Step 2: Resolve a writable `cacheDir` (never `${PLUGIN_ROOT}`):**
   * **Primary:** `path.join(pluginDataDir, 'bin')`, where `pluginDataDir` comes from `process.env.PLUGIN_DATA` (or an explicit `--data_dir` flag passed by `mcp_config.json`). Keep cached executables inside a `bin/` subdirectory so they do not collide with databases, `.env`, or user state in `${PLUGIN_DATA}`.
   * **Fallback when `PLUGIN_DATA` is unset** (standalone CLI runs, tests, or workspace-local plugins without a host-assigned `PLUGIN_DATA`): use an OS-standard user cache directory:
     * macOS: `~/Library/Caches/<plugin-name>/bin`
     * Linux: `${XDG_CACHE_HOME:-~/.cache}/<plugin-name>/bin`
     * Windows: `%LOCALAPPDATA%\<plugin-name>\Cache\bin`
   * **Avoid `os.tmpdir()`** for cached binaries (it can be wiped on reboot or mounted `noexec` on Linux).
   * Call `fs.mkdirSync(cacheDir, { recursive: true })` before writing.
4. **Step 3: Version-matched cache lookup in `cacheDir`:**
   * Check `path.join(cacheDir, '<name>-v<version>-<os>-<arch>[.exe]')` matching `version` in `plugin.json`.
   * If the plugin bundles a companion helper binary (such as a platform audio helper), cache and version-match it in `cacheDir` as well, never in `${PLUGIN_ROOT}/bin/`.
5. **Step 4: Atomic, race-safe download and SHA-256 verification (zero npm deps):**
   * Use Node 18+ built-in `fetch` and `node:crypto`, reading `version` and `repository` from `plugin.json`.
   * Download `checksums.txt` from `https://github.com/<owner>/<repo>/releases/download/v<version>/checksums.txt` with `AbortSignal.timeout()`.
   * Download `<name>-<os>-<arch>[.exe]` (plus any platform companion helper) and verify SHA-256 strictly against `checksums.txt` before moving anything into place (refuse to write unverified bytes on mismatch).
   * Write downloads to a unique temp file **inside `cacheDir`** (such as `.<filename>.tmp-${process.pid}-${randomHex}`). Keeping the temp file in `cacheDir` guarantees an atomic same-filesystem `rename` (no `EXDEV` across mounts, safe for Apple Silicon code signing) and stops concurrent launches from clobbering each other.
   * Set executable permissions (`0o755`) on Unix before or after rename, and delete the temp file on any error.
   * Handle concurrent first-launch races (especially on Windows, where renaming over an active `.exe` can throw `EEXIST`, `EPERM`, or `EBUSY`): if `rename` fails and the target file already exists and passes size/checksum verification, delete the temp file and launch the existing target.
   * Write progress and errors strictly to `stderr` (never `stdout`, which carries MCP stdio JSON-RPC).
   * Use `fs.realpathSync()` when checking direct entrypoint execution so macOS `/var` -> `/private/var` and symlinked plugin roots resolve cleanly.
   * Fail fast with HTTP status, URL, and a local build hint if offline, unsupported OS/arch, or checksum mismatch.
6. **Step 5: Safe pruning of older versions in `cacheDir`:**
   * After ensuring the current version is in place, prune older `v*` binaries for the plugin inside `cacheDir`.
   * Ignore `ENOENT`, `EBUSY`, and `EPERM` when unlinking so another concurrently running session's binary cannot fail startup.
   * Never attempt to delete stale binaries from `${PLUGIN_ROOT}/bin/` (it may be read-only).
7. **Step 6: Server, companion-binary, and static asset paths:**
   * Confirm the launched server never assumes writable files live next to `os.Executable()`; route all runtime writes (databases, temp files, logs, `.env`, state) to `--data_dir` / `${PLUGIN_DATA}`.
   * Resolve companion helpers from `cacheDir` (sibling directory, explicit flag/env, or `PATH`), not `${PLUGIN_ROOT}/bin/`.
   * Read non-embedded static assets from `${PLUGIN_ROOT}`, not `cacheDir`.
8. **Step 7: CI, release pairing, and read-only verification:**
   * Pair with `.github/workflows/release.yml` cross-compiling `darwin/arm64`, `darwin/amd64`, `linux/amd64`, `linux/arm64`, and `windows/amd64` plus `sha256sum checksums.txt` on every `v*` tag.
   * Run unit tests (`node --test bin/launch.test.mjs`) covering cache-dir resolution (including unset `PLUGIN_DATA` OS fallback), temp-file cleanup on checksum mismatch, concurrent rename recovery, and `ENOENT`/`EBUSY`/`EPERM`-tolerant pruning.
   * Run a **read-only `PLUGIN_ROOT` smoke test** before shipping: copy the plugin to a temp directory, strip write permissions recursively (`chmod -R a-w "$TMP_ROOT"`, including `bin/`), point `PLUGIN_DATA` to a fresh writable temp directory, and launch with the exact `mcp_config.json` arguments. Confirm it succeeds without `EROFS`/`EACCES`, writes the binary into `$PLUGIN_DATA/bin/`, leaves `$TMP_ROOT` untouched, honours a local dev binary in read-only `$TMP_ROOT/bin/`, hits cache on re-run without network traffic, falls back to the OS user cache when `PLUGIN_DATA` is unset, and prunes older `v*` binaries in `$PLUGIN_DATA/bin/` (restore `chmod -R u+w "$TMP_ROOT"` before cleanup).
