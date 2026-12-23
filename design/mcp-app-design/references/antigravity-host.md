# Antigravity host contract

Use this reference when targeting **Google Antigravity** (Desktop App and `agy` CLI). Keep core design rules in [SKILL.md](../SKILL.md) host-neutral, and handle host-specific extensions gracefully on other MCP Apps hosts. For low-level transport and concurrency limits, consult the official public docs at https://antigravity.google/docs/mcp-apps.

---

## 1. Shipped Antigravity extensions

Use only the four Antigravity extensions that actually ship today. Handle JSON-RPC error `-32601` (`Method not found`) cleanly when running on non-Antigravity hosts:

| Extension | Purpose | Notes |
| :--- | :--- | :--- |
| `com.google.antigravity/ui` | Entrypoints (`global`, `aux_pane`, `file`), `hideFloatingComposer: true`, and chip `label` metadata on `updateModelContext` | Entrypoint launches invoke `global` and `aux_pane` tools with `{}` |
| `com.google.antigravity/resources` | File viewer local writes via `com.google.antigravity/resources/write` | Only active when the host context advertises write support under `com.google.antigravity/resources` |
| `com.google.antigravity/toggle-aux-pane` | Opens a workspace `file://` URI in its own side panel tab | Not advertised in `hostCapabilities`; send as a standard JSON-RPC request and handle `-32601` |
| `com.google.antigravity/message` | Optional `_meta: {"com.google.antigravity/message": {"target": "new"}}` on `ui/message` | Starts a background conversation in the same project and returns `conversationId` |

Do not rely on unshipped workspace-picker extensions or deprecated `roots/list`. Accept explicit optional workspace and target arguments on every tool call.

---

## 2. Host limits and lifecycle quirks

| Limit or behaviour | Value / rule | How to design for it |
| :--- | :--- | :--- |
| **`ui://` HTML bundle size** | `10 MiB` hard cap | Inline all CSS and JS into one self-contained HTML file under `10 MiB` |
| **Persisted `CallToolResult` size** | `1 MiB` cap in conversation history | Keep initial tool results compact; fetch layers, transcripts, or binaries via `visibility: ["app"]` tools |
| **Manual `+` `aux_pane` binding** | Manual `+` launches pass `{}` with no workspace in `hostContext`, and a later chat-triggered entrypoint call renders an open-in-side-pane button on the chat card instead of pushing `tool-result` into the already-open manual tab | Open immediately usable on `{}` (zero wall), expose a compact Zone 1 Bind icon using the single-use `bind_token` rendezvous in [user-journeys.md](user-journeys.md) (`inert` + Cancel while pending, `60 s` TTL, immediate unlock on `bind_error` when no workspace is attached); drop `bind_token` once the host forwards `tool-result` or workspace context natively |
| **Webview file downloads** | `<a download>` is blocked or silently discarded inside sandboxed webviews | Never use `<a download>`; implement unbound `$HOME` Open/Save through local MCP server tools and show the real saved filesystem path |
| **Tool-call timeout** | `60 s` typical ceiling | Run long-running App AI jobs as polled background jobs with live progress logs and `Cancel` |
| **No teardown notification** | Host never sends `ui/resource-teardown` | Save edits eagerly and recover unsaved drafts via an inline toolbar banner (`STD-1` bound / `STD-2` unbound) |
| **Inline height fallback** | `150 px` fallback after `100 ms`; `800 px` hard cap | Emit `ui/notifications/size-changed` within `100 ms` and design inline cards for `≤ 450 px` |
| **Enterprise inline policy (`v2.41.0+`)** | Ad-hoc `generative_ui` HTML embeds are blocked by default | Ship a native `ui://` inline MCP App tool (with no `global`, `aux_pane`, or `file` entrypoints) |
| **Detached `ui/message`** | Returns an error result without throwing | Gate Zone 4 on host chat capabilities and always check the response error flag |
| **`toggle-aux-pane` in Global views** | No-op in detached Global views | Never ship an `Open .env` button; show the exact path with a **Copy path** button instead |
| **`agentapi` in stdio MCP servers** | `ANTIGRAVITY_LS_ADDRESS` is unset in stdio subprocesses | Never ship a `Launch setup chat` button; open **Configure App AI** lazily on first App AI click and from Settings (`⌘,`) with a 1-line `rules/AGENTS.md` credential rule (no `skills/setup-ai/SKILL.md` or `suggestedPrompts` setup chip) |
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
  * Write local edits via `com.google.antigravity/resources/write` (`{ uri, text }` or `{ uri, blob }`) only when the host context advertises write support under `com.google.antigravity/resources`. Non-local files omit this capability and stay read-only.
  * Antigravity caps **both reads and writes** over `antigravity-file://` at **`10 MiB`** because payloads travel over JSON-RPC (`postMessage`). If a file or edited payload exceeds `10 MiB`, display a clear error explaining the `10 MiB` host transfer limit.
