# UI and UX

## Inspect

Hierarchy, type scale, spacing rhythm, density, colour roles, navigation, focus order, touch, and the loading, empty, error and success states. In an existing project, find its tokens, components and breakpoints first, and reuse them. Follow the page's own links and imports to the stylesheet it really loads (a file with a likely name may be unused), and search it for values that bypass the tokens, such as a fixed `#fff`.

**A screenshot:** open it and work out its scale first. A phone capture 1170 px wide is usually 390 CSS px at 3x, so divide before quoting sizes. Zoom into a crop when text is small. Tie each finding to a place ("the row under the heading"), quote the real copy, and measure contrast from sampled pixels when it matters. State what a picture cannot show: behaviour, focus order, exact fonts, other widths.

## Translate

| They say | Usually means | Say it as |
| --- | --- | --- |
| Premium, polished | Restraint and consistency | Fewer type sizes on a modular scale, spacing on a 4 or 8 px grid, one accent colour, one shadow and radius system, 150-250 ms ease-out transitions |
| Cramped, cluttered | Weak grouping, not only too little space | More space between groups than within them (proximity), 45-75 character lines, secondary actions moved behind progressive disclosure |
| Trustworthy | Fewer surprises | Plain labels, visible requirements, inline validation on blur, why data is needed, no layout shift |
| Modern | Often dated spacing and borders | Name the specific changes. "Modern" is not a requirement |
| Slow, laggy | Three different faults | Slow load (LCP), late response to input (INP), or no feedback while waiting (skeleton, optimistic update) |
| Scrolling is not smooth | Content jumps or frames drop | Jumping: reserve image aspect ratios (CLS). Stutter: long tasks or costly paint, so virtualise or simplify |
| Looks cheap or generic | Default components, too many styles | Consistent radius, weight and shadow; optical alignment; real copy and pictures; one distinctive element used on purpose |
| Hard to tap | Targets too small or too close | 44 px high rows on touch, 8 px between targets, the whole row clickable |
| Everything shouts | Flat hierarchy | One dominant element, secondary text by size or colour but not both, quieter borders |
| Dark mode | A second set of colour roles, not inverted colours | The existing tokens redefined under one selector, fixed colours moved onto tokens first, `color-scheme` so form controls follow, the system setting as the default, the user's choice saved and applied before first paint, contrast checked in both modes |
| Confusing | Unclear next step or state | One primary action per view, visible system status, reversible actions |

## Preview

Write `content.html` as one block per version and join it to `assets/ui.html`. Each block is an ordinary page with its own CSS and JS, shown in a frame of real width, so media queries behave as they would on a device:

```html
<template data-name="Before"><style>...</style><main>...</main></template>
<template data-name="After"><style>...</style><main>...</main><script>...</script></template>
<script type="application/json" id="notes">[{ "in": "After", "target": "#email", "text": "Label stays visible while typing" }]</script>
```

The page supplies the version switch, side-by-side compare, widths (360, 768, 1280, full, custom), reload, and numbered pins from the optional `notes`. Do not build those yourself. One block is enough when there is no "before".

- Use the project's own colours, fonts and copy when they exist, and realistic content instead of lorem ipsum.
- Make the main interaction work, including one failure or empty state the user can reach by using it.
- Make it responsive down to 360 px. Use real buttons, labels and visible focus.
- For a redesign, include a Before block when the comparison is the point, reproduced from the real page or screenshot.
- `localStorage` and `sessionStorage` inside a frame are private copies that start empty: reuse the app's own keys safely, and seed them in the content. `indexedDB` is switched off.
- Say which control to try first.

Text fallback: a wireframe table with region, actual copy, control and state change.

## Checks

- Widths of 360, 768 and 1280 px, and 200% zoom, without horizontal scrolling
- Keyboard only: logical order, visible focus, Escape closes overlays, focus returns
- Contrast of 4.5:1 for text, 3:1 for large text and control boundaries; targets of at least 24 by 24 CSS px (WCAG 2.2 AA)
- Interrupted actions: double submit, back, reload, lost connection
- Saved state (`localStorage` and similar): missing, corrupt and older data still load; a failed write is shown, not hidden; the list is sorted and filtered again after every add, edit and delete; reset asks first and removes only this app's own keys
- `prefers-reduced-motion` respected
- Performance claims measured: LCP 2.5 s, INP 200 ms and CLS 0.1 or better at the 75th percentile

For implemented work, capture the running UI at a wide and a narrow width.
