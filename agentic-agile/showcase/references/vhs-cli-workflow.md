# Charm VHS Terminal Cookbook

Runnable templates and commands for scripted terminal demos using Charm VHS (`vhs`). Follow [SKILL.md](../SKILL.md) for framing, natural voice, sandbox, and review rules.

---

## 1. Prerequisite check (fail fast)

Verify all required tools are available on `PATH` before writing a tape or recording. Stop and report any missing binary instead of installing tools silently.

```bash
for bin in vhs ttyd ffmpeg ffprobe gemini-api; do
  command -v "$bin" >/dev/null 2>&1 || { echo "Missing required tool: $bin" >&2; exit 1; }
done
```

---

## 2. Natural AI narration and beat timing

See [SKILL.md Section 2](../SKILL.md#2-continuous-voiceover-audio) for cadence and pre-capture listening rules. Never use macOS `/usr/bin/say` or any robotic OS text-to-speech engine.

Generate each scene's WAV clip outside the app sandbox. Listen to every clip via `read_file`, then measure exact lengths so VHS `Sleep` steps match speech 1:1:

```bash
mkdir -p "<scratch>/audio" "<scratch>/output"
gemini-api tts "Your CLI checks project health in seconds. Next, we validate config files and verify every manifest." \
  -v Kore --out "<scratch>/audio/beat-00-opening.wav"
gemini-api tts "Running the validator checks every manifest for valid versions and tags. All checks pass with zero warnings." \
  -v Kore --out "<scratch>/audio/beat-01-validate.wav"

for f in "<scratch>/audio"/beat-*.wav; do
  echo "$(basename "$f"): $(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$f")s"
done
```

---

## 3. Readable VHS tape template (`1280x720`, 1.0x pace)

See [SKILL.md Sections 1 and 3](../SKILL.md#1-storyboard-and-standalone-framing) for standalone framing and `<= 720px` height rules.

* **Calm opening and clean cuts:** Seed the opening screen with a clean prompt inside `Hide`...`Show` so frame one starts settled with zero personal paths, and clear between scenes with `Ctrl+L`.
* **Exact beat sync:** Set each scene's `Sleep` time to match its spoken beat plus a `0.6s` breath (`1.0s` tail on the final scene), minus typing and command run time.

```tape
Output "<scratch>/output/cli-video.mp4"

Set Shell "bash"
Set Width 1280
Set Height 720
Set FontSize 20
Set Padding 28
Set Framerate 30
Set TypingSpeed 55ms
Set WindowBar Colorful
Set Theme "Catppuccin Mocha"

# Scene 0: Settled opening screen synced to beat-00-opening.wav
Hide
Type "export PS1='$ ' && clear && ls -1"
Enter
Sleep 400ms
Show
Sleep 7.8s

# Scene 1: Primary CLI command synced to beat-01-validate.wav + 1.0s tail hold
Ctrl+L
Type "my-cli validate"
Enter
Sleep 7.5s
```

Run VHS inside the four-layer sandbox ([SKILL.md Section 4](../SKILL.md#4-four-layer-live-service-sandbox)). Preserve UTF-8 locale and `TMPDIR` while stripping secrets:

```bash
SANDBOX_ROOT=$(mktemp -d)
mkdir -p "$SANDBOX_ROOT/home" "$SANDBOX_ROOT/xdg" "$SANDBOX_ROOT/workspace"
env -i \
  PATH="$PATH" \
  HOME="$SANDBOX_ROOT/home" \
  XDG_CONFIG_HOME="$SANDBOX_ROOT/xdg" \
  TMPDIR="${TMPDIR:-/tmp}" \
  TERM="xterm-256color" \
  LANG="en_US.UTF-8" \
  sh -c 'cd "$1" && vhs "$2"' _ "$SANDBOX_ROOT/workspace" "<scratch>/demo.tape"
```

---

## 4. Audio assembly, lossless mux, and watch check

See [SKILL.md Section 5](../SKILL.md#5-lossless-mux-direct-watch-check-and-206-gallery-review) for the mandatory watch-and-listen check and HTTP 206 gallery review.

```bash
# 1. Join WAV beats with 0.6s breath and 1.0s tail (24 kHz mono matches gemini-api tts)
ffmpeg -y \
  -i "<scratch>/audio/beat-00-opening.wav" \
  -i "<scratch>/audio/beat-01-validate.wav" \
  -f lavfi -t 0.6 -i anullsrc=r=24000:cl=mono \
  -f lavfi -t 1.0 -i anullsrc=r=24000:cl=mono \
  -filter_complex "[0:a][2:a][1:a][3:a]concat=n=4:v=0:a=1[aout]" \
  -map "[aout]" "<scratch>/audio/narration.wav"

# 2. Verify < 1.0s A/V delta before muxing (POSIX awk, zero Python dependency)
VID_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/output/cli-video.mp4")
AUD_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<scratch>/audio/narration.wav")
awk -v v="$VID_DUR" -v a="$AUD_DUR" 'BEGIN {
  d = (v > a ? v - a : a - v);
  if (d >= 1.0) { printf "FAIL: A/V delta %.3fs >= 1.0s\n", d > "/dev/stderr"; exit 1 }
  printf "PASS: A/V delta %.3fs\n", d
}'

# 3. Mux video losslessly (-c:v copy) with AAC narration, check streams, extract poster
ffmpeg -y -i "<scratch>/output/cli-video.mp4" -i "<scratch>/audio/narration.wav" \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 128k -movflags +faststart \
  "<scratch>/output/cli-narrated.mp4"
ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "<scratch>/output/cli-narrated.mp4"
ffmpeg -y -ss 2.0 -i "<scratch>/output/cli-narrated.mp4" -frames:v 1 "<scratch>/output/poster.png"
```

Open `<scratch>/output/cli-narrated.mp4` via `read_file` before review. Check for natural audio, crisp terminal text, and 1.0x pacing.
