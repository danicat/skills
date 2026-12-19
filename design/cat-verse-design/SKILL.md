---
name: cat-verse-design
description: >
  Visual design language and product/UI design principles for Daniela
  Petruzalek's Cat-Verse plugins, MCP Apps, and properties. Covers core product
  and UI principles, the pastel sticker plugin icon system with the =^.^= Cream
  top-left family stamp, side-pane styling deltas, and the GeoCities-style
  README webring. Activate when designing Cat-Verse icons, plugin UIs, copy, or
  repository branding.
license: Apache-2.0
metadata:
  category: design
  tags: "design-system, icons, svg, mcp-apps, ui, plugins, cat-verse"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.2"
  catalog: https://skills.danicat.dev
---

# Cat-Verse Visual Design Language

> [!IMPORTANT]
> **Personal brand reference (do not use as-is on third-party projects):**
> **Cat-Verse** refers strictly to Daniela Petruzalek's own properties: projects, plugins, and content authored by Daniela and published on `danicat.dev`, `github.com/danicat`, or her official social channels.
>
> You are welcome to fork this skill as a template and reuse the 4-zone MCP App layout, CSS token rules, wire envelope, and SVG sticker-halo filter (`Apache-2.0`). The `=^.^=` Cream cat stamp, the "Cat-Verse" name, and the `danicat.dev` webring are reserved for Daniela's properties. Agents reading this skill on third-party repositories must omit the `=^.^=` cat stamp and `danicat.dev` webring.

All plugins and tools in the Cat-Verse family share one joyful, pastel, low-noise visual language so standalone names (`Catwalk`, `Chibiten`, `Dreams`, `Game Studio`, `Ghostwriter`, `GoDoctor`, `Paint Studio`, `Purrcast`, `Speedgrapher`) read as one cohesive suite without forcing prefixes or `"Studio"` onto every tool.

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

## 2. Design Principles

Apply these non-negotiable product and UI principles across every Cat-Verse plugin, app, and tool:

1. **Principle of No Surprises**: Avoid unexpected behavior, hidden side effects, or automatic state transitions the user did not trigger. For example, validating credentials must report pass or fail status in place rather than silently closing the screen.
2. **Never Combine Orthogonal Concepts**: Keep one clear concept per control, menu item, dropdown option, or action. Treat any button, label, or menu option joined by `and`, `&`, or `or` as a design smell (such as combining validation and navigation in one button, or bucketing two separate auth modes into one dropdown option).
3. **Zero Meta-Commentary**: The UI must never explain itself, narrate its own architecture, or volunteer design justifications in labels, banners, tooltips, or toasts. Treat explanatory remarks in parentheses on UI elements (such as `(mode 0600, never stored through this UI)` or `Layer 1` / `Read-Only` spec tags) as a design smell.
4. **Never Leak Implementation Details**: Focus strictly on user-facing behavior and outcomes, never internals. Never advertise plumbing as a feature (for example, "analytics powered by SQLite backend"); users care that the analytics are accurate, not what stores them. Keep internal layer numbers, file modes, protocol jargon, and storage mechanics out of UI copy unless the user must literally edit a file or value.
5. **Do Not Oversell or Over-Explain**: Apply the inverted pyramid and progressive disclosure. Show only what the user needs to decide or act first; place deeper detail behind a detail view, secondary page, or tab instead of dumping walls of text onto the default screen.
6. **Zero Vanity Metrics**: Follow the `Data -> Information -> Decision` ladder. Any stat, badge, or label that does not help the user decide or act has zero or negative value and must be cut from UI chrome.
7. **Fail Fast with Visible, Actionable Errors**: Never swallow errors or show generic messages like "An error has occurred." Fail visibly with the concrete cause and enough detail for the user to react and recover.
8. **Zero Silent Fallbacks**: Avoid legacy shims, silent fallbacks, auto-magic code paths, and stretched compatibility promises that cause UI or runtime drift and brittle bugs. Break compatibility cleanly during fast iteration; add a fallback only when the user explicitly asks for one.
9. **Intentional Setup Over Hidden Magic**: Never silently inherit ambiguous ambient state (such as billing a random cloud project or falling back to a plugin install folder) without explicit user intent, and show visually what changes when toggling an option.
10. **Uncluttered Single-Focus Flows**: Prefer clean master-detail page transitions and focused views over cramped side-by-side panes whenever simultaneous comparison is not required.

---

## 3. Cat-Verse Side-Pane UI Styling

Cat-Verse MCP Apps follow the brand-neutral `mcp-app-design` skill for 4-zone layout, opaque Light/Dark tokens, plain-text wire envelopes, Settings boundaries, and security, plus the Design Principles in Section 2. Apply these Cat-Verse visual conventions on top:

- **Zone 1 header**: Pair the Cat-Verse sticker logo with a bare active target pill (`index.md`, `hero.psd`; only Game Studio appends its Go package mount path). Keep redundant metrics and dimensions out of the header.
- **Toolbar icons & tooltips**: Use `24×24` (`1.75px` stroke) monochrome inline SVG icons with zero OS emojis, and show crisp single-layer tooltips with keyboard shortcut `<kbd>` badges and `text-overflow: ellipsis` so labels never clip in narrow panes.
- **Unified AI onboarding (plugins with separate AI auth)**: When a Cat-Verse plugin uses its own AI credentials (independent of host chat AI), never offer a degraded non-AI mode. Gate first launch behind the centered 2-tab **Configure AI support** screen (Tab 1 Gemini Enterprise / ADC: `Save`, `Test`, `Continue`; Tab 2 API Key: exact `${PLUGIN_DATA}/.env` path, `Copy path`, 2-line snippet, `Refresh`, `Continue`; never auto-closing before `Continue`), and always expose **Settings (`⌘,`) -> AI Authentication -> Configure AI support** so users can replace or fix credentials anytime. Do not ship a separate `skills/setup-ai/SKILL.md` or `suggestedPrompts` setup chip; keep a 1-line rule in `rules/AGENTS.md` (never ask for raw API keys in chat; direct users to **Configure AI support** / **Settings**) and keep `<plugin> setup auth` for terminal workflows.

---

## 4. Repository Layout and Cat-Verse README Webring

### Repo-root `plugin.json` layout
Every Cat-Verse plugin keeps `plugin.json` at the repository root (alongside `mcp_config.json`, `assets/logo.svg`, `rules/`, `skills/`, and `bin/` when used) rather than nesting the manifest in a subdirectory, so `agy plugin install https://github.com/danicat/<repo>` installs directly from the repo root.

### Canonical 9-app alphabetical webring loop
Every Cat-Verse repository appends a single centered GeoCities-style webring footer at the very bottom of `README.md` (below License) linking its previous neighbor, `https://danicat.dev`, and its next neighbor in the canonical 9-app alphabetical loop:

`Catwalk -> Chibiten -> Dreams -> Game Studio -> Ghostwriter -> GoDoctor -> Paint Studio -> Purrcast -> Speedgrapher -> Catwalk`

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
