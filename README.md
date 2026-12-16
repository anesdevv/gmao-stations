# GMAO Stations

Application web Django légère de gestion des pannes techniques et des interventions de maintenance (**GMAO**) pour les stations-service de la **Wilaya de Tlemcen** (périmètre mono-wilaya).

- **Stack :** Python 3.11+ · Django (`>=5.0`) · SQLite (`db.sqlite3`) · Templates HTML Django + Tailwind CSS (CDN, sans build Node.js)
- **Langue & fuseau horaire :** `fr-fr` · `Africa/Algiers`
- **Dépôt GitHub :** `https://github.com/anesdevv/gmao-stations`

---

## Démarrage rapide avec un agent IA (Recommandé)

Si vous utilisez un assistant/agent de code IA (Antigravity, Claude Code, Codex, Cursor, GitHub Copilot, etc.), donnez-lui simplement le prompt ci-dessous :

```text
Clone https://github.com/anesdevv/gmao-stations.git into a local folder, read README.md, create a Python virtual environment (.venv), install requirements.txt, run Django migrations and seed_demo, run the test suite to verify everything passes, and start the development server on http://127.0.0.1:8000/. Do not install Node.js or npm. Summarize the demo login credentials and URL when done.
```

Si vous avez déjà téléchargé/cloné le projet, ouvrez le dossier dans votre outil IA et demandez :

```text
Read README.md and set up this Django project locally using .venv, migrate, seed_demo, verify with manage.py check and manage.py test, then start runserver.
```

---

## Guide et consignes pour les agents IA (AI Agent Guidance)

Cette section sert de référence directe pour tout agent IA qui installe, vérifie ou modifie ce dépôt :

1. **Aucune dépendance Node.js / npm :**
   - Le frontend utilise Tailwind CSS via CDN dans `maintenance/templates/maintenance/base.html`. N'exécutez pas `npm install` et ne créez pas de `package.json`.
2. **Base de données non versionnée (`db.sqlite3`) :**
   - `db.sqlite3` et `.venv/` sont ignorés par `.gitignore`. Sur un clone neuf, la base SQLite n'existe pas encore : exécutez impérativement `python manage.py migrate` puis `python manage.py seed_demo`.
   - `seed_demo` (`maintenance/management/commands/seed_demo.py`) est **idempotent** (`get_or_create`) : il peut être relancé sans risque pour restaurer les données de démonstration.
3. **Architecture & conventions du code :**
   - **Périmètre géographique :** Application dédiée uniquement à la **Wilaya de Tlemcen** (mono-wilaya — ne pas ajouter de sélecteur multi-wilaya ni de données hors Tlemcen).
   - **Configuration Django :** `config/settings.py`, `config/urls.py` (`AUTH_USER_MODEL = 'maintenance.User'`, `LOGIN_URL = '/login/'`).
   - **Modèles (`maintenance/models.py`) :**
     - `Station` (`code`, `name`, `location`)
     - `User` (hérite de `AbstractUser`, avec `role` et `station` ; `User.clean()` impose qu'un rôle `STATION` ait une station rattachée et que les autres rôles n'en aient pas)
     - `Ticket` (référence auto-générée `PAN-XXX` via `Ticket.generate_next_reference()`)
     - `InterventionReport` (relation `OneToOneField` vers `Ticket`)
   - **Cycle de vie d'un ticket :**
     1. `DECLAREE` — créée par `STATION`
     2. `TRANSMISE_TECHNIQUE` — validée/transmise par `COMMERCE`
     3. `EQUIPE_ASSIGNEE` — équipe et outils assignés par `TECHNIQUE`
     4. `RAPPORT_SOUMIS` — rapport d'intervention soumis par `GROUPE_TECHNIQUE`
     5. `ARCHIVEE` — archivée par `COMMERCE`, consultable en archive par `TECHNIQUE`
   - **Contrôle d'accès :** géré par `@role_required(...)` dans `maintenance/decorators.py`. Les comptes `ADMIN` (ou `is_superuser`) ont accès à tous les espaces ainsi qu'au tableau de gestion `/gestion/`.
4. **Commandes de vérification attendues après installation ou modification :**
   - `python manage.py check` (doit signaler 0 erreur)
   - `python manage.py test` (exécute la suite de tests dans `maintenance/tests.py`)
   - Endpoint de santé : `GET /health` retourne `{"status": "ok"}` (HTTP 200)
5. **À éviter :**
   - Ne modifiez pas `SECRET_KEY` ou `DEBUG` pour la production directement sans variables d'environnement si ce n'est pas demandé.
   - Ne commitez jamais `.venv/`, `db.sqlite3`, ou `.env`.

