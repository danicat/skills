# Authentication and security playbook

Use this guide when a plugin needs its own AI or API keys (Global apps, Side panel Form 4 helpers, or File viewers with built-in AI). Use it when auditing server security boundaries as well.

---

## 1. Layer 1 credentials (`${PLUGIN_DATA}/.env`)

Independent plugin credentials belong in **Layer 1** (`${PLUGIN_DATA}/.env`). Never accept raw API keys or secrets inside the iframe UI or chat history.

### Single source of truth and isolated hot reload

* **Storage path:** Store plugin-owned credentials in `${PLUGIN_DATA}/.env` with owner-only permissions (`mode 0600`). On Antigravity, `${PLUGIN_DATA}` resolves to `~/.gemini/antigravity/plugin_data/<plugin-name>`.
* **Why `${PLUGIN_DATA}/.env`:** Sandboxed harnesses and GUI-launched host processes do not reliably forward interactive shell environment variables, and `${PLUGIN_ROOT}` is strictly read-only and replaced on plugin updates.
* **Standard variable names:** For Google GenAI / ADK plugins, use the official SDK variables:
  * **Enterprise / ADC:** `GOOGLE_GENAI_USE_ENTERPRISE=true`, `GOOGLE_CLOUD_PROJECT`, and `GOOGLE_CLOUD_LOCATION=global`.
  * **API Key:** `GOOGLE_GENAI_USE_ENTERPRISE=false` and `GEMINI_API_KEY` (or `GOOGLE_API_KEY`).
  * Apply the same `.env` pattern for any non-Google cloud or third-party API.
* **Isolated in-process hot reload:** Reload managed credential keys from `${PLUGIN_DATA}/.env` into an isolated, concurrency-safe credential store without mutating process-global environment variables or importing unmanaged keys. Backend switches and key removals take effect immediately without restarting the MCP server. Use zero legacy config-file fallbacks and zero ambient-environment magic (never auto-detect or silently inherit hidden files from other plugins or accounts).

### Plugin setup scaffolding (cross-platform CLI + thin rule)

Every plugin with separate AI auth ships two lightweight pieces alongside the in-app **Configure AI support** UI so macOS, Linux, and Windows users can configure credentials cleanly without shell scripts or secrets in chat:

1. **Native `<plugin> setup auth` CLI subcommand:** Cross-platform terminal interface supporting `--path` (prints the resolved `${PLUGIN_DATA}/.env` path), `--check` (secret-free status check), `--init` (creates `${PLUGIN_DATA}/.env` `0600`), `--enterprise <project> --location <loc>`, and `--set-secret <KEY>`.
   * **`--set-secret <KEY>` rules:** Fail fast with a non-zero exit code when stdin is not an interactive terminal, read with masked/no-echo input, clear sensitive buffers from memory after trimming, reject blank values, and automatically set `GOOGLE_GENAI_USE_ENTERPRISE=false` whenever storing `GEMINI_API_KEY` or `GOOGLE_API_KEY`.
2. **One-line rule in `rules/AGENTS.md`:** Never ask the user to paste raw API keys into chat; direct AI setup or credential changes to **Configure AI support** (shown on first launch and reachable anytime via **Settings (`⌘,`)**).

Do **not** ship a per-plugin `skills/setup-ai/SKILL.md` or a `suggestedPrompts` setup chip. The centered 2-tab **Configure AI support** UI handles first-launch onboarding directly; shipping a separate setup skill in every plugin wastes `<skills>` context tokens on every turn.

### App-only MCP tool contracts (`_meta.ui.visibility: ["app"]`)

Expose these three app-only tools (gated on `io.modelcontextprotocol/ui`) so every plugin follows one predictable wire contract:

