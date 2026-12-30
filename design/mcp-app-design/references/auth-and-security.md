# Authentication, Settings, Error Copy, and Security Playbook

Use this guide when adding **App AI** credentials, building Settings and error banners, or auditing filesystem confinement, UI isolation, and loopback server boundaries.

Use exact labels everywhere: **App AI** (plugin backend credentials configured lazily in Settings `⌘,`) vs. **Host AI** (IDE chat agent via Zone 4). Never use `"Local AI"`, `"Local Fix"`, `"coding agent"`, or `"Configure AI support"`.

---

## 1. Settings and App AI credentials (`${PLUGIN_DATA}/.env`)

### Settings contract (zero secrets)

Place all settings inside one native `<dialog closedby="any">` modal (with backdrop-click fallback). Put one concept per card (never glue unrelated sections with `&` such as `"Models & Paths"`), and include a **`System | Light | Dark`** Theme picker in every app (never `"Host"` or `"Follow Host"`):

* **Side panel apps (Two-Tier Settings):**
  * **General (`${PLUGIN_DATA}/settings.json`):** User defaults across sessions and scratch launches.
  * **This Workspace (`<workspace>/.<app>/settings.json`):** Project overrides (linked Git worktrees inherit repo identity) with per-key override badges and one-click reset controls.
* **Global apps (Single-Tier Settings):**
  * Show **General (`${PLUGIN_DATA}/settings.json`)** only and omit the workspace scope bar cleanly.
* **One canonical file and key schema:** Store all non-secret settings in `${PLUGIN_DATA}/settings.json`. Never duplicate into `preferences.json` or drift key names between UI controls and model-visible settings tools. Never store secrets in `settings.json`.
* **One consistent save model:** Use either **all eager-save** (showing `"Saved"` only after an edit, never immediately on dialog open) or **one single bottom Save bar**. Never stack multiple independent `Save` buttons across cards inside one Settings modal, and never run hidden side effects (like saving the open file or starting a background sweep) from a preference toggle without stating it clearly.

### Single source of truth for App AI (`${PLUGIN_DATA}/.env`)

* **Storage path:** Store **App AI** credentials only in `${PLUGIN_DATA}/.env` (`mode 0600`). Sandboxed hosts do not reliably forward shell env vars, and `${PLUGIN_ROOT}` is strictly read-only.
* **Standard variable names (Google GenAI / ADK example):**
  * **Enterprise / ADC:** `GOOGLE_GENAI_USE_ENTERPRISE=true`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION=global`.
  * **API Key:** `GOOGLE_GENAI_USE_ENTERPRISE=false`, `GEMINI_API_KEY` (or `GOOGLE_API_KEY`).
  * Use the same `.env` pattern for any other cloud or third-party API.
* **Isolated in-process hot reload:** Reload managed keys from `${PLUGIN_DATA}/.env` into an isolated, thread-safe store without mutating process-global env vars or reading unmanaged keys. Switches and removals take effect at once with zero restart, zero fallback files, and zero ambient-env magic.
* **Startup check parity:** Use the exact same credential lookup for startup checks and live calls so Settings never shows a false green badge. Run background pre-warming at startup **only** when lookup does slow network or cloud-metadata I/O; skip pre-warming for instant local `.env` reads.

### Lightweight setup scaffolding

Every plugin with **App AI** ships two small pieces alongside the lazy in-app **Configure App AI** screen:

1. **Native `<plugin> setup auth` CLI:** Supports `--path` (prints resolved `.env` path), `--check` (secret-free status), `--init` (creates `.env` with `0600`), and `--enterprise <project> --location <loc>`.
2. **One-line `rules/AGENTS.md` rule:** Never ask users to paste raw API keys into chat; direct App AI setup to **Configure App AI** (opened lazily on first App AI click and reachable via Settings `⌘,`).

Do **not** ship a per-plugin `skills/setup-ai/SKILL.md` or setup prompt chips. Extra setup skills waste context tokens on every turn.

### App-only auth tool contracts (`visibility: ["app"]`)

Gate these three UI-only auth tools on `io.modelcontextprotocol/ui`:

* **`app_get_settings`:** Returns General (and Workspace, for Side panels) settings with override flags, resolved `.env` path, whether `.env` exists, and structured secret-free auth status (`configured`, `backend` as `"gemini_enterprise" | "gemini_api" | "none"`, `source`, `project`, `location`, plain `detail`).
* **`app_configure_enterprise_auth({ project, location })`:** Validates non-empty `project` (default `location: "global"`), writes `${PLUGIN_DATA}/.env` (`0600`), reloads the isolated store, rebuilds the AI client, and returns refreshed settings. Save only: never runs a live network probe or auto-closes.
* **`app_refresh_auth({ expected_backend })`:** Fails fast if `.env` is missing, incomplete, or mismatches `expected_backend`; reloads the isolated store; rebuilds the AI client; and runs a bounded `15 s` live provider probe (kept injectable for offline tests).

Also expose secret-free `auth: { configured, backend }` in your **model-visible** `get_settings` / `<app>_config` tool so Host AI can check App AI readiness before invoking App AI tools (see [tool-parity.md](tool-parity.md)).

### Lazy `Configure App AI` screen (Zero-Wall Default)

* Never block plugin launch behind **Configure App AI**. Open it lazily when the user clicks an **App AI** action while unconfigured, or anytime via **Settings (`⌘,`) -> App AI Authentication -> Configure App AI** (pure non-AI apps omit this card).
* Keep the screen open across `Save`, `Test`, and `Refresh` so it never auto-closes before the user clicks **Continue**:
  * **Tab 1 (Enterprise / ADC):** Project ID and Location (`global`) inputs with **Save** (save only), **Test** (`app_refresh_auth`, `expected_backend: "gemini_enterprise"`), and **Continue** (disabled until green).
  * **Tab 2 (API Key; never accepts raw keys in the iframe):** Shows exact `${PLUGIN_DATA}/.env` path, **Copy path** button, and 2-line `.env` snippet, with **Refresh** (`app_refresh_auth`, `expected_backend: "gemini_api"`) and **Continue** (disabled until green).
* Never ship an `Open .env` button (no-op in detached Global views), a `Launch setup chat` button (stdio MCP lacks the host address), dual-auth `mcpServers.<server>.variables` fields (plugin UI rejects empty fields), or `sampling/createMessage` (returns `-32601`).

---

## 2. Theme isolation and error copy contract

### Theme token isolation

* Apply host `ctx.styles.variables` AND `ctx.styles.css` **only in `System` mode**.
* Whenever explicit **`Light`** or **`Dark`** mode is active (including after async preference load), ignore incoming `hostcontextchanged` theme updates and remove any host inline `--color-*` custom properties from `:root.style`.
* Keep manual-override styles aligned with elevated neutral dark surfaces (`#181A20` to `#282C36`), `--ui-on-accent` button text, `>= 4.5:1` text contrast, and `>= 3:1` border/icon contrast.