* **Optional chat link:** Files can open outside a conversation or in a standalone window, so show `Attach` / `Send` controls only when advertised host capabilities confirm `ui/message` or `ui/update-model-context`.

---

## 4. Packaging (`mcp_config.json`), binary distribution, and host directories

Per the Antigravity plugin contract (https://antigravity.google/docs/build-plugins), hosts provide two distinct directories to plugin MCP servers and hooks as both environment variables and `${...}` placeholders in `mcp_config.json`:

* **`${PLUGIN_ROOT}` is strictly read-only:** Holds installed plugin code, manifests, skills, and static assets. Never write to `${PLUGIN_ROOT}` at runtime (nor relative to the running executable or script directory) from launchers, MCP servers, hooks, or bundled scripts. Writing into `${PLUGIN_ROOT}` fails with permission or read-only-filesystem errors on read-only, symlinked, managed, or container installs, loses cached binaries on docs- or skill-only updates, breaks old-version pruning across staged updates, and dirties local dev checkouts. Place `${PLUGIN_ROOT}` **only** in `mcp_config.json` `args` (never in `command`, where Antigravity does not expand it).
* **`${PLUGIN_DATA}` is read-write:** Dedicated host-managed persistent directory (`<app_data_dir>/plugin_data/<plugin-dir-name>`, such as `~/.gemini/antigravity/plugin_data/<plugin-name>`), created automatically on enable, preserved across disable/re-enable and plugin updates, and deleted automatically on uninstall. Store cached executables in `${PLUGIN_DATA}/bin/`, App AI credentials in `${PLUGIN_DATA}/.env` (`0600`), General settings in `${PLUGIN_DATA}/settings.json`, unbound drafts in `${PLUGIN_DATA}/drafts/` (**STD-2**), and any databases, logs, or caches inside `${PLUGIN_DATA}`.
* **Never redeclare `PLUGIN_ROOT` or `PLUGIN_DATA` in `mcp_config.json` `env`:** Antigravity injects both environment variables automatically into plugin subprocesses, and `agy plugin validate --strict` rejects manifests that redeclare them in `env`. When passing the writable data path as a CLI argument, use kebab-case `--data-dir ${PLUGIN_DATA}`.
* **Worktree allowlist:** Include `~/.gemini/antigravity/worktrees` in local filesystem root checks so linked worktree sessions are not rejected by `$HOME` allowlists.

### Compiled-binary distribution contract (language-agnostic)

Plugins that ship compiled platform binaries should bootstrap them automatically on clean machines (requiring no local compiler toolchain) under this behavioural contract:

1. **Cross-platform launcher entrypoint:** Reference the launcher from `${PLUGIN_ROOT}` in `mcp_config.json` `args` (never in `command`), pass `--data-dir ${PLUGIN_DATA}` if using a CLI flag, and never redeclare `PLUGIN_ROOT` or `PLUGIN_DATA` in `env`.
2. **Read-only local dev override:** Check `${PLUGIN_ROOT}/bin/` first for a locally built binary (and any platform companion helper). If present, launch it directly with zero network traffic and never write to or delete files inside `${PLUGIN_ROOT}/bin/`.
3. **Writable binary cache resolution:** Cache downloaded binaries (and companion helpers) in `${PLUGIN_DATA}/bin/` so executables never collide with databases, `.env`, or user state. When `PLUGIN_DATA` is unset (standalone CLI runs, tests, or workspace-local plugins), fall back to the OS-standard user cache directory (`~/Library/Caches/<plugin-name>/bin` on macOS, `${XDG_CACHE_HOME:-~/.cache}/<plugin-name>/bin` on Linux, `%LOCALAPPDATA%\<plugin-name>\Cache\bin` on Windows), never a system temp directory (which can be wiped on reboot or mounted non-executable).
4. **Version-matched, atomic, race-safe bootstrap:**
   * Match cached binaries and companion helpers to the version declared in `plugin.json`.
   * On cache miss, fetch version-pinned release checksums and platform artifacts with bounded network timeouts, and verify SHA-256 strictly before exposing any executable (refuse to keep unverified bytes on mismatch).
   * Stage downloads into a unique temporary file **inside the cache directory** so final replacement is an atomic same-filesystem rename (avoiding cross-mount errors and protecting platform code signing), mark the binary executable on Unix, and delete temp files on any error.
   * Handle concurrent first-launch races gracefully (especially on Windows where replacing an active executable can fail with file-in-use errors): if atomic replacement fails and the target already exists with a valid checksum, remove the temp file and launch the existing target.
   * Write launcher progress and errors strictly to `stderr` (never `stdout`, which carries MCP stdio JSON-RPC), resolve symlinked install roots cleanly, and fail fast with HTTP status, URL, and a local build hint on offline, unsupported-platform, or checksum errors.
5. **Safe pruning of older versions:** After verifying the active binary, prune older `v*` binaries strictly inside the writable cache directory (never under `${PLUGIN_ROOT}/bin/`), ignoring missing-file, busy, and permission errors so concurrently running sessions cannot fail startup.
6. **Server, helper, and static asset boundaries:** Launched servers must route all runtime writes (databases, temp files, logs, `.env`, settings, drafts, state) to `--data-dir` / `${PLUGIN_DATA}` rather than next to the executable, resolve companion helpers from the cache directory (or explicit configuration) instead of `${PLUGIN_ROOT}/bin/`, and read non-embedded static assets from `${PLUGIN_ROOT}`.
7. **Fail-closed pre-ship verification outcomes:**
   * **Release-archive read-only test:** Verify **built release archives** (not only local source checkouts) extracted into a read-only install root (`${PLUGIN_ROOT}` stripped of write permissions). Confirm clean download into `${PLUGIN_DATA}/bin/`, untouched `${PLUGIN_ROOT}`, offline cache-hit reuse, read-only local dev override, unset-`PLUGIN_DATA` OS cache fallback, temp-file cleanup on checksum mismatch, concurrent-launch recovery, and safe old-version pruning.
   * **Clean-environment lazy-auth test:** Test in a clean environment without local developer credentials to verify zero-wall launch, lazy **Configure App AI** onboarding on first App AI click, and actionable error recovery.
   * **Fail-closed real-Chromium Playwright QA:** Run automated Playwright suites in real Chromium verifying Light and Dark themes, WCAG 2.2 AA dark-mode contrast (`>= 4.5:1` text, `>= 3:1` non-text on `#181A20` to `#282C36` surfaces, including explicit Dark Mode while the host injects Light-mode theme context), narrow side-panel widths (`380` to `500 px`), unbound `$HOME` Open/Save, `bind_error` unlock, draft recovery (`STD-1`/`STD-2`), Shadow-DOM overlay isolation, and zero console/page errors. Fail closed if Chromium or any check is missing; never silently skip.
