---
name: cat-verse-design
description: >
  Visual design language, brand identity rules, Design Evolution Ladder, and
  ecosystem synergy patterns for Daniela Petruzalek's Cat-Verse plugins, MCP
  Apps, and properties. Covers Palette B icons, wordmarks, and mascots,
  Cat-Verse UI styling layered on mcp-app-design, feature-flagged mini-apps,
  and the README webring. Use when designing Cat-Verse brand assets, icons,
  UIs, or repo branding.
license: Apache-2.0
metadata:
  category: design
  tags: "design-system, branding, icons, mascot, svg, mcp-apps"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.6.0"
  catalog: https://skills.danicat.dev
---

# Cat-Verse Visual Design Language

> [!IMPORTANT]
> **Personal brand guide (do not copy onto third-party repos):**
> **Cat-Verse** covers only Daniela Petruzalek's own tools, plugins, and sites on `danicat.dev`, `github.com/danicat`, and her official channels.
>
> You may fork this skill as a template and reuse the layout rules, CSS tokens, wire envelopes, and SVG sticker-halo filter (`Apache-2.0`). The `=^.^=` Cream cat stamp, the "Cat-Verse" name, and the `danicat.dev` webring belong strictly to Daniela's properties. Omit the cat stamp and webring on third-party repos.

Cat-Verse tools share one pastel, low-noise visual language. Standalone names (`Catwalk`, `Chibiten`, `Dreams`, `Game Studio`, `Ghostwriter`, `GoDoctor`, `Paint Studio`, `Purrcast`, `Speedgrapher`, `Tabby`) read as one family without forcing shared prefixes onto every tool.

---

## 1. Brand Identity System (Icon, Logo, and Mascot)

Every Cat-Verse product shares **Palette B**, **Warm Plum Ink (`#4A355E`)**, and the **Cream (`#FFFBF5`) vinyl sticker rim**. Three assets carry that identity from toolbar icons to launch pages:

| Asset | Role | Format and Target Size | Light and Dark Contrast Rules |
| :--- | :--- | :--- | :--- |
| **Plugin Icon** (`assets/logo.svg`) | Borderless die-cut mark for plugin lists, document-scoped side-panel Zone 1 headers (`18` to `24px`), and Settings | Transparent SVG (`128x128`, `viewBox="0 0 128 128"`, safe area `10..118`) | Wrap artwork in the `#FFFBF5` sticker halo `<filter>` (`radius="4"`) so `#4A355E` lines lift off Dark UI (`#181A20` to `#282C36`) and vanish on Light UI |
| **Full Logo / Wordmark** (`assets/wordmark-light.svg`, `assets/wordmark-dark.svg` + PNG) | Pairs the mark on the left with rounded lettering for Global app and non-document side-panel Zone 1 headers, `README.md` headers, web pages, and social cards | Theme-paired transparent SVGs (`viewBox` `4:1` to `3:1`, e.g. `600x160`) plus PNG (`>= 1200px` wide at `2x`) | `#4A355E` text on Light (`>= 4.5:1`); `#FFFBF5` text + sticker-rimmed mark on Dark (`>= 4.5:1`). Use `<picture>` with `prefers-color-scheme: dark` in `README.md` |
| **Mascot** (`assets/mascot.svg` + PNG export) | Full-character Cat-Verse cat holding or wearing the tool's Palette B prop for hero art and showcase cards | Pure-vector SVG master (`assets/mascot.svg`) with Palette B flat fills and `#4A355E` lines; export `>= 1024x1024` transparent PNG (`assets/mascot.png`) straight from the SVG | Crisp `#FFFBF5` outer die-cut border verified at 400% zoom on pure black (`#000000`) and pure white (`#FFFFFF`) |

* **Cohesion rule:** Draw the icon, full logo, and mascot in one matching hand as pure-vector SVGs. Reuse the same primary Palette B color and prop across all three, use `#4A355E` ink (never `#000000`), and skip 4-point AI sparkles and muddy gradients.

### Minimum required assets by product type

Every **public release** ships a matching **icon, full logo, and mascot** before launch or catalog listing:

| Product Type | Plugin Icon (`assets/logo.svg`) | Full Logo / Wordmark | Mascot (`assets/mascot.svg` + PNG) | README Webring Footer |
| :--- | :--- | :--- | :--- | :--- |
| **Internal spike / prototype** | Optional | Optional | Optional | Not required |
| **CLI or standalone skill** | **Required** for public release | **Required** for public release | **Required** for public release | Required for public Cat-Verse repos |
| **Public MCP App / plugin** | **Required** (`128x128` SVG, Palette B + white halo) | **Required** (Light + Dark SVGs + `>= 1200px` PNG) | **Required** (pure-vector SVG master + `>= 1024x1024` PNG export with `#FFFBF5` rim) | **Required** (alphabetical loop) |