---

## Installation manuelle (pas à pas)

### Prérequis

- **Git**
- **Python 3.11+** (testé avec Python 3.14.3 et Django 6.1.3 ; compatible `Django>=5.0`)

### 1. Télécharger le projet

```bash
git clone https://github.com/anesdevv/gmao-stations.git
cd gmao-stations
```

*(Optionnel sans Git : téléchargez l'archive ZIP depuis GitHub → `Code` → `Download ZIP`, extrayez-la et ouvrez un terminal dans le dossier extrait.)*

### 2. Créer l'environnement virtuel et installer les dépendances

**Windows (PowerShell) :**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Si PowerShell bloque l'activation du script, exécutez une fois : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (ou utilisez directement `.\.venv\Scripts\python.exe` sans activer).

**macOS / Linux (bash/zsh) :**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Initialiser la base de données et charger les données de démo

```bash
python manage.py migrate
python manage.py seed_demo
```

Sortie attendue de `seed_demo` :

```text
Données de démonstration GMAO prêtes (3 stations, 7 utilisateurs, 2 tickets).
```

### 4. Vérifier l'installation (optionnel mais recommandé)

```bash
python manage.py check
python manage.py test
```

### 5. Lancer le serveur local

```bash
python manage.py runserver
```

Ouvrez ensuite [http://127.0.0.1:8000/](http://127.0.0.1:8000/) dans votre navigateur.

---

## Comptes de démonstration

Tous les comptes créés par `seed_demo` utilisent le mot de passe **`demo1234`** (et sont également cliquables directement sur la page `/login/`).

| Identifiant | Mot de passe | Rôle | Espace après connexion |
| :--- | :--- | :--- | :--- |
| `station_nord` | `demo1234` | `STATION` (Station Nord — Chetouane, Tlemcen — `ST-01`) | `/station/` |
| `station_sud` | `demo1234` | `STATION` (Station Sud — Mansourah, Tlemcen — `ST-02`) | `/station/` |
| `station_centre` | `demo1234` | `STATION` (Station Centre — Tlemcen — `ST-03`) | `/station/` |
| `commerce_mounia` | `demo1234` | `COMMERCE` (Département Commerce) | `/commerce/` |
| `technique` | `demo1234` | `TECHNIQUE` (Département Technique) | `/technique/` |
| `groupe_tech` | `demo1234` | `GROUPE_TECHNIQUE` (Groupe Technique) | `/groupe/` |
| `admin` | `demo1234` | `ADMIN` (Superutilisateur) | `/gestion/` (et `/admin/`) |

Tickets de démonstration créés par `seed_demo` :
- `PAN-001` — Station Nord (`DECLAREE`, prête à être transmise par Commerce)
- `PAN-002` — Station Sud (`EQUIPE_ASSIGNEE`, prête pour le rapport du Groupe Technique)

---

## Structure du projet

```text
gmao-stations/
├── config/
│   ├── settings.py          # Configuration Django (SQLite, fr-fr, AUTH_USER_MODEL)
│   ├── urls.py              # Routage racine (/admin/ et app maintenance)
│   ├── asgi.py
│   └── wsgi.py
├── maintenance/
│   ├── management/commands/
│   │   └── seed_demo.py     # Commande idempotente de données de démo
│   ├── migrations/          # Migrations Django
│   ├── templates/maintenance/
│   │   ├── base.html        # Layout principal + Tailwind CSS CDN + styles d'impression
│   │   ├── login.html       # Connexion + accès rapide comptes démo
│   │   ├── station_dashboard.html
│   │   ├── commerce_dashboard.html
│   │   ├── technique_dashboard.html
│   │   ├── groupe_dashboard.html
│   │   ├── groupe_report_form.html
│   │   ├── report_print.html
│   │   ├── admin_dashboard.html
│   │   ├── admin_user_edit.html
│   │   ├── admin_station_edit.html
│   │   └── admin_ticket_edit.html
│   ├── templatetags/gmao_tags.py
│   ├── admin.py
│   ├── decorators.py        # Décorateur @role_required
│   ├── forms.py
│   ├── models.py            # Station, User, Ticket, InterventionReport
│   ├── tests.py             # Suite de tests (7 tests)
│   ├── urls.py              # Routes fonctionnelles + /health
│   └── views.py
├── manage.py
├── requirements.txt
├── PRD_GMAO_Stations.md     # Spécifications produit (PRD)
└── README.md
```
