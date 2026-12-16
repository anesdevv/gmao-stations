# Design System — NAFTAL · GMAO (District Commercialisation Tlemcen)

## Visual World & Mode

- **Product & World:** Maintenance logbook and dispatch workspace for Naftal Tlemcen fuel stations (`91 Bd Ho Chi Minh, Ryad El Hammar · Tlemcen`).
- **Character:** Institutional, field-ready, deliberate, warm-neutral.
- **Brand Mark:** Official Naftal PNG logo ([naftal-logo.png](maintenance/static/maintenance/naftal-logo.png)) framed on crisp white header cards alongside the geometric SVG favicon ([naftal-mark.svg](maintenance/static/maintenance/naftal-mark.svg)), pairing Naftal Amber Gold (`#F2B418`) and Deep Navy (`#002866` / `#002255`).
- **Delivery:** Self-contained CSS at [app.css](maintenance/static/maintenance/app.css) served via Django staticfiles/WhiteNoise, paired with `Fraunces` (page/hero titles), `Manrope` (UI/tables), and `JetBrains Mono` (`PAN-XXX` references and timestamps). Zero Node.js build step required.

## Tokens & Surfaces

- **Neutral Ramp:**
  - `--bg-canvas`: `#f6f7f9`
  - `--bg-sidebar`: `#eef1f5`
  - `--bg-surface`: `#ffffff`
  - `--bg-inset`: `#f2f4f7`
  - `--bg-hover`: `#f8fafc`
  - `--ink-primary`: `#0f172a`
  - `--ink-secondary`: `#475569`
  - `--ink-muted`: `#64748b`
  - `--hairline`: `rgba(15, 23, 42, 0.08)`
- **Brand & Signature Accents:**
  - `--terra` (Naftal Navy): `#002866` (`--terra-hover`: `#001c47`) — primary actions, active workspace highlight, focus outline
  - `--naftal-gold`: `#f2b705` — brand emblem and A4 report header bar
  - `--olive`: `#166534` — validation/archive actions
  - **Signature:** 5-step horizontal progress track (`.stage-track`) + tabular `PAN-XXX` ledger stamps.
- **Typography & 4px Grid:**
  - All spacing, radii (`6px` / `8px` / `12px`), nav rows (`36px`), buttons (`32px` / `40px` / `44px`), and inputs (`40px`) adhere strictly to a 4px scale.
  - Icons standardized to `16px × 16px` (`stroke-width: 1.5`).

## Sections & Responsive Behavior

- Every role splits work across dedicated section tabs and persistent sidebar routes (`Carnet` vs `Signaler` for Station; `À valider` vs `À archiver` for Commerce; `À affecter` vs `Archives A4` for Technique; `Aperçu`, `Utilisateurs`, `Stations`, `Tickets` for Admin).
- Desktop keeps the `264px` sidebar sticky at `100vh` with a scrollable navigation area so the logout footer never scrolls off-screen.
- Mobile (`<= 1024px` / `<= 640px`) locks the compact top header (`NAFTAL · GMAO` + `Déconnexion`), shows role tabs directly below, prevents iOS zoom (`16px` input font size), and stacks data tables into zero-overflow vertical cards.
