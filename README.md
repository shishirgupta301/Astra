# Astra — Django REST API + Next.js Frontend

A production-minded full-stack starter:

- **Backend**: Django 6 + Django REST Framework, JWT auth (SimpleJWT), standardized
  response envelope, global exception handling, pagination, request tracing,
  OpenAPI docs (drf-spectacular), Postgres in Docker.
- **Frontend**: Next.js 16 (App Router) with login, register, landing page, and a
  dashboard featuring a sliding left sidebar — styled with SCSS design tokens and
  a built-in light/dark theme toggle.
- **Infrastructure**: one-command Docker Compose stack (Postgres + backend + frontend)
  with health checks and automatic migrations/superuser/seed data.

---

## Project structure

```
astra/
├── backend/                  # Django project
│   ├── config/               # settings, urls, wsgi/asgi
│   ├── accounts/             # register / JWT login / profile (+ tests)
│   │   └── seed_data/        # demo_users.json — source for the seed command
│   ├── common/               # reusable API infrastructure
│   │   ├── responses.py      # success_response / error_response envelope
│   │   ├── exceptions.py     # AppException classes + global handler
│   │   ├── pagination.py     # DefaultPagination (meta.pagination)
│   │   ├── middleware.py     # X-Request-ID middleware + logging filter
│   │   └── tests.py
│   └── requirements.txt
├── frontend/                 # Next.js 16 app (App Router, TypeScript, SCSS)
│   └── src/
│       ├── app/
│       │   ├── globals.scss          # design tokens (light/dark themes)
│       │   ├── page.tsx              # landing page
│       │   ├── login/                # login form
│       │   ├── register/             # registration form
│       │   └── dashboard/            # sliding sidebar shell
│       │       ├── page.tsx          # overview
│       │       ├── profile/          # edit profile
│       │       └── settings/         # placeholder
│       ├── components/ThemeToggle.tsx
│       ├── styles/mixins.scss        # shared SCSS mixins (buttons, cards…)
│       ├── lib/api.ts        # fetch wrapper: envelope unwrap + token refresh
│       └── types/auth.ts
├── infrastructure/
│   ├── docker-compose.yml    # db + backend + frontend
│   ├── backend/Dockerfile    # gunicorn image + entrypoint
│   └── frontend/Dockerfile   # standalone Next.js image
├── .env.example
└── README.md
```

---

## Quick start (Docker — recommended)

```bash
cp .env.example .env          # first run only
cd infrastructure
docker compose up --build
```

Then open:

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000/api/v1/ |
| Swagger docs | http://localhost:8000/api/docs/ |
| Django admin | http://localhost:8000/admin/ |

On first boot the backend automatically runs migrations, creates the admin
superuser (`ADMIN_*` env vars), and seeds demo users.

### Demo credentials

| Email | Password |
|---|---|
| `demo@astra.dev` | `Demo!Pass123` |
| `jane@astra.dev` | `Jane!Pass123` |
| `alex@astra.dev` | `Alex!Pass123` |
| `mia@astra.dev` | `Mia!Pass123` |
| `raj@astra.dev` | `Raj!Pass123` |

Admin panel: `admin` / `admin12345` (from `.env`).

Seed data lives in `backend/accounts/seed_data/demo_users.json`. Edit that file
(or pass `--file`) and re-run:

```bash
python manage.py seed_demo_data --force
```

Stop the stack with `docker compose down` (add `-v` to wipe the database volume).

---

## Quick start (manual development)

**Backend** (Python 3.12+):

```bash
cd backend
python -m venv ../.venv
../.venv/Scripts/activate            # Windows (bash: source ../.venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data --force
python manage.py runserver
```

**Frontend** (Node 20+):

```bash
cd frontend
npm install
npm run dev                          # http://localhost:3000
```

The frontend talks to `NEXT_PUBLIC_DJANGO_API_URL` (default `http://localhost:8000`).

