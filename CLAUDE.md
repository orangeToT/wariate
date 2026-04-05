# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

All commands use `uv run` as the package manager. Run from `backend/`.

```bash
# Run dev server
cd backend && uv run python manage.py runserver --settings=hero_pj.settings.dev

# Run tests
cd backend && uv run python manage.py test --settings=hero_pj.settings.test

# Run a single test module
cd backend && uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test

# Lint and format
cd backend && uv run ruff check --fix
cd backend && uv run ruff format

# Migrations
cd backend && uv run python manage.py makemigrations --settings=hero_pj.settings.dev
cd backend && uv run python manage.py migrate --settings=hero_pj.settings.dev

# Django shell
cd backend && uv run python manage.py shell_ --settings=hero_pj.settings.dev
```

Settings modules: `hero_pj.settings.dev` (development), `hero_pj.settings.test` (testing), `hero_pj.settings.prod` (production). Always pass `--settings` explicitly since there's no default `DJANGO_SETTINGS_MODULE` set.

Pre-commit hooks run `ruff check` and `ruff format` automatically on commit.

## Architecture

This is a **Django 5.2 shift-assignment scheduling app** (当番割り当て). Managers create job tables, import member availability from Chouseisan (a Japanese scheduling service), then run an automatic assignment algorithm.

### Core Domain

- **`JobTable`**: A scheduling period with a date range, owned by a `Manager`, scoped to a `Group`/`Department`
- **`Job`**: A single shift slot within a JobTable (has start/end datetime, required member count)
- **`SubJob`**: Groups concurrent Jobs — a member assigned to any job in a SubJob cannot be assigned to another in the same group
- **`Availability`**: A `Member`'s preference for a `Job` (CAN_WORK=1, NOT_CANNOT_WORK=2, CANNOT_WORK=0, UNSET=10)
- **`Assignment`**: The resolved assignment of a `Member` to a `Job`
- **`Member`**: A person who can be assigned to jobs, belongs to a `Group`
- **`Manager`**: Custom `AbstractUser` — the authenticated user who administers scheduling

### Assignment Algorithm (`hero_app/tasks/`)

The core of the app is a **minimum cost flow** optimizer:

1. **`build.py`** — `GraphManager.build_graph()` constructs a flow network from DB state:
   - Nodes: `Start → MemberNode → DayNode → (SubJobNode →) JobNode → End`
   - Edge costs use a `Cost(lvl, day, tmp, total)` tuple — lower cost = more preferred assignment
   - CAN_WORK availability gets cost 0 on the `total` dimension; NOT_CANNOT_WORK gets cost 1
   - Member's existing assignment count (`ExtraAssignmentCount`) is factored into the `lvl` cost to distribute load evenly

2. **`mincostflow.py`** — Successive shortest paths algorithm using Dijkstra with potentials

3. **`dijkstra.py`** — Dijkstra on the graph with `Cost` comparison (lexicographic tuple ordering)

4. **`solve.py`** — Orchestrates: build graph → run mincostflow → extract assignments from saturated edges → `bulk_create` Assignment records

5. **`assignment.py`** — Higher-level task that wires `solve()` into a view-callable flow

### Settings Structure

`hero_pj/settings/` uses a base+override pattern. `dev.py` adds `debug_toolbar`; `test.py` overrides DB for isolation. The `PRIORITY` setting in `base.py` (`lvl, day, tmp, total`) maps to the `Cost` tuple dimensions.

### URL Structure

All app URLs are under `hero_app/urls.py`:
- `/` — Home
- `/login/`, `/logout/` — Auth
- `/manager/job-table/` — JobTable list
- `/manager/job-table/<uuid>/` — JobTable detail (triggers assignment solve)
- `/manager/import/` — Chouseisan CSV import
- `/manager/member/import/` — Member CSV import

### Custom Management Command

`hero_app/management/commands/shell_.py` — a wrapper around Django's shell command (likely `django-extensions` style shell_plus or custom shell).
