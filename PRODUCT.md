# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Station (`STATION`):** Station operators within Wilaya de Tlemcen logging equipment breakdowns and checking repair status / archived PDF reports for their assigned station.
- **Département Commerce (`COMMERCE`):** Operations coordinators who validate incoming station breakdown tickets, forward them to Technique, and review completed intervention reports before archiving.
- **Département Technique (`TECHNIQUE`):** Technical dispatchers who assign a Groupe Technique and planned tools to validated tickets, and consult/print the searchable archive of completed reports.
- **Groupe Technique (`GROUPE_TECHNIQUE`):** Field technicians viewing assigned interventions and submitting structured on-site *Rapports d'intervention* co-validated with the *Chef de station*.
- **Administrateur (`ADMIN`):** System managers accessing `/gestion/` for user, station, and ticket administration.

## Product Purpose

Centralize and track technical breakdown tickets (*pannes techniques*) across service stations in the **Wilaya de Tlemcen** from initial declaration through field repair to permanent A4 archival, replacing informal Viber messages and paper intervention slips.

## Positioning

A lightweight, single-wilaya (Tlemcen) operational maintenance workflow built specifically around the 5-stage Station → Commerce → Technique → Groupe Technique → Archive chain with print-ready A4 *Rapports d'intervention*.

## Operating Context

- Desktop and tablet/mobile web browsers used in station offices, commercial/technical desks, and field visits across Wilaya de Tlemcen (`fr-fr`, `Africa/Algiers`).
- Client demonstration environment requiring clean, non-developer presentation (no exposed admin shortcut on login or developer admin links in the interface).

## Capabilities and Constraints

- Built with Django (`AUTH_USER_MODEL = 'maintenance.User'`) and SQLite (`db.sqlite3`), zero Node.js/npm build pipeline.
- Strict 5-stage ticket lifecycle: `DECLAREE` → `TRANSMISE_TECHNIQUE` → `EQUIPE_ASSIGNEE` → `RAPPORT_SOUMIS` → `ARCHIVEE`.
- Strict role-based route protection (`@role_required`) and station-level isolation for `STATION` accounts.
- Single-page A4 print layout (`window.print()` with `@media print`) for *Rapports d'intervention*.
- Scoped exclusively to **Wilaya de Tlemcen** (mono-wilaya).

## Brand Commitments

- Name: **GMAO Stations** — Wilaya de Tlemcen.
- Language: French (`fr-fr`), plain operational terminology without hype or filler.

## Evidence on Hand

- Live Django application, models, views, forms, templates, `seed_demo` management command, and `maintenance/tests.py` (7 passing tests).
- [PRD_GMAO_Stations.md](PRD_GMAO_Stations.md) and [README.md](README.md).

## Product Principles

1. **Clarity in flow:** Every user sees only the queues and actions relevant to their operational role.
2. **Traceable accountability:** Every breakdown carries a sequential reference (`PAN-XXX`), timestamps, assigned crew, *Chef de station* sign-off, and parts/tools record.
3. **Zero external fragility:** Self-contained styles and local SQLite persistence so demonstrations and daily use work reliably without external build or CDN dependencies.
4. **Print-ready archival:** Completed intervention records render cleanly on a single A4 page for physical sign-off and PDF export.