---

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | dev fallback | **Required when `DJANGO_DEBUG=False`** |
| `DJANGO_DEBUG` | `True` | Enables debug mode + permissive CORS |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hostname allowlist |
| `DATABASE_URL` | sqlite | `postgres://user:pass@host:5432/db` in Docker |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | `boilerplate/postgres/postgres` | Compose DB credentials |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | `30` | Access token TTL |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | `7` | Refresh token TTL (rotated + blacklisted) |
| `AUTH_THROTTLE_RATE` | `10/min` | Rate limit for anonymous auth endpoints |
| `SEED_DEMO_DATA` | — | Truthy → seeds demo users on container boot |
| `LOG_LEVEL` | `INFO` | Root log level |
| `SECURE_SSL_REDIRECT` / `SECURE_HSTS_SECONDS` | `True` / 1 year | Production-only hardening |
| `NEXT_PUBLIC_DJANGO_API_URL` | `http://localhost:8000` | Baked into the frontend at build time |

---

## API reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/auth/captcha/` | — | Issue a login captcha challenge (`{id, svg}`) |
| POST | `/api/v1/auth/register/` | — | Create account |
| POST | `/api/v1/auth/jwt/create/` | — | Login (captcha + email + password) → tokens |
| POST | `/api/v1/auth/jwt/refresh/` | — | Rotate refresh → new access token |
| GET/PUT | `/api/v1/auth/profile/` | Bearer | Read / update profile |
| GET | `/api/health/` | — | Liveness probe |
| GET | `/api/schema/`, `/api/docs/` | — | OpenAPI schema / Swagger UI |

Login is protected by a lightweight self-hosted captcha: fetch a challenge from
`/api/v1/auth/captcha/`, then submit `captcha_id` + `captcha_answer` with the
credentials. Challenges are single-use, expire after 5 minutes, and are stored
server-side only (database cache, shared across workers) — the answer never
reaches the client.

### Response envelope

Every endpoint returns the same shape:

```json
{
  "success": true,
  "message": "Login successful.",
  "data": { "access": "eyJ...", "refresh": "eyJ..." },
  "errors": null
}
```

Errors keep field-level detail:

```json
{
  "success": false,
  "message": "Validation failed.",
  "data": null,
  "errors": { "email": ["A user with this email already exists."] }
}
```

List endpoints add pagination metadata under `meta`:

```json
{
  "success": true,
  "message": "Success",
  "data": [ ... ],
  "errors": null,
  "meta": {
    "pagination": {
      "count": 25, "page": 1, "page_size": 20,
      "total_pages": 2, "next": "http://…?page=2", "previous": null
    }
  }
}
```

Query params: `?page=2&page_size=50` (max 100). Enabled globally via
`DEFAULT_PAGINATION_CLASS`; call `paginator.paginate_queryset()` +
`get_paginated_response()` in your list views.

### Raising custom exceptions

```python
from common.exceptions import NotFound, Conflict

def get_thing(thing_id):
    thing = Thing.objects.filter(pk=thing_id).first()
    if thing is None:
        raise NotFound("Thing not found.", code="thing_missing")
    if thing.locked:
        raise Conflict("Thing is locked.")
```

The global handler converts these — plus DRF errors, JWT failures, throttling,
and unhandled 500s — into the standard envelope. Internal error details are
hidden unless `DEBUG=True`.

### Request tracing

Every response carries an `X-Request-ID` header (incoming value is honored).
The same ID prefixes every log line:

```
ERROR 2026-08-21 08:12:47 [b65e4f6b166f49a4b6dd5cc8da2773e5] common.exceptions — Unhandled exception...
```

Send the header from clients to correlate failures end-to-end.

---

## Theming & styling

The frontend uses **SCSS** with a token-based theme system:

- `frontend/src/app/globals.scss` — all design tokens (colors, borders, shadows)
  for the light theme plus `[data-theme='dark']` overrides. Change values here to
  re-brand the entire UI.