* **`app_get_settings`:** Returns the resolved `.env` path, whether `.env` exists, and structured auth status (`configured`, `backend` as `"gemini_enterprise" | "gemini_api" | "none"`, `source`, `project`, `location`, and a plain-language `detail` string).
* **`app_configure_enterprise_auth({ project, location })`:** Validates a non-empty `project` (defaulting `location` to `"global"`), writes `${PLUGIN_DATA}/.env` (`0600`), reloads the isolated credential store, rebuilds the live AI client, and returns the refreshed settings payload. Save only: never runs a live network probe or auto-closes the screen.
* **`app_refresh_auth({ expected_backend })`:** Fails fast if `.env` is missing; reloads the isolated credential store and rebuilds the live AI client; fails fast with a mismatch error if `expected_backend` is provided and differs from the loaded backend; fails fast if credentials are incomplete; runs a bounded `15 s` live provider verification probe (kept injectable so offline tests stay deterministic); and redacts secrets from any returned error.

### Settings AI Authentication card and `Configure AI support` screen

* **Unified first-launch gate (no degraded non-AI mode):** Whenever a plugin uses its own AI credentials (independent of host chat AI), always gate initialization behind the centered 2-tab **Configure AI support** screen on first launch when unconfigured. Do not offer a degraded non-AI mode or disabled AI buttons with setup hints. Pure non-AI plugins that never call a separate AI backend omit this screen and the Settings card entirely.
* **Settings status card (`Settings (⌘,) -> AI Authentication -> Configure AI support`):** Inside `<dialog closedby="any">`, always render one compact **AI Authentication** card showing the active backend pill and plain status detail (zero design-spec meta-commentary such as `Layer 1`, `Read-Only`, or `mode 0600`) plus a **Configure AI support** button so users can replace or fix credentials anytime.
* **Two-tab setup screen with orthogonal single-purpose buttons (No Surprises):**
  * **Guard against silent auto-close:** Keep the setup screen explicitly open across `Save`, `Test`, and `Refresh` actions so an unconfigured app transitioning to green never silently closes the setup screen before the user clicks **Continue**.
  * **Tab 1 (Enterprise / ADC):** Inputs for Project ID and Location (default `global`), paired with three distinct buttons:
    * **Save:** Calls `app_configure_enterprise_auth` (`Save` only, no probe or auto-close).
    * **Test:** Calls `app_refresh_auth` with `expected_backend: "gemini_enterprise"` and reports pass/fail status in place without auto-closing.
    * **Continue:** Disabled until the test passes green.
  * **Tab 2 (API Key; never accepts raw keys in the iframe):** Displays the exact `${PLUGIN_DATA}/.env` path, a **Copy path** button, and a 2-line `.env` snippet, paired with two distinct buttons:
    * **Refresh:** Calls `app_refresh_auth` with `expected_backend: "gemini_api"` and reports pass/fail status in place without auto-closing.
    * **Continue:** Disabled until the check passes green.

### Removed patterns and host limits

* **No per-plugin `skills/setup-ai/SKILL.md` or `suggestedPrompts` setup chip:** First-launch onboarding belongs in the centered 2-tab **Configure AI support** UI; extra setup skills bloat `<skills>` context on every turn.
* **No `Open .env` button:** `com.google.antigravity/toggle-aux-pane` is a no-op in detached Global views.
* **No `Launch setup chat` button:** Spawning host conversations from stdio MCP subprocesses fails because the host local-server address is unset.
* **No `mcpServers.<server>.variables` for dual-auth:** Antigravity's plugin UI rejects empty variable fields.
* **No `sampling/createMessage`:** Returns `-32601 Method not found` on Antigravity.

**Startup check and live resolver parity:** Use the **exact same credential lookup** for startup checks and live API calls so Settings never reports a false green check. Run a background pre-warm at startup **only** when credential resolution performs blocking network or cloud-metadata I/O; omit background pre-warming when resolution is an instant local `.env` read.

---

## 2. LLM history and tool-visibility boundaries

