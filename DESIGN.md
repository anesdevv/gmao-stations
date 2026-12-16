# Design System — GMAO Stations (Wilaya de Tlemcen)

## Visual World & Mode

- **Mode:** Operate (role-specific operational dashboards, forms, and printable A4 intervention logbook).
- **Character:** Precise, field-ready, calm. Warm-stone paper canvas (`#f6f5f2`), white work sheets (`#ffffff`), crisp hairlines (`rgba(24, 24, 27, 0.09)`), deep zinc ink (`#18181b`), and restrained copper focus/accent (`#b45309`).
- **Delivery:** Self-contained CSS at [app.css](maintenance/static/maintenance/app.css) served via Django staticfiles (zero external CDN or Node.js build step).

## Tokens & Surfaces

- **Neutral Ramp:**
  - `--bg-canvas`: `#f6f5f2`
  - `--bg-surface`: `#ffffff`
  - `--bg-subtle`: `#efede8`
  - `--bg-hover`: `#f9f8f6`
  - `--ink-primary`: `#18181b`
  - `--ink-secondary`: `#52525b`
  - `--ink-muted`: `#71717a`
- **Accent & Semantic Status Dots:**
  - `--accent`: `#b45309` (focus rings and urgent counts)
  - Status badges (`.gmao-badge` + `.gmao-dot`) distinguish `DECLAREE`, `TRANSMISE_TECHNIQUE`, `EQUIPE_ASSIGNEE`, `RAPPORT_SOUMIS`, and `ARCHIVEE`.
- **Typography:**
  - Interface sans: `"Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif`
  - Tabular/reference mono: `"JetBrains Mono", "Cascadia Mono", Consolas, ui-monospace, monospace` with `font-variant-numeric: tabular-nums` on ticket references (`PAN-XXX`), timestamps, and counts.
  - Sentence case across headings, labels, and table headers (no uppercase wide tracking).
- **Layout & Spacing (4px scale):**
  - Max content width: `1280px` (`24px` horizontal padding desktop, `16px` mobile).
  - Station workspace: `360px` declaration sheet beside fluid `minmax(0, 1fr)` ticket table so all 6 columns fit cleanly without horizontal clipping.
  - Print layout (`@media print` in `app.css` and `report_print.html`): single-page A4 (`12mm` margins) hiding `.no-print` chrome.