### Plain-English error and toast contract

1. **Always pass explicit tones:** Pass `info`, `success`, `warning`, or `danger` explicitly to every toast or banner. Never infer severity by regex-matching words like `"error"` or `"failed"` in the message string.
2. **State what failed, why, and how to recover:** Never show dead-end messages (`"Copy failed"`, `"Unexpected error"`, `"Layer is locked"`). Tell the user the next step (`"Copy failed. Switch to Raw view to copy manually."`, `"Layer is locked. Unlock it in the Layers panel to edit."`).
3. **Zero plumbing leaks in UI copy:** Never expose raw OS errors (`open ...: no such file`), JSON-RPC method names (`ui/message`, `ui/download-file`), internal block IDs (`b-4`), API enums (`finishReason`), HTTP headers (`X-Directory`), platform-wrong labels (`"Finder"` on Linux/Windows), `launchd`, `mode 0600`, `"Layer 1"`, `"scratch sessions"`, or raw stack traces (hide optional technical details behind a collapsed toggle).

---

## 3. Secrets, visibility, prompt injection, and CSP

1. **Zero secrets in model output, chat, iframes, or settings JSON:** Keep keys and tokens out of `CallToolResult.content`, chat transcripts, iframes, and `settings.json`.
2. **Never treat `visibility: ["app"]` alone as security:** CLI clients can ignore `visibility` and show every tool to the model. Always gate sensitive `app_*` tools on `io.modelcontextprotocol/ui` from `initialize`.
3. **Per-request auth on remote servers:** Remote Streamable HTTP servers must validate OAuth 2.1 / Bearer tokens and workspace permissions on every request.
4. **Gesture-only chat bridge:** Call `ui/message` and `ui/update-model-context` only inside direct user click or keystroke handlers, never on page load or inside `tool-result` handlers.
5. **Escape untrusted text and keep strict CSP:** Render filenames, branch names, file contents, and tool outputs as escaped plain text, never raw HTML. Keep `default-src 'none'` CSP, route backend calls through `tools/call`, and avoid external CDNs unless allowlisted in `_meta.ui.csp`.
6. **Shadow-DOM overlay isolation:** Mount floating tooltips, menus, HUDs, drawers, and modals inside Shadow DOM roots so document or canvas styles never bleed into app chrome.

---

## 4. Local file path containment

Skip local path checks for opaque `antigravity-file://` URIs (they carry no disk path). For all local filesystem reads and writes:

1. **`$HOME`-confined roots:**
   * Confine all local filesystem reads, writes, and folder browsing to `$HOME` via the local MCP server and display the real saved path (never `<a download>`). Allow `~/.gemini/antigravity/worktrees` on Antigravity so `$HOME` checks do not block linked Git worktrees.
   * When a tool call passes an explicit `workspace`, scope that operation strictly to the specified workspace or linked worktree root. Never default root confinement to wide-open filesystem access.
2. **Block dangerous paths:** Reject null bytes, `..` traversal, OS system folders, and real OS credential stores (`.ssh`, `.gnupg`, `.aws`, `.kube`, `.docker`, `.azure`, `.gcp`, `.config/gcloud`, `.git-credentials`, `.netrc`, `.npmrc`, `Library/Keychains`).
3. **Prefer kernel-enforced roots:** Use OS/runtime root-confined handles over userland symlink walks to avoid TOCTOU races. When inspecting repos outside `$HOME`, combine the credential denylist with symlink-resolved ancestor containment.

---

## 5. Local loopback HTTP servers and worktree safety

Prefer MCP `tools/call` over a local HTTP server. When a loopback server is genuinely required (for example WebAssembly runners or large binary transfers):

* Bind strictly to `127.0.0.1` (never `0.0.0.0`).
* Enforce a strict `Host` check (`127.0.0.1:<port>` or `localhost:<port>`) to block DNS rebinding.
* Require an automatic per-session random token fetched only via an `io.modelcontextprotocol/ui`-gated `app_*` tool and kept strictly in iframe memory (never `localStorage`).
* Return `Access-Control-Allow-Origin: *` (sandboxed iframes send `Origin: null`; paired with the per-session token and strict `Host` check, this stays secure across webviews).
* **Worktree safety:** Never delete a primary repo worktree. Keep Global apps read-only on linked worktrees by default, and require explicit inline confirmation before removing a dirty linked worktree.
