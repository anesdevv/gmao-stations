# Product Requirements Document: Station Technical Breakdown & Maintenance App

## Summary
A lightweight, centralized single-organization web application dedicated to the **Wilaya of Tlemcen** (single-wilaya scope) that replaces manual Viber messages and paper intervention reports for managing technical breakdowns (*pannes techniques*) across stations. Stations log breakdowns directly into the system; *Département Commerce* validates and routes tickets to *Département Technique*; *Département Technique* dispatches a *Groupe Technique*; the field team submits a structured *Rapport d'intervention*; and *Commerce* routes the completed report back to *Technique* for permanent archiving. Designed as a simple, zero-setup school project built with Python.

---

## Goals & Non-Goals

### Goals
- Eliminate lost breakdown messages by replacing Viber chats with a tracked ticket lifecycle.
- Digitize the *Rapport d'intervention* with standardized fields (crew names, *Chef de station*, timestamps, parts/tools used).
- Provide role-specific dashboards for all four operational actors.
- Keep architecture minimal and dependency-light for fast local development and school demonstration.

### Non-Goals (Out of Scope for MVP)
- External notifications (email, SMS, Telegram, Viber API).
- Pre-populated equipment or spare-parts inventory catalogs (use free-text fields).
- Offline mode or native mobile apps (responsive web browser only).
- Multi-company / multi-tenant support.

---

## Tech Stack (Minimal School Setup)
- **Backend:** Python 3.11+ with **Django** (built-in auth, ORM, session management, admin panel).
- **Database:** **SQLite** (`db.sqlite3` — zero configuration required).
- **Frontend:** Django HTML Templates + **Tailwind CSS (CDN)** (zero Node.js/npm build step).
- **PDF / Report Export:** Clean print-styled HTML view (`@media print` $ightarrow$ browser Save as PDF) + optional `xhtml2pdf` / `reportlab`.

---

## User Roles & Authentication
Single login page (`/login/`) using Django's built-in authentication. Users are redirected to their role dashboard upon login.

| Role | Account Type | Access & Permissions |
| :--- | :--- | :--- |
| `STATION` | 1 shared login per station | Create breakdown tickets for their assigned station; view status of their own tickets. |
| `COMMERCE` | Individual login (e.g., Mounia) | View incoming breakdowns; validate and forward to Technique; review submitted reports and send to archive. |
| `TECHNIQUE` | Department login | View validated tickets; assign technicians (*Groupe Technique*) and tools; view/search/print archived reports. |
| `GROUPE_TECHNIQUE` | Field team login | View assigned interventions; fill and submit the *Rapport d'intervention*. |

---

## Workflow & Ticket Lifecycle

```text
[STATION] Logs Breakdown
    │
    ▼  (Status: DECLAREE)
[COMMERCE] Validates & Forwards
    │
    ▼  (Status: TRANSMISE_TECHNIQUE)
[TECHNIQUE] Assigns Groupe Technique & Tools
    │
    ▼  (Status: EQUIPE_ASSIGNEE)
[GROUPE_TECHNIQUE] Repairs & Submits Report
    │
    ▼  (Status: RAPPORT_SOUMIS)
[COMMERCE] Reviews Report & Sends to Archive
    │
    ▼  (Status: ARCHIVEE)
[TECHNIQUE] Permanent Searchable Archive (Sauvegardé)
```

---

## Database Schema (4 Tables)

### 1. `Station`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Auto-increment |
| `code` | String(20) | Unique (e.g., `ST-01`) |
| `name` | String(100) | Station name |
| `location` | String(150) | City or address |

### 2. `User` (Extends Django `AbstractUser`)
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Auto-increment |
| `username` | String(50) | Unique login ID |
| `password` | String | Hashed password |
| `role` | String(20) | Enum: `STATION`, `COMMERCE`, `TECHNIQUE`, `GROUPE_TECHNIQUE` |
| `station` | ForeignKey(`Station`) | Nullable; required only when `role == STATION` |

### 3. `Ticket`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Auto-increment |
| `reference` | String(20) | Unique auto-generated ID (e.g., `PAN-001`) |
| `station` | ForeignKey(`Station`) | Station where breakdown occurred |
| `equipment` | String(150) | Free-text name of faulty equipment |
| `description` | Text | Details of the breakdown |
| `urgency` | String(20) | Enum: `NORMALE`, `URGENTE` |
| `status` | String(25) | Enum: `DECLAREE`, `TRANSMISE_TECHNIQUE`, `EQUIPE_ASSIGNEE`, `RAPPORT_SOUMIS`, `ARCHIVEE` |
| `created_at` | DateTime | Auto-set on creation |
| `forwarded_at` | DateTime | Nullable; set when Commerce forwards to Technique |
| `archived_at` | DateTime | Nullable; set when Commerce forwards report to Archive |