### Plugin Icon Standard (`assets/logo.svg`)

Ship one `128x128` transparent SVG at `assets/logo.svg` and reference `"logo": "assets/logo.svg"` in `plugin.json`.

* **Canvas:** `viewBox="0 0 128 128"`, `width="128"`, `height="128"`, `fill="none"`, transparent background.
* **Silhouette:** Borderless die-cut pastel character or object. Skip square tiles, squircles, and 4-point AI sparkles.
* **Safe area:** Keep main artwork inside `10..118` so the outer cream rim never clips at edges.
* **Line work:** Rounded joins and caps (`stroke-linejoin="round"`, `stroke-linecap="round"`), `5.2px` outer ink stroke, `3.4px` to `4.4px` inner strokes, and flat fills with zero multi-stop gradients.

### Shared Pastel Palette (Palette B)

| Role | Hex | Usage |
| :--- | :--- | :--- |
| **Warm Plum Ink** | `#4A355E` | All outer and inner outlines (never `#000000`) |
| **Cream** | `#FFFBF5` | Paper, palettes, clouds, faces, and the Dark UI sticker rim |
| **Pistachio** | `#86EFAC` | Notebook spines, cartridges, accents, medical cross |
| **Strawberry** | `#FDA4AF` | Inner cat ears, cat nose, brush tips, action buttons, hearts |
| **Apricot** | `#FDBA74` | Brush handles, D-pads, connector pins, highlight bars |
| **Lemon** | `#FEF08A` | Halos, golden rings, pen collars, sunny accents |
| **Periwinkle** | `#C7D2FE` | Controllers, chip bodies, pens, soft sky fills |

### Dark UI White Vinyl Sticker Rim (Required)

Dark plum lines fade into dark menus. Wrap the icon `<g>` in this SVG `<filter>`. The cream rim stays invisible on light surfaces and lifts the mark cleanly off Dark UI:

```xml
<defs>
  <filter id="<plugin-prefix>-sticker-halo" x="-15%" y="-15%" width="130%" height="130%">
    <feMorphology in="SourceAlpha" operator="dilate" radius="4" result="expanded"/>
    <feFlood flood-color="#FFFBF5" result="haloColor"/>
    <feComposite in="haloColor" in2="expanded" operator="in" result="whiteRim"/>
    <feMerge>
      <feMergeNode in="whiteRim"/>
      <feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
</defs>
```

When embedding the logo inline in more than one DOM spot (such as Zone 1 and Settings), give each copy a unique filter ID. Keep `overflow: visible` on the `<svg>` tag so the halo never clips at `18px` to `24px`.

### Pure-Vector SVG Authoring and 400% Edge Inspection

Author all flat-cel Cat-Verse icons, wordmarks, and mascots as pure-vector SVGs (`assets/logo.svg`, `assets/wordmark-light.svg`, `assets/wordmark-dark.svg`, and `assets/mascot.svg`).

* **No chroma-keyed raster masters:** Never key a flat-cel mascot or mark out of a solid raster background. Chroma-keying leaves colored edge fringes and rough pixels along dark `#4A355E` curves.
* **Export PNGs from vector masters:** Render required raster deliverables (`>= 1200px` wide wordmarks and `>= 1024x1024` mascots) directly from the SVG source with clean alpha transparency.
* **Mandatory 400% edge check before review:** Composite every icon, wordmark, and mascot over both **pure black (`#000000`)** and **pure white (`#FFFFFF`)** backgrounds and inspect the silhouette at **400% zoom**. Verify zero colored fringe pixels, zero stray alpha dust, zero halo clipping, and clean rounded `#4A355E` joins before sending any brand asset to review.

### Icon Subject and the `=^.^=` Cream Cat Stamp

Match the cat stamp to the icon subject. Keep Palette B, `#4A355E` ink, rounded strokes, and the `#FFFBF5` halo on every icon:

1. **Character icons (omit the corner stamp):** Prefer cat features for character icons (such as `Chibiten`) and omit the corner stamp. Non-cat characters (such as `Ghostwriter`) omit the corner stamp too when they follow all other Cat-Verse visual rules.
2. **Object icons (pair with the `=^.^=` Cream cat stamp):** Pair object-only icons with the `=^.^=` Cream cat stamp. Place it in the top-left corner (`translate(9, 7) scale(0.9)`, shifting the object `0.94` to `0.95` down-right) or weave it into the object center.
3. **Stamp-free object or emblem icons:** You may omit the cat stamp on an object or emblem icon (such as `Dreams` or `Catwalk`). Keep the die-cut shape, Palette B fills, `#4A355E` ink, rounded strokes, and `#FFFBF5` halo intact.

