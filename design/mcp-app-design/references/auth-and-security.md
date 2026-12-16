# Authentication and security playbook

Use this guide when a plugin needs its own AI or API keys (Global apps, Side panel Form 4 helpers, or File viewers with built-in AI). Use it when auditing server security boundaries as well.

---

## 1. Layer 1 credentials (`${PLUGIN_DATA}/.env`)

Independent plugin credentials belong in **Layer 1** (host-managed, strictly read-only inside the app UI). Never duplicate, edit, or override Layer 1 secrets inside the app's Settings dialog.

### Single default source of truth

* **Storage path:** Store plugin-owned credentials in `${PLUGIN_DATA}/.env` with owner-only permissions (`mode 0600`). On Antigravity, `${PLUGIN_DATA}` resolves to `~/.gemini/antigravity/plugin_data/<plugin-name>`.
* **Why `${PLUGIN_DATA}/.env`:** Sandboxed harnesses and GUI-launched host processes do not reliably forward interactive shell environment variables, and plugin installation directories (`${PLUGIN_ROOT}`) are overwritten during updates.
* **Precedence and zero silent fallback:** Explicit process environment variables override `.env` values for CLI and CI runs. Never auto-detect or silently fall back to hidden files belonging to other plugins or accounts, which risks billing the wrong account.
* **Standard variable names:** For Google GenAI plugins, support the standard SDK variables (`GOOGLE_GENAI_USE_ENTERPRISE`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `GOOGLE_API_KEY` / `GEMINI_API_KEY`). Apply the exact same `.env` pattern to any non-Google cloud or third-party API.

### Plugin setup scaffolding

Every AI-enabled plugin ships four small pieces so users can set up keys safely without pasting secrets into chat:

1. **`skills/setup-ai/SKILL.md`:** Guides the user through setting up credentials cleanly. Agents may write non-secret configuration (such as provider choice or cloud project and location), while secrets are entered directly by the user into the `0600` `.env` file or via a silent-stdin terminal prompt (`read -rs`), then verified with a secret-free `--check` command.
2. **`scripts/setup-env.sh` (`mode 0755`):** Executable helper that creates `${PLUGIN_DATA}/.env` (`0600`), writes non-secret values or prompts safely via `read -rs`, and exposes a secret-free `--check` mode.
3. **One `suggestedPrompts` setup chip in `plugin.json`:** Surfaces the `setup-ai` workflow cleanly when a user first installs the plugin.
4. **Thin trigger in `rules/AGENTS.md`:** Points the host agent to `skills/setup-ai/SKILL.md` whenever authentication is missing or the user asks to configure AI features, and reminds the agent never to request raw API keys in chat.

### Read-only Settings auth card

Inside the single `<dialog closedby="any">` Settings modal, render **one read-only AI Authentication card** showing:

* Active backend and resolved credential source (for example, process `env` vs. `${PLUGIN_DATA}/.env`).
* Exact `.env` file path.
* An **Open `.env`** button that opens the file for direct editing (creating a commented template with mode `0600` if absent).

**Startup check and live resolver parity:** Run the auth check in the background when the server starts. Use the **exact same credential lookup** that live API calls use. Opening Settings then stays fast (no cloud metadata timeout stalls) and never reports a false green check.

---

## 2. LLM history and tool-visibility boundaries

1. **Keep secrets out of conversation history:** Never place API keys, bearer tokens, upload tokens, or raw credentials in `CallToolResult.content` or any model-visible tool output.
2. **Never accept secrets from chat or iframes:** Never ask users to paste raw API keys into chat (where they persist in session transcripts), and never accept or store Layer 1 secrets sent from the iframe UI.
3. **Treat `visibility: ["app"]` as UI filtering, not a security boundary:** Mark destructive UI actions, Form 4 helpers, and token-fetching tools with `_meta.ui.visibility: ["app"]` so UI hosts hide them from the model. Because CLI clients can ignore `visibility` and expose every listed tool to the model, **also gate sensitive or token-fetching tools on the client advertising `io.modelcontextprotocol/ui`** during `initialize`.
4. **Per-request auth on remote servers:** Remote Streamable HTTP servers must validate OAuth 2.1 / Bearer tokens and verify workspace authorisation on **every** request rather than caching auth per transport session.

---

## 3. Prompt-injection and UI isolation

1. **Gesture-only chat bridge:** Prevent untrusted file contents or tool results from steering the host conversation (prompt-injection confused deputy). Call `ui/message` and `ui/update-model-context` strictly inside direct user click or keystroke handlers, never automatically on page load or inside `ontoolresult`.
2. **Escape all untrusted strings:** Escape file names, branch names, file contents, and `tool-result` fields before rendering into HTML or SVG. Prefer `textContent` over `innerHTML`.
3. **Strict Content Security Policy (CSP):** Keep the default `default-src 'none'` policy on `ui://` HTML resources. Route backend calls through `tools/call` instead of relaxing `connectDomains`. Do not load external CDN scripts unless explicitly allowlisted in `_meta.ui.csp`.

---

## 4. Local file path containment

Whenever a server reads or writes local filesystem paths (note: skip local path allowlists for opaque `antigravity-file://` URIs, which carry no disk path):

1. **Require an explicit allowed root:** Never default root confinement to `nil` or wide-open filesystem access.
2. **Allow host worktree directories:** Explicitly allow `~/.gemini/antigravity/worktrees` on Antigravity so naive `$HOME` allowlists do not break linked worktree sessions.
3. **Reject dangerous path patterns:** Block null bytes, absolute target paths, `..` traversal, OS system folders, and credential directories (`.ssh`, `.gnupg`, `.aws`, `.kube`, `.docker`, `.azure`, `.gcp`, `.config/gcloud`, `.git-credentials`, `.netrc`, `.npmrc`, `keychains`).
4. **Prevent symlink escapes (including new files):** Resolve symlinks before verifying containment. For not-yet-created output files, resolve symlinks on the **deepest existing ancestor** directory first.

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
