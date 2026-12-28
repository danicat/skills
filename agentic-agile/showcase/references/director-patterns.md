# Director Patterns Cookbook

Runnable templates and commands for the rules defined in [SKILL.md](../SKILL.md).

---

## 1. Storyboard template

See [SKILL.md Section 1](../SKILL.md#1-storyboard-and-standalone-framing) for standalone framing, value ordering, and Dark Mode rules.

| Scene | Value and focus | Spoken beat (2 sentences, ~20 to 30 words) | Visual action (1.0x pacing) |
| :--- | :--- | :--- | :--- |
| `0. Opening` | Standalone framing | "Acme Board brings team tasks, reviews, and release checks into one live workspace. Next, we walk through creating work, reviewing proof, and handling invalid uploads." | Settled filled board; parked cursor; `>= 2.5 s` hold from second zero |
| `1. Core happy path` | Top value flow | "Creating a new card opens inline editing right inside the column. Typing the title and priority saves at once so teammates see updates live." | Smooth SVG cursor (350 ms) + ripple + spotlight + 1.0x typing + `>= 2.0 s` hold |
| `2. Team flow` | Review proof | "Live filters narrow the board by owner and tag without losing scroll position. Opening the review drawer shows full proof before a human signs off." | Spotlight filter bar; open drawer (`>= 2.5 s` hold); clear spotlight before closing |
| `3. Edge recovery` | Resilience | "When a bad file is uploaded, an inline note says what went wrong. Closing the dialog restores the prior state without losing unsaved edits." | Spotlight error and recovery (`>= 2.0 s` hold); caption clears header and footer |
| `4. Dark Mode (optional)` | Theme work only | "Dark Mode keeps every badge, border, and button crisp and clear. Theme choices stay scoped per workspace with zero manual syncing." | Include only for theme work; spotlight toggle and verify contrast |

---

## 2. Gemini TTS clip generation (`gemini-3.8-flash-tts`)

See [SKILL.md Section 2](../SKILL.md#2-continuous-voiceover-audio) for cadence, host-step isolation, and pre-capture listening rules.

```bash
mkdir -p "<scratch>/audio"
gemini-api tts "Acme Board brings team tasks, reviews, and release checks into one live workspace. Next, we walk through creating work, reviewing proof, and handling invalid uploads." \
  -v Kore --out "<scratch>/audio/beat-00-opening.wav"
gemini-api tts "Creating a new card opens inline editing right inside the column. Typing the title and priority saves at once so teammates see updates live." \
  -v Kore --out "<scratch>/audio/beat-01-create.wav"
```

---

## 3. Shared-clock WebAudio harness and capture constants

See [SKILL.md Section 3](../SKILL.md#3-beat-synced-capture-10x-pacing-and-safe-framing) for sync, `<= 720px` viewport, and unobstructed overlay rules.

* **Playwright version:** `playwright-core >= 1.66` (VP9 / `ffmpeg-1013`).
* **Viewports (`viewport` = `recordVideo.size`):** `1280x720` (Desktop), `720x720` (Compact), `390x720` (Mobile).
* **Synced reading hold:** `await page.waitForTimeout(Math.max(2500, remainingAudioMs + 450));`
* **Clean server shutdown:** Call `server.closeAllConnections()` before `server.close()`.

```js
// Parent-host shared-clock audio harness (served on 127.0.0.1)
window.__showcaseAudio = (() => {
  const ctx = new AudioContext({ sampleRate: 48000 });
  const dest = ctx.createMediaStreamDestination();

  // Inaudible -100 dB 30 Hz tone stops Opus DTX from dropping silence frames
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.frequency.value = 30;
  gain.gain.value = 0.00001;
  osc.connect(gain).connect(dest);
  osc.start();

  const chunks = [];
  const recorder = new MediaRecorder(dest.stream, {
    mimeType: "audio/webm;codecs=opus",
    audioBitsPerSecond: 128000,
  });
  recorder.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };

  const decoded = new Map();
  return {
    async preload(entries) {
      await ctx.resume();
      for (const { id, url } of entries) {
        const buf = await (await fetch(url)).arrayBuffer();
        decoded.set(id, await ctx.decodeAudioData(buf));
      }
    },
    startRecording() { recorder.start(250); },
    playBeat(id) {
      const audioBuf = decoded.get(id);
      if (!audioBuf) throw new Error(`Missing preloaded beat: ${id}`);
      const src = ctx.createBufferSource();
      src.buffer = audioBuf;
      src.connect(dest);
      src.start();
      return audioBuf.duration;
    },
    stopAndExportBase64() {
      return new Promise((resolve) => {
        recorder.onstop = async () => {
          osc.stop();
          const blob = new Blob(chunks, { type: "audio/webm" });
          const arr = new Uint8Array(await blob.arrayBuffer());
          let bin = "";
          for (let i = 0; i < arr.length; i++) bin += String.fromCharCode(arr[i]);
          resolve(btoa(bin));
        };
        recorder.stop();
      });
    },
  };
})();
```

---

## 4. Four-layer live-service sandbox boilerplate

See [SKILL.md Section 4](../SKILL.md#4-four-layer-live-service-sandbox) for full isolation requirements.

```bash
SANDBOX_ROOT=$(mktemp -d)
export HOME="$SANDBOX_ROOT/home"
export USERPROFILE="$SANDBOX_ROOT/home"
export XDG_CONFIG_HOME="$SANDBOX_ROOT/xdg"
export XDG_DATA_HOME="$SANDBOX_ROOT/data"
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$SANDBOX_ROOT/workspace"
# Unset API keys, cloud auth vars, Git tokens, and publish tokens before launching the app
```

```js
// Loopback-only Playwright network guard (register before page.goto)
await context.route("**/*", (route) => {
  const url = route.request().url();
  if (/^(https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?\/|data:|blob:)/.test(url)) {
    return route.continue();
  }
  return route.abort("blockedbyclient");
});
```

---

## 5. Sync check, lossless mux, posters, and HTTP 206 gallery

See [SKILL.md Section 5](../SKILL.md#5-lossless-mux-direct-watch-check-and-206-gallery-review) for direct watch-check and review rules.

```bash
# 1. Remux MediaRecorder WebM so ffprobe reads exact audio duration (not N/A)
#    Save stopAndExportBase64() output to raw-audio.webm before running this step.
ffmpeg -y -i "<scratch>/audio/raw-audio.webm" -c copy "<scratch>/audio/audio.webm"

# 2. Verify < 1.0s A/V delta before muxing
VID_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/videos/video.webm")
AUD_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/audio/audio.webm")
python3 -c "
delta = abs(float('$VID_DUR') - float('$AUD_DUR'))
assert delta < 1.0, f'A/V duration delta {delta:.3f}s >= 1.0s'
print(f'PASS: A/V duration delta = {delta:.3f}s')
"

# 3. Lossless WebM mux (zero drift, zero re-encode)
ffmpeg -y -i "<scratch>/videos/video.webm" -i "<scratch>/audio/audio.webm" \
  -map 0:v:0 -map 1:a:0 -c copy -shortest \
  "<scratch>/videos/app-narrated.webm"

# 4. Optional H.264 + AAC .mp4 for external sharing
ffmpeg -y -i "<scratch>/videos/app-narrated.webm" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart \
  "<scratch>/videos/app-narrated.mp4"

# 5. Post-mux chapter posters (never call page.screenshot() mid-recording)
ffmpeg -y -ss 2.0 -i "<scratch>/videos/app-narrated.webm" -frames:v 1 "<scratch>/posters/scene-00.png"
ffmpeg -y -ss 14.0 -i "<scratch>/videos/app-narrated.webm" -frames:v 1 "<scratch>/posters/scene-01.png"

# 6. Confirm both video and audio streams exist
ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "<scratch>/videos/app-narrated.webm"
```

### Drop-in HTTP 206 gallery server

Run `node serve-gallery.mjs "<scratch>/showcase"` to serve videos over `127.0.0.1` with byte-range seeking (`206 Partial Content`):

```js
// <scratch>/showcase/serve-gallery.mjs
import fs from "node:fs";
import http from "node:http";
import path from "node:path";

const ROOT = path.resolve(process.argv[2] || ".");
const MIME = { ".html": "text/html", ".webm": "video/webm", ".mp4": "video/mp4", ".png": "image/png" };

const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, "http://127.0.0.1").pathname).replace(/^\/+/, "") || "index.html";
  const file = path.resolve(ROOT, rel);
  if (!file.startsWith(ROOT + path.sep) && file !== ROOT) return res.writeHead(403).end();
  let stat;
  try { stat = fs.statSync(file); } catch { return res.writeHead(404).end(); }
  const type = MIME[path.extname(file)] || "application/octet-stream";
  const range = req.headers.range;
  if (range) {
    const [s, e] = range.replace(/bytes=/, "").split("-");
    const start = Number(s) || 0;
    const end = e ? Math.min(Number(e), stat.size - 1) : stat.size - 1;
    if (start >= stat.size || start > end) return res.writeHead(416, { "Content-Range": `bytes */${stat.size}` }).end();
    res.writeHead(206, {
      "Accept-Ranges": "bytes",
      "Content-Range": `bytes ${start}-${end}/${stat.size}`,
      "Content-Length": end - start + 1,
      "Content-Type": type,
    });
    return fs.createReadStream(file, { start, end }).pipe(res);
  }
  res.writeHead(200, { "Accept-Ranges": "bytes", "Content-Length": stat.size, "Content-Type": type });
  fs.createReadStream(file).pipe(res);
});
server.listen(0, "127.0.0.1", () => console.log(`http://127.0.0.1:${server.address().port}/`));
```

### Responsive multi-video gallery card template

```html
<!-- <scratch>/showcase/index.html -->
<!doctype html>
<meta charset="utf-8" />
<title>Showcase Review Gallery</title>
<style>
  body { margin: 0; padding: 24px; font: 14px/1.5 system-ui, sans-serif; background: #0f1117; color: #e6edf3; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(480px, 1fr)); gap: 20px; }
  .card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 16px; }
  video { width: 100%; border-radius: 8px; background: #000; }
  .chapters { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  button { background: #21262d; color: #e6edf3; border: 1px solid #30363d; border-radius: 6px; padding: 6px 10px; cursor: pointer; }
  button:hover { background: #30363d; }
</style>
<main class="grid">
  <article class="card">
    <h2>Core Flow (1.0x Narrated)</h2>
    <video id="v1" controls preload="metadata" poster="posters/scene-00.png" src="videos/app-narrated.webm"></video>
    <div class="chapters" data-video="v1">
      <button data-t="0">00:00 Opening</button>
      <button data-t="14">00:14 Core Flow</button>
      <button data-t="32">00:32 Edge Recovery</button>
    </div>
  </article>
  <!-- Duplicate <article class="card"> with id="v2" to compare multiple showcases side by side -->
</main>
<script>
  document.querySelectorAll(".chapters button").forEach((btn) => {
    btn.onclick = () => {
      const v = document.getElementById(btn.closest(".chapters").dataset.video);
      v.currentTime = Number(btn.dataset.t);
      v.play();
    };
  });
</script>
```

---

## 6. MCP App stdio host harness (zero mocks)

Record a real stdio MCP App (`ui://...`) inside the four-layer temp sandbox with zero mock backends. Spawn the live server over stdio and proxy `postMessage` JSON-RPC between the app iframe and the server process. For side-panel apps, render an adjacent Host AI chat pane so viewers see `Attach` pills, `Send` requests, and live tool-parity updates on screen.

```js
// <scratch>/mcp-host-harness.mjs (run with Node; point Playwright at the printed 127.0.0.1 URL)
import { spawn } from "node:child_process";
import http from "node:http";
import readline from "node:readline";

export async function startMcpAppHost({ cmd, args, env, openTool, openArgs, uiUri, showChatPane = true }) {
  // 1. Spawn the real MCP server over stdio inside the stripped temp sandbox env
  const proc = spawn(cmd, args, { env, stdio: ["pipe", "pipe", "inherit"] });
  const pending = new Map();
  let nextId = 1;
  readline.createInterface({ input: proc.stdout }).on("line", (line) => {
    if (!line.trim()) return;
    const msg = JSON.parse(line);
    if (msg.id != null && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result);
    }
  });
  const rpc = (method, params = {}) => new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    proc.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });

  // 2. Initialize MCP session, invoke open tool, and read the real ui:// HTML
  await rpc("initialize", { protocolVersion: "2025-03-26", capabilities: {}, clientInfo: { name: "showcase-host", version: "1.0" } });
  proc.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
  const initialResult = await rpc("tools/call", { name: openTool, arguments: openArgs });
  const resource = await rpc("resources/read", { uri: uiUri });
  const appHtml = resource.contents[0].text;

  // 3. Host shell page: iframe + optional adjacent Host AI chat pane for side-panel MCP Apps
  const hostHtml = `<!doctype html><meta charset="utf-8" /><style>
    body { margin: 0; display: flex; height: 100vh; font: 13px/1.4 system-ui, sans-serif; background: #0f1117; color: #e6edf3; }
    #chat { width: 320px; border-right: 1px solid #30363d; padding: 12px; display: ${showChatPane ? "flex" : "none"}; flex-direction: column; gap: 8px; overflow: auto; }
    .pill { background: #1f2937; border: 1px solid #3b82f6; border-radius: 999px; padding: 4px 10px; font-size: 12px; }
    .msg { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 8px 10px; white-space: pre-wrap; }
    iframe { flex: 1; border: 0; height: 100vh; background: #fff; }
  </style>
  <aside id="chat"><strong>Host AI</strong><div id="pills"></div><div id="feed"></div></aside>
  <iframe id="app" src="/app"></iframe>
  <script>
    const frame = document.getElementById("app");
    const pills = document.getElementById("pills");
    const feed = document.getElementById("feed");
    const INITIAL = ${JSON.stringify(initialResult).replace(/</g, "\\u003c")};
    const reply = (id, result, error) => frame.contentWindow.postMessage(
      error ? { jsonrpc: "2.0", id, error } : { jsonrpc: "2.0", id, result }, "*"
    );
    window.addEventListener("message", async (ev) => {
      if (ev.source !== frame.contentWindow || !ev.data || ev.data.jsonrpc !== "2.0") return;
      const { id, method, params } = ev.data;
      if (method === "ui/initialize") {
        reply(id, { protocolVersion: "2026-01-26", hostInfo: { name: "showcase-host", version: "1.0" }, hostCapabilities: {} });
        frame.contentWindow.postMessage({ jsonrpc: "2.0", method: "ui/notifications/tool-result", params: INITIAL }, "*");
      } else if (method === "tools/call") {
        const res = await fetch("/rpc", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ method, params }) }).then((r) => r.json());
        reply(id, res.result, res.error);
      } else if (method === "ui/update-model-context") {
        pills.innerHTML = "";
        const pill = document.createElement("span");
        pill.className = "pill";
        pill.textContent = "Attached: " + (params?.content?.[0]?.text || "Context").slice(0, 48);
        pills.appendChild(pill);
        reply(id, {});
      } else if (method === "ui/message") {
        const div = document.createElement("div");
        div.className = "msg";
        div.textContent = params?.content?.[0]?.text || JSON.stringify(params);
        feed.appendChild(div);
        reply(id, {});
      }
    });
    // Helper so the Playwright director can push live tool-parity updates into the app pane
    window.__hostCallTool = async (name, args) => {
      const res = await fetch("/rpc", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ method: "tools/call", params: { name, arguments: args } }) }).then((r) => r.json());
      frame.contentWindow.postMessage({ jsonrpc: "2.0", method: "ui/notifications/tool-result", params: res.result }, "*");
      return res.result;
    };
  </script>`;

  // 4. Local loopback server bridging /rpc to the live stdio MCP process
  const server = http.createServer(async (req, res) => {
    if (req.url === "/") return res.writeHead(200, { "Content-Type": "text/html" }).end(hostHtml);
    if (req.url === "/app") return res.writeHead(200, { "Content-Type": "text/html" }).end(appHtml);
    if (req.url === "/rpc" && req.method === "POST") {
      let body = "";
      for await (const chunk of req) body += chunk;
      try {
        const { method, params } = JSON.parse(body);
        const result = await rpc(method, params);
        return res.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify({ result }));
      } catch (err) {
        return res.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify({ error: { code: -32000, message: err.message } }));
      }
    }
    res.writeHead(404).end();
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  return {
    url: `http://127.0.0.1:${server.address().port}/`,
    callTool: (name, arguments_) => rpc("tools/call", { name, arguments: arguments_ }),
    close: () => { server.closeAllConnections(); server.close(); proc.kill(); },
  };
}
```

Wait for `frameLocator("#app")` to settle before starting beat 0, and call `host.close()` in `finally` so no orphan MCP process lingers.