```xml
<!-- Cat-Verse =^.^= Cream Cat Stamp (top-left placement reference) -->
<g transform="translate(9, 7) scale(0.9)">
  <path d="M6 19 L3 3 L17 11 C21 10 27 10 31 11 L45 3 L42 19 C45 22 46 26 46 30 C46 39 37 45 24 45 C11 45 2 39 2 30 C2 26 3 22 6 19 Z" fill="#FFFBF5" stroke="#4A355E" stroke-width="4.4" stroke-linejoin="round"/>
  <path d="M9 16 L8 9 L15 13 Z" fill="#FDA4AF"/>
  <path d="M39 16 L40 9 L33 13 Z" fill="#FDA4AF"/>
  <path d="M12.5 29 L16.5 24 L20.5 29" stroke="#4A355E" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M27.5 29 L31.5 24 L35.5 29" stroke="#4A355E" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="24" cy="32.5" r="2.3" fill="#FDA4AF"/>
  <line x1="-2" y1="27" x2="6" y2="28" stroke="#4A355E" stroke-width="2.9" stroke-linecap="round"/>
  <line x1="-2" y1="33" x2="6" y2="33" stroke="#4A355E" stroke-width="2.9" stroke-linecap="round"/>
  <line x1="42" y1="28" x2="50" y2="27" stroke="#4A355E" stroke-width="2.9" stroke-linecap="round"/>
  <line x1="42" y1="33" x2="50" y2="33" stroke="#4A355E" stroke-width="2.9" stroke-linecap="round"/>
</g>
```

---

## 2. Design Principles

Apply these principles across every Cat-Verse plugin, app, and tool:

1. **No surprises:** Avoid hidden side effects or silent state changes. Credential tests report pass or fail in place and never auto-close before **Continue**.
2. **One concept per control:** Keep one clear action per button, card, or menu item. Split any label joined by `and`, `&`, or `or`.
3. **Zero meta-commentary:** Keep spec notes, layer tags, and self-justifications out of labels, banners, tooltips, and toasts.
4. **No plumbing leaks:** Talk about user outcomes, not internals. Keep storage engines, file modes, internal IDs, and wire details out of UI copy unless the user edits that value directly.
5. **Progressive disclosure:** Show what the user needs to decide or act on first. Put deeper controls in a drawer, secondary view, or tab.
6. **Zero vanity metrics:** Cut any badge, counter, or stat from chrome that does not guide a decision.
7. **Actionable errors with explicit tones:** State what failed, why, and the next step. Pass explicit severity tones (`info`, `success`, `warning`, `danger`) instead of guessing from text.
8. **Zero silent fallbacks:** Avoid hidden shims or silent mock paths. Add a fallback only when the user asks for one.
9. **Intentional setup:** Never inherit ambiguous ambient state (like billing a random cloud project) without explicit choice. State clearly what each toggle changes.
10. **Single-focus flows:** Prefer clean master-detail transitions over cramped side-by-side panes when direct comparison is unnecessary.
11. **Bounded selectors:** Reserve native `<select>` dropdowns strictly for small, closed sets of 5 or fewer fixed options (such as Theme or Stage Mode). Any list that can grow without bound (repositories, workspaces, tags, workflows, columns, or models) must use a typeable filter combobox with a bounded scrollable menu instead of a native `<select>`.

---

## 3. Cat-Verse MCP App UI Styling

Every Cat-Verse MCP App (Global and Side panel) uses **`mcp-app-design`** as the single source of truth for app UX: zero-wall `{}` launches, lazy **Configure App AI** setup, 100% UI-to-AI tool parity, live state sync, **`System | Light | Dark`** theme override isolation, Settings tiers (Single-Tier General for Global apps; Two-Tier General + Workspace for Side panels with one save model), error copy, and security.

Layer these Cat-Verse visual choices on top without overriding any `mcp-app-design` UX rule:

* **Zero launch walls and exact labels:** Open usable right away on `{}`. Prompt **Configure App AI** lazily only when an **App AI** action runs without keys (or via Settings `⌘,`). Use exact labels (**App AI**, **Host AI**, **Configure App AI**, **System**); never write `"Local AI"`, `"Local Fix"`, `"coding agent"`, `"Configure AI support"`, `"Host"`, or `"Follow Host"`.
* **Header identity (Zone 1):** Avoid repeating `[logo.svg] <App Name>` inside Zone 1 when the host tab bar already renders the plugin icon and app name directly above it.
  * **Global apps and non-document side panels** (such as companion panes with no active file target): Display the app's bespoke wordmark (`wordmark.png`, roughly `32px` to `36px` tall, `2x` to `4x` HiDPI asset) in Zone 1 instead of repeating the icon and app name.
  * **Document-scoped side panels:** Pair `assets/logo.svg` with the bare active target name (`index.md`, `hero.psd`, or `Untitled`; Game Studio appends its Go package path), never repeating the plugin name. Keep metrics, dimensions, worktree tags, and duplicate workspace pills out of the header.
