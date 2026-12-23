---
name: cat-verse-design
description: >
  Visual design language, brand identity rules, and product/UI principles for
  Daniela Petruzalek's Cat-Verse plugins, MCP Apps, and properties. Covers the
  icon, full logo, and mascot system under Palette B, minimum required assets by
  product type, side-pane styling conventions, and the README webring. Activate
  when designing Cat-Verse brand assets, icons, UIs, copy, or repository branding.
license: Apache-2.0
metadata:
  category: design
  tags: "design-system, branding, icons, logo, mascot, svg, mcp-apps, ui, plugins, cat-verse"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.0"
  catalog: https://skills.danicat.dev
---

# Cat-Verse Visual Design Language

> [!IMPORTANT]
> **Personal brand reference (do not use as-is on third-party projects):**
> **Cat-Verse** refers strictly to Daniela Petruzalek's own properties: projects, plugins, and content authored by Daniela and published on `danicat.dev`, `github.com/danicat`, or her official social channels.
>
> You may fork this skill as a template and reuse the 4-zone MCP App layout, CSS token rules, wire envelope, and SVG sticker-halo filter (`Apache-2.0`). The `=^.^=` Cream cat stamp, the "Cat-Verse" name, and the `danicat.dev` webring are reserved for Daniela's properties. Agents working on third-party repositories must omit the `=^.^=` cat stamp and `danicat.dev` webring.

All Cat-Verse tools share one pastel, low-noise visual language so standalone names (`Catwalk`, `Chibiten`, `Dreams`, `Game Studio`, `Ghostwriter`, `GoDoctor`, `Paint Studio`, `Purrcast`, `Speedgrapher`, `Tabby`) read as one suite without forcing shared prefixes onto every product.

---

## 1. Brand Identity System (Icon, Logo, and Mascot)

Every Cat-Verse product shares one visual identity built on **Palette B**, **Warm Plum Ink (`#4A355E`)**, and the **Cream (`#FFFBF5`) vinyl sticker rim**. Three assets carry that identity from small toolbar icons to full launch pages:

| Asset | Role | Format and Target Size | Light and Dark Contrast Rules |
| :--- | :--- | :--- | :--- |
| **Plugin Icon** (`assets/logo.svg`) | Borderless die-cut mark for plugin lists, Zone 1 headers (`18` to `24px`), and Settings | Transparent SVG (`128×128`, `viewBox="0 0 128 128"`, safe area `10..118`) | Wrap artwork in the `#FFFBF5` sticker halo `<filter>` (`radius="4"`) so `#4A355E` outlines stand out on Dark UI (`#181A20` to `#282C36`) and vanish on Light UI |
| **Full Logo / Wordmark** (`assets/wordmark-light.svg`, `assets/wordmark-dark.svg` + PNG) | Pairs the product mark on the left with rounded display lettering for `README.md` headers, showcase pages, and social cards | Theme-paired transparent SVGs (`viewBox` ~`4:1` to `3:1`, e.g. `600×160`) plus PNG export (`>= 1200px` wide at `2×`) | `#4A355E` lettering on Light surfaces (`>= 4.5:1`); `#FFFBF5` lettering + sticker-rimmed mark on Dark surfaces (`>= 4.5:1`). Use `<picture>` with `prefers-color-scheme: dark` in `README.md` so dark lettering stays readable in GitHub Dark Mode |
| **Mascot** (`assets/mascot.png`) | Expressive full-character Cat-Verse cat holding or wearing the tool's signature Palette B prop for hero banners, launch posts, and showcase cards | Transparent PNG (`>= 1024×1024` master; optional `512×512` web export) with Palette B flat fills and `#4A355E` outlines | Transparent canvas with a crisp `#FFFBF5` outer die-cut sticker border (verified against both `#FFFFFF`/`#FFFBF5` Light and `#181A20`–`#282C36` Dark surfaces) so ink and props stay legible on any background |

* **Cohesion rule:** Draw the icon, full logo, and mascot with the same hand. Reuse the same primary Palette B accent color and prop silhouette across all three, use `#4A355E` ink (never `#000000`), and omit 4-point AI sparkles and muddy gradients.

### Minimum required assets by product type

Every **public release** ships a matching **icon, full logo, and mascot** before announcement or catalog listing:

| Product Type | Plugin Icon (`assets/logo.svg`) | Full Logo / Wordmark | Mascot (`assets/mascot.png`) | README Webring Footer |
| :--- | :--- | :--- | :--- | :--- |
| **Internal spike / prototype** | Optional | Optional | Optional | Not required |
| **CLI or standalone skill** | **Required** for public releases (optional if internal-only) | **Required** for public releases (optional if internal-only) | **Required** for public releases (optional if internal-only) | Required for public Cat-Verse repos |
| **Public MCP App / plugin release** | **Required** (`128×128` SVG, Palette B + white halo) | **Required** (Light + Dark SVGs + `>= 1200px` PNG) | **Required** (`>= 1024×1024` transparent PNG, Palette B + `#FFFBF5` rim) | **Required** (alphabetical loop) |

### Plugin Icon Standard (`assets/logo.svg`)

Every plugin ships a single `128×128` transparent SVG at `assets/logo.svg`, referenced by `"logo": "assets/logo.svg"` in `plugin.json`.

* **Canvas:** `viewBox="0 0 128 128"`, `width="128"`, `height="128"`, `fill="none"`, transparent background.
* **Silhouette:** Borderless die-cut pastel character or object. Do not wrap the artwork in a square or squircle tile, and do not add 4-point AI sparkles.
* **Safe area:** Keep main artwork inside `10..118` so the outer white sticker rim never clips at viewport edges.
* **Line work:** Rounded joins and caps (`stroke-linejoin="round"`, `stroke-linecap="round"`), `5.2px` outer ink stroke, `3.4px` to `4.4px` inner strokes, and flat crisp fills with no multi-stop gradients.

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

