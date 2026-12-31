# Antigravity Host Contract

Use this guide when targeting **Google Antigravity** (Desktop App and `agy` CLI). Keep rules in [SKILL.md](../SKILL.md) host-neutral and handle missing extensions cleanly on other MCP Apps hosts. For low-level transport limits, check https://antigravity.google/docs/mcp-apps.

---

## 1. Shipped Antigravity extensions

Use only the four extensions that ship today. Handle JSON-RPC error `-32601` (`Method not found`) cleanly on other hosts:

| Extension | Purpose | Notes |
| :--- | :--- | :--- |
| `com.google.antigravity/ui` | Entrypoints (`global`, `aux_pane`, `file`), `hideFloatingComposer: true`, and chip `label` metadata on `updateModelContext` | Entrypoint launches invoke `global` and `aux_pane` tools with `{}` |
| `com.google.antigravity/resources` | File viewer local writes via `com.google.antigravity/resources/write` | Active only when `hostContext` advertises write support under `com.google.antigravity/resources` |
| `com.google.antigravity/toggle-aux-pane` | Opens a workspace `file://` URI in its own side panel tab | Not advertised in `hostCapabilities`; send as standard JSON-RPC and handle `-32601` |
| `com.google.antigravity/message` | Optional `_meta: {"com.google.antigravity/message": {"target": "new"}}` on `ui/message` | Starts a background chat in the same project and returns `conversationId` |

Skip deprecated `roots/list` and unshipped workspace pickers. Accept explicit optional `workspace` and `target` arguments on every tool call.

---

## 2. Host limits and lifecycle behavior

| Limit or behavior | Rule | How to design for it |
| :--- | :--- | :--- |
| **`ui://` HTML bundle** | `10 MiB` hard cap | Inline all CSS and JS into one self-contained HTML file under `10 MiB` |
| **Persisted `CallToolResult`** | `1 MiB` cap in chat history | Keep initial results compact; load heavy layers, transcripts, or binaries via targeted read tools |
| **Manual `+` `aux_pane` launch** | Passes `{}` with no workspace (even in a brand-new chat with zero messages sent); later chat calls show an open button instead of pushing `tool-result` into the open manual tab | Open zero-wall on `{}`, provide an always-active Zone 1 **Folder Switcher** (`Browse...` + Recent folders) with immediate `$HOME`-confined access, and run lightweight revision sync so Host AI edits refresh the open pane live (see [tool-parity.md](tool-parity.md)) |
| **In-place Host AI refresh** | Calling `open_<app>` updates an active pane | Apply refreshed payloads smoothly in place without flashing a full-page loading state |
| **Background-chat `open_<app>` auto-open** | Calling `open_<app>` auto-opens the side panel only when the user is actively viewing that conversation; if the user is focused on a different chat, the host does not pop open or steal focus in the background | Do not assume a background `open_<app>` call opened the pane; re-call `open_<app>` once the user is actively viewing the conversation to open it immediately |
| **Webview downloads** | `<a download>` is blocked or dropped | Implement `$HOME` Open/Save via local MCP tools and show the real saved path |
| **Tool-call timeout** | `60 s` typical ceiling | Run App AI tasks over `5 s` with a working `Cancel` button and polled background jobs for longer work |
| **No teardown signal** | Host never sends `ui/resource-teardown` | Save edits eagerly and recover drafts via inline banners (`STD-1` project / `STD-2` scratch) |
| **Inline height** | `150 px` fallback after `100 ms`; `800 px` cap | Emit `ui/notifications/size-changed` within `100 ms` and size inline cards `<= 450 px` |
| **Enterprise inline policy** | Ad-hoc HTML embeds are blocked by default | Ship a native `ui://` inline MCP App tool with no `global`, `aux_pane`, or `file` entrypoint |
| **Detached `ui/message`** | Returns an error result without throwing | Gate Zone 4 on host chat capabilities and check response error flags |
| **`toggle-aux-pane` in Global** | No-op in detached Global views | Never ship an `Open .env` button; show the exact path + **Copy path** button |
| **`agentapi` in stdio MCP** | `ANTIGRAVITY_LS_ADDRESS` is unset | Never ship a `Launch setup chat` button; open **Configure App AI** lazily and from Settings `⌘,` |
| **Dual-auth `variables` / `sampling`** | Plugin UI rejects empty `variables`; `sampling/createMessage` returns `-32601` | Store credentials in `${PLUGIN_DATA}/.env` (`0600`) and call model APIs from the plugin backend |
| **Antigravity CLI (`agy`)** | Ignores `_meta.ui.visibility` | Gate sensitive `visibility: ["app"]` tools on `io.modelcontextprotocol/ui` from `initialize` |

---

## 3. Custom file viewer (`file`) wire contract

Antigravity treats `file` (`{"type": "file", "extensions": [".psd", ".stl"]}`) as its own surface replacing the built-in viewer:

* **Separate tool only:** Never combine `file` and `aux_pane` on one tool. Any `file` tool stays hidden from the model.
* **Immediate teardown:** File viewer iframes destroy as soon as their tab closes. Save edits eagerly.
* **Opaque URI input:** The host passes `{"file": {"name", "resourceUri": "antigravity-file://<uuid>/..."}}`. Skip local path allowlists on `antigravity-file://` URIs.
* **`10 MiB` JSON-RPC cap:** Read bytes via `resources/read` and write local edits via `com.google.antigravity/resources/write` only when `hostContext` advertises write support (non-local files stay read-only). Show a clear size-limit error when a file exceeds `10 MiB`.
* **Optional chat controls:** Show `Attach` / `Send` only when host chat capabilities are advertised.