1. **Keep secrets out of conversation history:** Never place API keys, bearer tokens, upload tokens, or raw credentials in `CallToolResult.content` or any model-visible tool output.
2. **Never accept secrets from chat or iframes:** Never ask users to paste raw API keys into chat (where they persist in session transcripts), and never accept or store Layer 1 secrets sent from the iframe UI.
3. **Treat `visibility: ["app"]` as UI filtering, not a security boundary:** Mark destructive UI actions, Form 4 helpers, and token-fetching tools with `_meta.ui.visibility: ["app"]` so UI hosts hide them from the model. Because CLI clients can ignore `visibility` and expose every listed tool to the model, **also gate sensitive or token-fetching tools on the client advertising `io.modelcontextprotocol/ui`** during `initialize`.
4. **Per-request auth on remote servers:** Remote Streamable HTTP servers must validate OAuth 2.1 / Bearer tokens and verify workspace authorisation on **every** request rather than caching auth per transport session.

---

## 3. Prompt-injection and UI isolation

1. **Gesture-only chat bridge:** Prevent untrusted file contents or tool results from steering the host conversation (prompt-injection confused deputy). Call `ui/message` and `ui/update-model-context` strictly inside direct user click or keystroke handlers, never automatically on page load or inside tool-result handlers.
2. **Escape all untrusted strings:** Escape file names, branch names, file contents, and `tool-result` fields before rendering into HTML or SVG. Render untrusted strings as plain text rather than raw HTML.
3. **Strict Content Security Policy (CSP):** Keep the default `default-src 'none'` policy on `ui://` HTML resources. Route backend calls through `tools/call` instead of relaxing `connectDomains`. Do not load external CDN scripts unless explicitly allowlisted in `_meta.ui.csp`.

---

## 4. Local file path containment

Whenever a server reads or writes local filesystem paths (note: skip local path allowlists for opaque `antigravity-file://` URIs, which carry no disk path):

1. **Require an explicit allowed root:** Never default root confinement to unset or wide-open filesystem access.
2. **Allow host worktree directories:** Explicitly allow `~/.gemini/antigravity/worktrees` on Antigravity so naive `$HOME` allowlists do not break linked worktree sessions.
3. **Reject dangerous path patterns:** Block null bytes, absolute target paths, `..` traversal, OS system folders, and real OS credential stores (`.ssh`, `.gnupg`, `.aws`, `.kube`, `.docker`, `.azure`, `.gcp`, `.config/gcloud`, `.git-credentials`, `.netrc`, `.npmrc`, and OS keychain paths such as `Library/Keychains`, rather than bare folder names like `keychains` that legitimate codebases use).
4. **Prefer kernel-enforced root confinement:** Prefer OS- or runtime-native root-confined filesystem handles over hand-rolled userland symlink walkers, which invite time-of-check-to-time-of-use (TOCTOU) races. For developer tools that legitimately inspect repositories outside `$HOME` where a single fixed root does not fit, combine the credential denylist above with symlink-resolved containment (resolving the deepest existing ancestor for not-yet-created output files).

---

## 5. Local loopback HTTP servers

Prefer MCP `tools/call` over running a local HTTP server. When a plugin genuinely needs a loopback server (such as a WebAssembly runner or large binary upload handler):

* Bind strictly to `127.0.0.1` (never `0.0.0.0`).
* Require a per-process random bearer or upload token, fetched only through an `io.modelcontextprotocol/ui`-gated `visibility: ["app"]` tool.
* Validate both `Origin` and `Host` headers on every request.
* Hold tokens only in iframe memory; never store them in `localStorage`.

---

## 6. Safe worktree lifecycle

* Never allow an MCP App to delete a primary repository worktree.
* Keep global apps read-only on linked worktrees by default so detached edits never conflict with an active conversation agent.
* If a global app offers deleting a linked worktree that has uncommitted changes, require an explicit inline confirmation step inside the view before removing it.