Dark plum outlines disappear into dark host menus. Wrap the entire icon `<g>` in this self-contained SVG `<filter>` so the cream rim stays invisible on light surfaces and lifts the icon cleanly off Dark UI:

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

When embedding the logo inline in multiple DOM spots (such as a Zone 1 header and Settings), give each instance a unique filter ID. Keep `overflow: visible` on the `<svg>` container so the halo never clips at `18px` to `24px`.

### Icon Subject and the `=^.^=` Cream Cat Stamp

Match the cat stamp to the icon subject while keeping every icon faithful to Palette B, `#4A355E` Warm Plum Ink, rounded strokes, and the `#FFFBF5` Dark UI sticker halo:

1. **Character icons (omit the corner stamp):** When an icon features a character, prefer cat features (such as `Chibiten`) and omit the corner stamp. Non-cat characters (such as `Ghostwriter`) omit the corner stamp as well when they follow every other Cat-Verse visual rule.
2. **Object icons (pair with the `=^.^=` Cream cat stamp):** Pair object-only icons with the `=^.^=` Cream cat stamp. Place the stamp in the top-left corner (`translate(9, 7) scale(0.9)`, shifting or scaling the object to `0.94`–`0.95` down-right) or merge it as a centerpiece inside the object.
3. **Stamp-free object or emblem icons:** You may omit the cat stamp on an object or emblem icon (such as `Dreams` or `Catwalk`). Keep every other Cat-Verse element intact: die-cut silhouette, Palette B flat fills, `#4A355E` ink, rounded strokes, and the `#FFFBF5` Dark UI halo.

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

Apply these product and UI principles across every Cat-Verse plugin, app, and tool:

1. **No surprises:** Avoid hidden side effects or automatic state transitions the user did not trigger. Validating credentials reports pass or fail status in place rather than closing the screen.
2. **One concept per control:** Keep one clear action per button, menu item, or dropdown option. Split any label joined by `and`, `&`, or `or`.
3. **Zero meta-commentary:** Keep architecture notes, spec tags, and parenthetical justifications out of labels, banners, tooltips, and toasts.
4. **No implementation leaks:** Focus on user outcomes, not internals. Keep storage engines, file modes, internal layer numbers, and wire mechanics out of UI copy unless the user must edit that value directly.
5. **Progressive disclosure:** Show what the user needs to decide or act on first. Move deeper details into a secondary view, drawer, or tab.
6. **Zero vanity metrics:** Cut any stat, badge, or counter from UI chrome that does not help the user decide or act.
7. **Fail fast with actionable errors:** Report the exact failure cause and recovery step instead of generic error text.
8. **Zero silent fallbacks:** Avoid compatibility shims, silent fallbacks, and hidden auto-magic paths. Add a fallback only when the user explicitly requests one.
9. **Intentional setup:** Never inherit ambiguous ambient state (such as billing a random cloud project) without explicit user choice, and show clearly what each toggle changes.
10. **Single-focus flows:** Prefer clean master-detail transitions over cramped side-by-side panes when side-by-side comparison is unnecessary.

---

## 3. Cat-Verse Side-Pane UI Styling

Cat-Verse MCP Apps follow `mcp-app-design` for 4-zone layout, opaque Light/Dark tokens, plain-text wire envelopes, Settings boundaries, and security, plus the principles in Section 2. Apply these Cat-Verse conventions on top:

* **Zone 1 header:** Pair the Cat-Verse icon with a bare active target name (`index.md`, `hero.psd`; Game Studio appends its Go package mount path). Keep metrics and dimensions out of the header.
* **Toolbar icons and tooltips:** Draw `24×24` (`1.75px` stroke) monochrome inline SVG icons with zero OS emojis. Render single-layer tooltips with keyboard shortcut `<kbd>` badges and `text-overflow: ellipsis` so labels never clip in narrow panes.
* **Lazy App AI onboarding:** Open directly into a usable workspace with zero launch wall. Open the centered 2-tab **Configure App AI** screen lazily only when the user invokes an **App AI** action without credentials:
  * **Tab 1 (Gemini Enterprise / ADC):** `Save`, `Test`, and `Continue`.
  * **Tab 2 (API Key):** Exact `${PLUGIN_DATA}/.env` path, `Copy path`, 2-line snippet, `Refresh`, and `Continue`.
  * Never auto-close before **Continue**, and expose **Settings (`⌘,`) -> App AI Authentication -> Configure App AI** so users can change credentials anytime.
  * Use **App AI** and **Host AI** labels (never `"Local AI"` or `"Local Fix"`). Omit separate setup skills or setup chips, keep a 1-line rule in `rules/AGENTS.md` pointing users to **Configure App AI** or **Settings**, and keep `<plugin> setup auth` for terminal use.

---

## 4. Repository Layout and README Webring

### Repo-root `plugin.json` layout
Keep `plugin.json` at the repository root (alongside `mcp_config.json`, `assets/logo.svg`, `rules/`, `skills/`, and `bin/` when used) so `agy plugin install https://github.com/danicat/<repo>` installs directly from the repo root.

### Alphabetical README webring loop
Every public Cat-Verse repository appends one centered GeoCities-style webring footer at the very bottom of `README.md` (below License) linking its previous neighbor, `https://danicat.dev`, and its next neighbor in the alphabetical loop:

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