### 4. `InterventionReport`
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Auto-increment |
| `ticket` | OneToOne(`Ticket`) | Linked breakdown ticket |
| `technicians_names` | Text | Free-text names of technicians in the *Groupe Technique* |
| `planned_tools` | Text | Free-text tools/equipment assigned by Technique |
| `chef_station_name` | String(100) | Name of the *Chef de station* who oversaw/validated on-site |
| `started_at` | DateTime | Breakdown repair start date and time |
| `ended_at` | DateTime | Breakdown repair completion date and time |
| `parts_and_tools_used` | Text | Free-text list of spare parts and tools consumed |
| `notes` | Text | Optional repair summary |
| `submitted_at` | DateTime | Auto-set when Groupe Technique submits report |

---

## Functional Requirements & Routes

### 1. Authentication (`/login/`, `/logout/`)
- Authenticate user via username and password.
- Redirect `/` automatically based on `user.role` (`/station/`, `/commerce/`, `/technique/`, or `/groupe/`).
- Enforce role-based access decorators so users cannot access another department's URL.

### 2. Station Workspace (`/station/`)
- **New Breakdown Form:** Inputs for `equipment` (text), `urgency` (select: `NORMALE` / `URGENTE`), and `description` (textarea). `station` is inferred from the logged-in user. Sets `status = DECLAREE`.
- **My Tickets Table:** Displays all tickets created by this station with `reference`, `equipment`, `urgency`, `created_at`, and current `status` badge.

### 3. Département Commerce Dashboard (`/commerce/`)
- **Section A — New Breakdowns (`status == DECLAREE`):** Table listing station, equipment, urgency, description, and timestamp. Action button: **Valider & Transmettre au Technique** (updates status to `TRANSMISE_TECHNIQUE`, sets `forwarded_at`).
- **Section B — Completed Reports (`status == RAPPORT_SOUMIS`):** Table listing resolved tickets with link to preview report and action button: **Transmettre pour Archivage** (updates status to `ARCHIVEE`, sets `archived_at`).

### 4. Département Technique Dashboard (`/technique/`)
- **Section A — Pending Dispatch (`status == TRANSMISE_TECHNIQUE`):** Displays validated breakdowns. Inline or detail form to create `InterventionReport` with `technicians_names` and `planned_tools`, updating ticket status to `EQUIPE_ASSIGNEE`.
- **Section B — Archived Reports (`status == ARCHIVEE`):** Searchable/filterable table (by station or ticket reference) of all saved reports with a **Voir / Imprimer PDF** button.

### 5. Groupe Technique Field View (`/groupe/`)
- **Assigned Interventions (`status == EQUIPE_ASSIGNEE`):** Lists active dispatches showing station name, location, equipment, breakdown description, and `planned_tools`.
- **Submit Intervention Report Form (`/groupe/report/<ticket_id>/`):**
  - Pre-displays assigned `technicians_names` (editable if crew changed).
  - Required inputs: `chef_station_name`, `started_at`, `ended_at`, `parts_and_tools_used`, and `notes`.
  - Submitting updates ticket status to `RAPPORT_SOUMIS` and records `submitted_at`.

### 6. Printable Intervention Report (`/report/<ticket_id>/`)
- Accessible by `COMMERCE`, `TECHNIQUE`, and `STATION` (for their own archived tickets).
- Renders a formal, single-page A4 document displaying:
  - Ticket Reference, Station Name & Location, Equipment, Breakdown Description.
  - *Chef de station* Name & *Groupe Technique* Members.
  - Breakdown Reported Time, Intervention Start Time, and Resolution End Time.
  - Tools & Spare Parts Used + Resolution Notes.
- Includes a **Print / Save PDF** button (`window.print()`) styled with `@media print` to hide navigation bars.

---

## Seed Data & Acceptance Criteria

### Demo Seed Command (`python manage.py seed_demo`)
Creates:
- 3 Stations in Wilaya de Tlemcen (`Station Nord`, `Station Sud`, `Station Centre`)
- 6 Users (`station_nord`, `station_sud`, `station_centre`, `commerce_mounia`, `technique`, `groupe_tech`) with password `demo1234`
- 2 sample tickets at different stages for instant demonstration.

### MVP Acceptance Criteria
1. Full end-to-end flow executes without errors across all 4 roles (`DECLAREE` $ightarrow$ `TRANSMISE_TECHNIQUE` $ightarrow$ `EQUIPE_ASSIGNEE` $ightarrow$ `RAPPORT_SOUMIS` $ightarrow$ `ARCHIVEE`).
2. Every report captures all four mandatory field items: technician names, *Chef de station* name, start/end timestamps, and tools/spare parts used.
3. Archived reports are searchable by station and cleanly exportable as A4 PDFs via browser print.
4. Project runs locally with `pip install django`, `python manage.py migrate`, `python manage.py seed_demo`, and `python manage.py runserver`.
