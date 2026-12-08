---
name: ui-design-craft
description: >-
  Use when building or refining web UI chrome and components: tables, badges, status, focus, colour tokens, dark mode, theme toggle, CSS and font delivery. Gives the author's choices where they differ from framework defaults and AI-default "warm editorial" looks.
---

# UI design craft

Chrome that is calm, spacious, identical across pages, with meaning never carried by colour alone. Prevents framework defaults, cream-and-terracotta clichés, page drift.

## Status

- Status = shape-distinct glyph + colour + word: `✓ Healthy / ▲ Degraded / ⊗ Down`. Must survive greyscale. Never icon-only.
- Glyphs: check, triangle, circle-x, info only.
- Bare dot only for presence (online, unread).
- Red/amber/green for operational status only. Ordinal scales use a shape meter or weight. At most 3-4 status colours per screen.

## Tokens

- Colour: Radix 12-step scale. 1-2 app bg; 3/4/5 component bg rest/hover/selected; 6/7/8 border; 9 the one pure accent; 10 its hover; 11/12 text. One alpha variant per step. Text on filled accent = computed contrast, never hardcoded white.
- Hairlines: translucent ink, `rgba(0,0,0,.08)` light, `rgba(255,255,255,.08)` dark.
- Space 4/8/12/16/24/32/40/48/64. Radius 6 inputs and buttons, 8 cards, pill badges. No 3px.
- Motion 150/200/300ms, one easing.
- Focus: `box-shadow: 0 0 0 2px var(--bg), 0 0 0 4px var(--accent)`. Accent on bg >= 3:1.
- Type: mono or sans for chrome, labels, data; serif only per Editorial. Never Georgia or Times as body. UI scale separate from, and tighter than, reading scale.

## Components

- Depth: hairline border + one soft low-opacity shadow. Card = one `box-shadow` (1px edge layer + soft layers), not border + shadow.
- Badge: default `soft` (accent A3 bg, A11 text). Transparent hairline pill for editorial tags. `solid` (step 9) for one urgent flag only.
- Table: ~44px rows (compact 32), 12px cell padding, hairline dividers, no zebra, right-aligned `tabular-nums`, ~10% alpha hover wash, sticky header.
- Loading: 1s two-step alpha pulse, no shimmer. Empty: one sentence + whitespace, no illustration.

## Dark mode

- Mute the accent, not the greys. Near-black keeps a hint of hue. Never `#000` or `#fff` for reading surfaces.
- Raised surfaces step lighter. No shadow elevation.

## Editorial

- Full-width hairlines over a ~60-68ch prose column.
- Accent only on hovered links, a live signal, one word. Never on rules.
- Cool paper, rare warm accent. Editorial pages only: serif headlines, mono metadata, drop caps and pull-quotes (long prose only). Apps and dashboards get none.
- `text-wrap: pretty` body, `balance` headlines. Link underline draws via `background-size`.

## Multi-page chrome

- Only for a site where 3 or more pages share chrome: diff `getComputedStyle` of shared elements across pages, in the repo's existing test tooling (e.g. Playwright), not a new script. Report diverging properties only. Skip inherited font props on textless containers. Tag a deliberate exception; an untagged divergence is drift to fix.
- The diff misses `gap`, `line-height`, glyph `font-family`, cluster spacing. Screenshot after structural edits.
- Chrome containers: `line-height: normal`. The tallest control sets bar height.
- Theme toggle: System -> Light -> Dark -> System, default System, live-follows `matchMedia` change. Store in `localStorage`, not a cookie. Sync inline `<head>` script sets the theme attribute before first paint. Button shows glyph + word + stateful `aria-label` ("Theme: System, activate for Light").
- Lighthouse: inline critical CSS per page. One tokens file at source, composed per page at render. Fonts at a content-hashed path, `immutable` cache. No base64 fonts.
- Fragment page that must open standalone: wrap in a full document with charset, viewport, `body{margin:0}`.
- Stripe focus CSS and Dashboard metrics are not public; "Stripe values" are folklore. Linear and Raycast values are scraped. Confirm layout numbers in vendor docs or devtools.

Done when every status survives greyscale, the cross-page style diff is empty or tagged, and every number comes from this skill, the repo's tokens, vendor docs or devtools.