* **Palette B accents on dark neutrals:** Pair Palette B accents with `--ui-on-accent` text over `#181A20` to `#282C36` dark neutral surfaces. Verify `>= 4.5:1` text and `>= 3:1` UI contrast in both **System** mode and explicit **Light** / **Dark** overrides (stripping host inline CSS variables and `ctx.styles.css` on overrides).
* **Icons and Shadow-DOM tooltips:** Draw `24x24` (`1.75px` stroke) monochrome inline SVG icons with zero OS emojis. Render opaque Shadow-DOM tooltips with keyboard shortcut `<kbd>` badges and `text-overflow: ellipsis` (never native `title="..."` attributes).

---

## 4. Design Evolution Ladder and Ecosystem Synergies

### Three-stage Design Evolution Ladder

New UI and MCP App patterns graduate through three stages so real usage drives standards:

| Stage | Location | Graduation rule |
| :--- | :--- | :--- |
| **1. Ad-hoc experiment** | One or two real apps | Prove the idea on live work first with zero premature abstraction. |
| **2. Cat-Verse standard** | `cat-verse-design` | Generalize across Cat-Verse and state **when to use it** and **when not to use it**. |
| **3. Universal standard** | `mcp-app-design` | Once proven across Cat-Verse and useful beyond this ecosystem, promote brand-agnostic mechanics to `mcp-app-design`. |

### Standalone first, synergistic together

Every Cat-Verse plugin ships **100% standalone** with zero hard dependencies on sibling plugins. Never require an experimental plugin (such as Cat-Verse Canvas) to unlock core features.

* **Feature-flagged inline mini-apps (default: enabled):** Gate built-in inline mini-apps and overlapping surfaces behind a Settings toggle (**default: enabled**). Standalone users get the full flow out of the box. Users running a specialized sibling hub (such as a future stable **Cat-Verse Canvas**) can turn the toggle off. The server then dynamically unregisters the gated tool(s) and emits `tools/list_changed`, preventing tool collisions with zero restart.
* **Cross-app synergies (plain files and standard MCP handoffs):**
  * **Writing and social:** `Ghostwriter` -> `Speedgrapher` -> `Purrcast` over plain Markdown files on disk.
  * **Visual proof and tasks:** `Game Studio` and `Paint Studio` export PNG or MP4 proof attached to `Tabby` cards via local file paths.
  * **Shared memory:** `Dreams` writes lessons to `~/.agents/dreams/` read by any session.
  * **Board planning and hubs:** `Tabby` ships its Settings-gated inline planner (`tabby_plan`) for standalone triage and yields cleanly when disabled in favor of `Cat-Verse Canvas`.

### When to use inline mini-apps vs. full panels vs. Canvas

| Surface | When to use | When not to use |
| :--- | :--- | :--- |
| **Built-in inline mini-app** | One-turn chat decisions (short triage checklist, approval, compact preview) where staying in chat beats opening a panel. | Multi-step editing, inner scrolling, drawing, or mirroring a full panel's CRUD UI. |
| **Full Global or Side panel** | Continuous editing, multi-view browsing, file switching, live previews, or background jobs. | Quick one-turn confirmations that fit a compact chat card. |
| **Cat-Verse Canvas (optional hub)** | When the user opts into one unified A2UI surface across plugins and turns off overlapping mini-apps in Settings. | As a required runtime dependency for any standalone plugin. |

---

## 5. Repository Layout and README Webring

### Repo-root `plugin.json` layout
Keep `plugin.json` at the repo root beside `mcp_config.json`, `assets/logo.svg`, `rules/`, `skills/`, and `bin/`. That lets `agy plugin install https://github.com/danicat/<repo>` install straight from the root.

### Alphabetical README webring loop
Append one centered webring footer at the very bottom of every public Cat-Verse `README.md` (below License). Link the previous neighbor, `https://danicat.dev`, and the next neighbor in alphabetical order:

`Catwalk -> Chibiten -> Dreams -> Game Studio -> Ghostwriter -> GoDoctor -> Paint Studio -> Purrcast -> Speedgrapher -> Tabby -> Catwalk`

```markdown
---

<p align="center">
  <a href="https://github.com/danicat/<prev-repo>">← <Prev Name></a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="https://danicat.dev">=^.^= Cat-Verse Plugins</a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="https://github.com/danicat/<next-repo>"><Next Name> →</a>
</p>
```