- `frontend/src/styles/mixins.scss` — shared mixins (cards, buttons, inputs,
  brand mark) consumed by every CSS module via `@use`.
- The **ThemeToggle** component (landing nav, auth cards, dashboard topbar)
  switches light/dark; the choice persists in `localStorage` and is applied
  before first paint (no flash).

## Design patterns

The codebase leans on well-known patterns rather than inventing structure.
A quick map of where each one lives:

### Backend (Django / DRF)

| Pattern | Where | Notes |
|---|---|---|
| Layered MVT | whole backend | Models → Serializers → Views → URLs; config isolated in `config/` |
| Active Record | `accounts/models.py` | Django ORM models persist themselves |
| Observer (pub/sub) | `accounts/signals.py` | `post_save` signal auto-creates `UserProfile` |
| Template Method | `common/exceptions.py` | `AppException` base defines `status_code`/`default_message`; subclasses override only what differs |
| Chain of Responsibility | `custom_exception_handler` | AppException → DRF errors → unhandled 500; each stage handles or passes through |
| Facade | `common/responses.py` | `success_response` / `error_response` hide envelope construction from views |
| Adapter | same handler | DRF/Django error payloads re-wrapped into the standard envelope |
| Strategy | throttling & auth | Pluggable throttle classes (`AuthRateThrottle.get_rate()`), configurable auth backends |
| DTO + Validator | `accounts/serializers.py` | Serializers validate input and shape output without exposing models directly |
| Factory Method | `common/captcha.py` | `generate_captcha()` encapsulates challenge creation |
| Intercepting filter | `common/middleware.py` | Request-ID injection + log correlation |

### Frontend (Next.js)

| Pattern | Where | Notes |
|---|---|---|
| Provider / Context state | `dashboard/layout.tsx` | `DashboardContext` + `useDashboard()` hook |
| Facade | `lib/api.ts` | `apiFetch()` wraps fetch, envelope unwrap, token refresh, typed errors |
| Composition | all pages | Small reusable components (`ThemeToggle`, `PasswordField`) composed into pages |
| Presentational vs container | pages vs components | Pages own state/fetching; components render UI |
| Module pattern | `*.module.scss` | Scoped styling per component |
| Singleton (module scope) | `lib/api.ts` | One API client instance per bundle |
| Strategy via tokens | `globals.scss` | `[data-theme='dark']` swaps the palette at runtime |

### Infrastructure

- **12-Factor App** — all configuration via environment variables
  (`AUTH_THROTTLE_RATE`, `POSTGRES_*`, …).
- **Immutable deployments** — multi-stage Docker builds; `entrypoint.sh`
  orchestrates migrate/cache-table/static/superuser/seed at boot.

## Testing

```bash
cd backend
python manage.py test common accounts -v 1
```

63 tests cover: response envelope, all exception paths (400/401/403/404/409/429/500),
pagination metadata and edge cases, request-ID middleware, registration validation
(including Django password validators), login captcha (issue/solve/replay/expiry),
login/refresh flows, profile updates, and seed-command idempotency.

## Security notes

- Password validators (length, common-password, user-similarity) are enforced at
  the API layer via the registration serializer.
- Anonymous auth endpoints are rate-limited (`AUTH_THROTTLE_RATE`).
- With `DJANGO_DEBUG=False`: HSTS, SSL redirect, secure cookies, and a required
  real `SECRET_KEY` kick in; CORS locks down to `CORS_ALLOWED_ORIGINS`.
- Containers run as non-root users; secrets stay out of images via `.dockerignore`.
- JWTs rotate on refresh and old tokens are blacklisted.

## Recommended next steps

1. **Custom user model** — email-as-username via `AbstractUser` (do this before
   first production migration).
2. **django-filter** for list filtering/search/ordering.
3. **CI pipeline** running the test suite + lint (`ruff`) on every push.