---

## 4. Packaging (`mcp_config.json`), binary bootstrap, and host folders

Hosts pass two distinct folders to plugin MCP servers and hooks as env vars and `${...}` placeholders (https://antigravity.google/docs/build-plugins):

* **`${PLUGIN_ROOT}` is strictly read-only:** Holds plugin code, manifests, skills, and static assets. Never write to `${PLUGIN_ROOT}` (or beside the running binary) at runtime. Writing there fails on read-only, symlinked, or container installs, wipes caches on skill-only updates, and dirties local checkouts. Use `${PLUGIN_ROOT}` **only** in `mcp_config.json` `args` (never `command`).
* **`${PLUGIN_DATA}` is read-write:** Host-managed persistent folder (`<app_data_dir>/plugin_data/<plugin-dir-name>`), preserved across updates and deleted on uninstall. Store cached binaries in `${PLUGIN_DATA}/bin/`, App AI keys in `${PLUGIN_DATA}/.env` (`0600`), General settings in `${PLUGIN_DATA}/settings.json`, scratch drafts in `${PLUGIN_DATA}/drafts/` (**STD-2**), Recent folders metadata, and all databases/logs/caches inside `${PLUGIN_DATA}`.
* **Never declare `"PLUGIN_DATA": "${PLUGIN_DATA}"` (or `PLUGIN_ROOT`) inside `mcp_config.json` `env`:** Antigravity injects `PLUGIN_DATA` and `PLUGIN_ROOT` automatically, and `agy plugin validate --strict` fails on manifests that redeclare them. Pass `--data-dir ${PLUGIN_DATA}` in `args` instead.
* **Worktree allowlist:** Allow `~/.gemini/antigravity/worktrees` in local root checks so `$HOME` checks do not reject linked worktrees.

### Compiled-binary distribution contract

Plugins shipping compiled binaries should bootstrap them cleanly with no local compiler required:

1. **Cross-platform launcher:** Point `mcp_config.json` `args` at `${PLUGIN_ROOT}/bin/<launcher>`, pass `--data-dir ${PLUGIN_DATA}`, and never redeclare `PLUGIN_ROOT` or `PLUGIN_DATA` in `env`.
2. **Read-only dev override:** Check `${PLUGIN_ROOT}/bin/` first for a local dev binary (and any helper). If present, run it directly with zero network calls and never write to or delete inside `${PLUGIN_ROOT}/bin/`.
3. **Writable binary cache:** Cache downloaded binaries in `${PLUGIN_DATA}/bin/`. When `PLUGIN_DATA` is unset (standalone CLI or tests), fall back to the OS user cache (`~/Library/Caches/<plugin>/bin`, `${XDG_CACHE_HOME:-~/.cache}/<plugin>/bin`, `%LOCALAPPDATA%\<plugin>\Cache\bin`), never a system temp folder.
4. **Version-matched, atomic bootstrap:** Match the version in `plugin.json`, fetch release checksums with bounded timeouts, verify SHA-256 strictly before exposing bytes, stage into a unique temp file **inside the cache dir** for atomic same-filesystem rename, set executable mode on Unix, clean up temp files on error, and recover cleanly from concurrent first-launch rename races. Log only to `stderr` (never `stdout`, which carries JSON-RPC).
5. **Safe old-version pruning:** Prune older `v*` binaries only inside the writable cache dir, ignoring missing, busy, or permission errors so concurrent sessions stay healthy.
6. **Server asset boundaries:** Route all runtime writes to `--data-dir` / `${PLUGIN_DATA}`, resolve companion helpers from the cache dir, and read non-embedded static assets from `${PLUGIN_ROOT}`.

---

## 5. Browser-free CI and direct host verification

Keep automated CI fast and browser-free, and verify visual rendering directly inside the MCP host before shipping:

1. **Automated CI (fast, browser-free, every push):**
   * Static bundle integrity, manifest validation (`agy plugin validate --strict`), unit tests, server path-confinement and tool-parity tests, zero-secret checks, and read-only release-archive bootstrap tests (verifying `${PLUGIN_ROOT}` untouched, `${PLUGIN_DATA}/bin/` cache hit, dev override, unset-`PLUGIN_DATA` fallback, checksum mismatch cleanup, and safe pruning).
2. **Direct visual verification in the MCP host (pre-ship):**
   * Verify WCAG 2.2 AA contrast (`>= 4.5:1` text, `>= 3:1` non-text on `#181A20` to `#282C36` dark surfaces) across **all four theme states**: System Light, System Dark, explicit Light override, and explicit Dark override.
   * Verify narrow `@container` widths (`380` to `500 px`), direct **Folder Switcher** (`Browse...` + Recent folders) in a brand-new chat, `$HOME` Open/Save, inline draft recovery (`STD-1`/`STD-2`), Shadow-DOM tooltip/overlay isolation, clean-env lazy **Configure App AI**, and zero console/page errors.
