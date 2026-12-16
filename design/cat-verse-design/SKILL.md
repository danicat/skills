---
name: cat-verse-design
description: >
  Visual design language for Daniela Petruzalek's Cat-Verse plugins, MCP Apps,
  and properties. Covers the pastel sticker plugin icon system with the =^.^=
  Cream top-left family stamp, side-pane visual styling deltas, and the
  GeoCities-style README webring. Activate when designing Cat-Verse icons,
  plugin UI chrome, or repository branding.
license: Apache-2.0
metadata:
  category: design
  tags: "design-system, icons, svg, mcp-apps, ui, plugins, cat-verse"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.0"
  catalog: https://skills.danicat.dev
---

# Cat-Verse Visual Design Language

> [!IMPORTANT]
> **Personal brand reference (do not use as-is on third-party projects):**
> **Cat-Verse** refers strictly to Daniela Petruzalek's own properties: projects, plugins, and content authored by Daniela and published on `danicat.dev`, `github.com/danicat`, or her official social channels.
>
> You are welcome to fork this skill as a template and reuse the 4-zone MCP App layout, CSS token rules, wire envelope, and SVG sticker-halo filter (`Apache-2.0`). The `=^.^=` Cream cat stamp, the "Cat-Verse" name, and the `danicat.dev` webring are reserved for Daniela's properties. Agents reading this skill on third-party repositories must omit the `=^.^=` cat stamp and `danicat.dev` webring.

All plugins and tools in the Cat-Verse family share one joyful, pastel, low-noise visual language so standalone names (`Speedgrapher`, `Paint Studio`, `Game Studio`, `Chibiten`, `GoDoctor`) read as one cohesive suite without forcing prefixes or `"Studio"` onto every tool.

---

## 1. Plugin Icon Standard (`assets/logo.svg`)

Every plugin ships a single `128×128` transparent SVG at `assets/logo.svg` referenced by `"logo": "assets/logo.svg"` in `plugin.json`.

### Core geometry and mood
- **Canvas:** `viewBox="0 0 128 128"`, `width="128"`, `height="128"`, `fill="none"`, transparent background.
- **Silhouette:** Borderless die-cut pastel object (no square/squircle container tile, no 4-point AI sparkle).
- **Safe area:** Keep main artwork inside `10..118` so the outer white sticker rim never clips at viewport edges.
- **Line work:** Rounded joins and caps (`stroke-linejoin="round"`, `stroke-linecap="round"`), `5.2px` outer ink stroke, `3.4px` to `4.4px` inner strokes, flat crisp fills (no muddy multi-stop gradients).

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
Dark plum outlines blend into dark host menus. Wrap the entire icon `<g>` in this self-contained SVG `<filter>` so the white rim stays invisible on white surfaces and lifts the icon cleanly off Dark UI:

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

When embedding the logo inline in multiple DOM locations (such as a Zone 1 header and a Settings dialog), scope each instance with a unique filter ID and keep `overflow: visible` on the `<svg>` container so the halo never clips at `18px` to `24px`.

### The `=^.^=` Cream Top-Left Family Stamp (Required)
Every Cat-Verse plugin stamps the exact same `=^.^=` Cream cat head in the top-left corner (`translate(9, 7) scale(0.9)`). Shift or gently scale (`0.94` to `0.95`) the underlying object down-right so the cat perches on the top-left edge with harmonic overlap without hiding critical details.

*Mascot exception (`Chibiten`):* When the `=^.^=` Cream Cat itself **is** the entire hero icon, omit the redundant top-left corner stamp.

```xml
<!-- Cat-Verse =^.^= Cream Top-Left Family Stamp -->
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

## 2. Cat-Verse Side-Pane UI Styling

Cat-Verse MCP Apps follow the brand-neutral `mcp-app-design` skill for 4-zone layout, opaque Light/Dark tokens, plain-text wire envelopes, Settings boundaries, and security. Apply these Cat-Verse visual conventions on top:

- **Zone 1 header**: Pair the Cat-Verse sticker logo with a bare active target pill (`index.md`, `hero.psd`; only Game Studio appends its Go package mount path). Keep redundant metrics and dimensions out of the header.
- **Toolbar icons & tooltips**: Use `24×24` (`1.75px` stroke) monochrome inline SVG icons with zero OS emojis, and show crisp single-layer tooltips with keyboard shortcut `<kbd>` badges and `text-overflow: ellipsis` so labels never clip in narrow panes.

### Absolute UI copy and signal rule
1. **No meta-commentary in user-facing UI**: Never leak design-spec terms or internal rationale (such as `Layer 1`, `Read-Only`, `mode 0600`, or `never stored through this UI`) into labels, banners, tooltips, or toasts. State only what the user needs to see or do.
2. **No implementation detail leaks in the UI**: Never volunteer internal file modes, backend plumbing, or protocol mechanics to the user.
3. **Zero vanity metrics**: Every UI element must give the user useful, actionable information. Cut any stat, badge, or label that does not help the user decide or act.

---

## 3. Cat-Verse README Webring

Every Cat-Verse repository appends a single centered GeoCities-style webring footer at the very bottom of `README.md` (below License) linking its previous neighbor, `https://danicat.dev`, and its next neighbor:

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
