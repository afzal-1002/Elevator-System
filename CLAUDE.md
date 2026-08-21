# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Liftuj — an elevator service platform for a technician team maintaining elevators across housing co-op buildings. A resident reports a problem by picking their building and elevator (no account, no login — someone stuck in a cabin can't fumble through a signup form) and choosing a report type:

- **Emergency** ("someone is stuck") — jumps the dispatch queue; the nearest available technician is assigned immediately, regardless of their current workload.
- **Normal** (door won't close, cabin light out, weird noise, inspection due, other) — dispatched to the least-busy available technician, with distance only as a tiebreaker.

Dispatch tries a building's own dedicated technician(s) first (assigned from that building's page in the backoffice, or picked automatically — see below — `services/buildings.py::BuildingService.assign_technician`); it only falls back to the general pool above if none of them are currently eligible. Each elevator also carries an auto-generated 4-digit `code` (`models/building.py::Elevator.code`), printed alongside two QR codes on a per-building poster PDF (`services/poster.py`) meant to be taped up inside the cabin — one QR opens the portal's report form pre-filled via `?id=`, the other opens the Telegram reporting bot (`TELEGRAM_BOT_URL` env var; omitted from the poster if unset).

Adding a building's first elevator (`services/buildings.py::BuildingService._auto_assign_nearest_technician`, called from `add_elevator`) also auto-assigns the nearest eligible technician (by straight-line distance from the building) as that building's dedicated technician, if none is assigned yet — an admin can always add more or remove it afterward from the building page; a manual assignment is never overridden by this.

There is no AI anywhere in this system — dispatch is a plain nearest/least-busy rule (now including the building-technician preference above), and a report's category is just a fixed dropdown the resident picks themselves. After submitting, the resident can track their report's live status (no login — the report's own id is the tracking link) through a short status list: report received → help is coming → technician arrived → resolved.

Run via Docker Compose:

- `apps/portal` — Next.js 16 public resident-facing app (no login), http://localhost:3000
- `apps/backoffice` — Next.js 16 staff console (admin/technician login required), http://localhost:3001
- `apps/api` — FastAPI backend, http://localhost:8000
- `apps/bot` — Telegram bot, the same unauthenticated report flow as the portal but in chat (see below); only started if `TELEGRAM_BOT_TOKEN` is set, since it has nothing to poll for without one
- PostgreSQL 16

## Commands

Everything below assumes Docker is running for the stack (`make docker:up` / `./scripts/docker.ps1 up` on Windows). Local-without-Docker setup is in README.md.

```bash
make docker:up      # build, start postgres, migrate, seed, start api + both frontends
make docker:down    # stop (preserves postgres data)
make docker:clean   # asks confirmation, then removes containers/volumes/build artifacts
make migrate         # docker compose exec api alembic upgrade head
make seed            # docker compose exec api python -m app.database.seed
make test            # api pytest -q, then npm test (both frontends)
make lint             # api ruff check app tests, then npm run lint
make typecheck        # npm run typecheck, then api python -m compileall app
```

npm equivalents (from repo root, npm workspaces = `apps/portal`, `apps/backoffice`):

```bash
npm run dev:portal / dev:backoffice
npm run build:portal / build:backoffice
npm run lint            # both workspaces
npm run typecheck       # both workspaces (tsc --noEmit)
npm test                # both workspaces (vitest run)
```

Single-workspace / single-test commands:

```bash
npm run test -w portal          # or -w backoffice
npm run test -w portal -- path/to/file.test.ts
```

API tests directly (inside `apps/api`, venv or `docker compose exec api`):

```bash
pytest                          # all tests
pytest tests/test_tickets.py    # one file
pytest tests/test_tickets.py::test_name -v
ruff check app tests            # lint
python -m compileall app        # typecheck substitute (no mypy configured)
```

## Architecture

### Request flow

```
Resident browser (no login)         Staff browser (login required)
        |                                    |
   portal :3000                      backoffice :3001
        |                                    |
                    api :8000
                        |
                    postgres
```

Both frontends are separate Next.js apps (not a shared package) that talk to the API over HTTP; each has its own `lib/api.ts` (fetch wrapper). There is no shared frontend package — duplication between portal and backoffice `lib/` is intentional in this codebase.

**The portal has no login at all.** A resident's only "identity" is the ticket id returned when they submit a report — the portal stores a running list of these in `localStorage` (`lib/tracking.ts`) so "My reports" works across visits on the same device, with no server-side session. Because ticket ids are unguessable UUIDs never listed anywhere public, `GET /api/v1/tickets/track/{id}` is deliberately unauthenticated and safe to expose — see `schemas/ticket.py::TicketTrackingOut` for exactly what it's allowed to return (no phone number, no internal notes).

**The backoffice keeps full JWT-cookie auth** for staff (admin/technician), issued by `apps/api/app/security/tokens.py` and read by `apps/api/app/security/deps.py::get_current_user`. Route handlers gate access with `require_permission("<perm.code>")`, not role checks directly — see the role→permission map below.

### API layout (`apps/api/app`)

- `api/v1/` — FastAPI routers (`tickets`, `buildings` [public building/elevator browsing], `elevators` [public `by-code/{code}` QR/manual-code lookup], `admin` [buildings/elevators/building-technician assignment/poster PDF/technicians/staff CRUD + dashboard + audit log, all under `/admin`], `bot` [technician Telegram linking + on-site/resolve actions, guarded by a shared secret instead of a staff session — see the Telegram bot section below], `auth`, `users`, `files`, `health`), mounted in `api/router.py`.
- `models/` — SQLAlchemy 2 models: `identity.py` (staff `User`/roles/permissions — no citizen accounts exist), `building.py` (`Building`, `Elevator` [carries an auto-generated 4-digit `code`], `BuildingTechnician` [building↔technician dispatch preference]), `technician.py` (`Technician`, also carrying `telegram_username`/`telegram_chat_id` for assignment notifications), `ticket.py` (`Ticket` and everything ticket-lifecycle-related), `audit.py` (`AuditLog`).
- `schemas/` — Pydantic request/response models.
- `services/` — business logic, one class per concern (`ticket.py`, `dispatch.py` [building-technician-first, then nearest/least-busy selection], `status_machine.py`, `buildings.py` [also owns elevator-code generation and building↔technician assignment], `poster.py` [builds the per-building QR poster PDF], `staff.py` [also owns Telegram-username normalization], `telegram_notify.py` [pushes a technician's assignment notification straight to Telegram's API], `auth.py`, `audit.py`, `storage.py`, `image_analysis.py`). Routers call services; services own transactions and call models directly (no repository layer for this domain — it was minimal even before and isn't needed now).
- `core/` — settings (`config.py`, pydantic-settings from env), `constants.py` (roles, permissions, report/issue types, the ticket status machine — see below), `geo.py` (`haversine_meters`, used by dispatch), `errors.py` (typed `AppError` + exception handlers registered in `main.py`), `middleware.py`, `rate_limit.py`, `logging.py` (structlog).
- `security/` — password hashing (pwdlib/argon2), JWT encode/decode, cookie helpers, the `AuthContext`/`get_current_user`/`require_permission` dependency chain. Staff-only; there is no citizen registration or Google sign-in anywhere in this codebase.
- `database/` — engine/session setup, `seed.py` (dev seed data: buildings/elevators/technicians/one admin, also runs automatically on API startup when `SEED_ON_STARTUP=true`).

### Permission model

Two roles — `TECHNICIAN` and `ADMIN` — map to permission codes in `core/constants.py::ROLE_PERMISSION_MAP`. There's no department/district split to route permissions through: one technician pool services every building, so the permission set is deliberately small (`tickets.read_assigned` / `tickets.update_assigned` for technicians; everything, including `buildings.manage` / `technicians.manage` / `users.manage` / `audit.read` / `tickets.read_all` / `tickets.assign` / `tickets.manage`, for admins). Endpoints depend on `require_permission(PERM_...)`, never on role name directly.

### Ticket status machine

`core/constants.py::ALLOWED_TRANSITIONS` is the single source of truth: `SUBMITTED → {QUEUED | ASSIGNED | CANCELLED}` → `QUEUED → {ASSIGNED | CANCELLED}` → `ASSIGNED → {ON_SITE | CANCELLED}` → `ON_SITE → RESOLVED` → `RESOLVED → CLOSED`. `services/status_machine.py::TicketStatusService.assert_can_transition` enforces it and raises `AppError("INVALID_STATUS_TRANSITION", ..., 409)` on violation. Always transition ticket status through `TicketService.transition(...)` (which uses this check and records a `TicketEvent`) rather than assigning `ticket.status` directly. `core/constants.py::STATUS_TRACKING_LABEL` maps each status to the friendly wording shown on the public tracking page ("Help is coming", "Technician arrived", etc.) — see `api/v1/tickets.py::track_ticket`.

Staff-side lifecycle actions each have their own `TicketService` method: `assign_technician` (→ `ASSIGNED`), `mark_on_site` (→ `ON_SITE`), `resolve` (→ `RESOLVED`, optional note), `close` (→ `CLOSED`), `cancel` (→ `CANCELLED`, requires a reason — a false alarm or duplicate report).

### Dispatch (`services/dispatch.py::DispatchService`)

The entire routing logic, replacing what used to be an AI classification + department-routing pipeline: `select_technician(session, latitude, longitude, report_type=..., building_id=...)` first tries the reported building's own dedicated technician(s) — assigned per-building from the backoffice building page and stored in `BuildingTechnician` (`models/building.py`) — and only falls back to the full active/available/not-on-leave pool if the building has no dedicated technician or none of them are currently eligible. Within whichever pool is in play: `EMERGENCY` reports rank purely by distance (nearest wins, regardless of workload — "jump the queue" means workload doesn't matter when someone might be stuck); `NORMAL` reports rank by open-ticket workload first, distance as a tiebreaker. Returns `None` if nobody is eligible, in which case the ticket is left `QUEUED` for a human to assign manually from the backoffice Tickets page. This runs synchronously inside the create-ticket request (`TicketService.create_ticket`) — there is no background job queue in this codebase; a resident sees the outcome (assigned or queued) the instant they submit.

### Reporting (`api/v1/tickets.py::create_ticket`)

Deliberately unauthenticated. A resident submits `building_id`, `elevator_id`, `report_type`, and — only for `NORMAL` reports — `issue_type` (one of `core/constants.py::ISSUE_TYPES`, mirrored client-side in `apps/portal/lib/issue-types.ts`) plus a short description; emergency reports need neither. An optional phone number can be left for a callback and an optional photo can be attached (`services/image_analysis.py` does basic validation — content type, dimensions, sha256 — no AI, no perceptual hashing; there's no duplicate-report detection in this system). The server re-derives the ticket's dispatch coordinates from the selected `Building` row, never from client input.

A resident who scans the QR code (or types the 4-digit `code`) on the in-cabin poster lands on `/report?id=...` and skips the building/elevator picker entirely: the portal resolves it via the unauthenticated `GET /api/v1/elevators/by-code/{code}` (`api/v1/elevators.py`) and pre-fills+locks both fields.

### Telegram bot (`apps/bot`)

The poster's second QR code opens `t.me/<bot>?start=<elevator code>`, which Telegram turns into a `/start <code>` command — the bot's entry point (`app/handlers.py::start`) resolves it the same way the portal does, via `GET /api/v1/elevators/by-code/{code}`, then walks the resident through the exact same fields as the web form using inline buttons (`🚨 Emergency` / `🔧 Normal`, then an issue-type keyboard for `NORMAL`) and plain text replies for the description, an optional photo, and an optional phone number. It's a separate small service, not a module inside `apps/api` — it talks to the API over HTTP with `httpx` exactly like the two frontends do (`API_INTERNAL_URL`), submitting to the same unauthenticated `POST /api/v1/tickets`, so a Telegram report gets identical validation and dispatch to a web one; there is no bot-specific code path on the API side for reporting. `python-telegram-bot`'s `ConversationHandler` holds the multi-step state per chat, in memory only — nothing about an in-progress report is persisted until it's actually submitted. Runs via long polling (`Application.run_polling`), so it needs no public HTTPS endpoint; only starts if `TELEGRAM_BOT_TOKEN` is set (see `scripts/docker.*`). `apps/bot/app/constants.py` mirrors `core/constants.py`'s issue types by hand, the same convention `apps/portal/lib/issue-types.ts` already follows.

**Technician side.** An admin sets a technician's Telegram handle from their backoffice profile (`Technician.telegram_username`, normalized from a bare handle/`@handle`/full `t.me` link by `services/staff.py::normalize_telegram_username`) — but Telegram gives bots no way to message someone who hasn't already started a chat with it, so a username alone isn't enough to notify anyone. The technician has to message the bot themselves at least once (plain `/start`, no code); `handlers.py::start` then matches the sender's own Telegram `@username` against that stored handle and, on a match, records `Technician.telegram_chat_id` — that's the "linking" step, and it's what unlocks notifications from then on. Changing (or clearing) a technician's username on the backoffice side clears any previously linked `telegram_chat_id` too, since it belonged to whoever the old handle pointed at.

Once linked, `services/telegram_notify.py::notify_technician_assigned` — called from `TicketService.assign_technician`, so it fires for both automatic dispatch and a manual backoffice (re)assignment — pushes a message straight to Telegram's HTTPS API (`api.telegram.org/bot<token>/sendMessage`, called directly with `httpx`; nothing routes through `apps/bot` for *sending*) with everything the technician needs to head out: report type, building name/address plus a Google Maps link built straight from its coordinates, the elevator, the description, and a callback number if one was left. It's best-effort — no linked chat, or no `TELEGRAM_BOT_TOKEN` configured, just means the send is silently skipped, and any Telegram API failure is logged and swallowed, never allowed to fail the assignment itself.

The message carries an inline "✅ I've arrived" button, and resolving from there adds a "✅ Mark resolved" button — both call back into the API through `POST /api/v1/bot/tickets/{id}/on-site` and `/resolve` (`api/v1/bot.py`), the same `TicketService.mark_on_site`/`resolve` the backoffice itself uses. That whole `/api/v1/bot/*` router (also `POST /api/v1/bot/link` for the linking step above) has no staff session to check — it's reached from an unauthenticated chat — so it's gated instead by a shared `X-Bot-Secret` header (`security/deps.py::require_bot_secret`, checked against `BOT_INTERNAL_SECRET`) and, for the two ticket-action endpoints, by resolving the technician from `chat_id` server-side and rejecting (403) if the ticket isn't actually assigned to them. These technician callback handlers are registered in `apps/bot/app/main.py` a full handler group *before* the resident `ConversationHandler`'s group — necessary because an active resident conversation in a chat would otherwise swallow any update that doesn't match its current step, even one meant for a completely unrelated handler like these.

### Migrations

`001_initial` builds its schema by calling `Base.metadata.create_all()` against the **current** ORM models (see `alembic/versions/001_initial.py`) — not a frozen historical snapshot. This is a young codebase with no production data, so when the domain changes fundamentally (as it did in the CityFix → ElevatorFix pivot), the old incremental migrations were deleted rather than patched — there was nothing to preserve. Going forward, once there's real data to protect, later migrations must go back to being additive and guarded (`sa.inspect(bind)...` existence checks before `create_table`/`add_column`/`create_index`) so they're safe to run against both a fresh database (already matches current models → no-op) and one that predates the feature they add (real upgrade) — this was CityFix's pattern (see git history for `002_ticket_review_outcomes.py` / `003_district_qr_dispatch.py` if you need a worked example of the guard style) and should be resumed as soon as there's a database worth not dropping. The Docker image's `entrypoint.sh` runs `alembic upgrade head` before starting `uvicorn`.

### Frontend conventions

- Both apps: Next.js 16 App Router, TypeScript, Tailwind CSS v4, TanStack Query for server state, Zustand for client state (backoffice's staff auth store only — the portal has no auth store).
- Portal `lib/tracking.ts` — the localStorage "my reports" list described above; `lib/issue-types.ts` — the fixed NORMAL issue-type list, kept in sync by hand with `core/constants.py::ISSUE_TYPE_LABELS`.
- `lib/api.ts` (both apps) — fetch wrapper; `lib/auth.ts` (backoffice only) — staff session store built on `/api/v1/users/me` + cookie auth.
- `lib/status.ts` (both apps) — status→label/tone maps for the ticket badges, kept in sync with `core/constants.py`'s status set; backoffice's also has `ticketActions`, a client-side mirror of which staff actions are legal for a given status.
- Color language: a deep petrol teal (`--accent`) for everything ordinary, and a warm, muted crimson (`--emergency`) used *only* for the emergency reporting path and its status badges — the UI itself should communicate urgency, not just the copy. Deliberately not stock Tailwind blue/red.
- App directories mirror site sections directly under `app/` (portal: `report/`, `reports/`, `reports/[id]/` [the live tracking page]; backoffice: `tickets/`, `buildings/`, `technicians/`, `audit-logs/`, `settings/`, `dashboard/`, `login/`, `forgot-password/`, `reset-password/`).

## Environment

Copy `.env.example` to `.env` before running anything. Key vars: `DATABASE_URL`, `JWT_SECRET` (generate a real one outside local dev), `SEED_ON_STARTUP`, `TELEGRAM_BOT_URL` (base `t.me` link for the reporting bot — the in-cabin poster's second QR code; that QR code is omitted from the PDF if left blank), `TELEGRAM_BOT_TOKEN` (from @BotFather; required for `apps/bot` to start at all, and read by the api too so it can push technician assignment notifications directly over Telegram's API), `BOT_INTERNAL_SECRET` (any random string, shared between the api and bot services — guards the technician-facing `/api/v1/bot/*` endpoints, which have no staff session to check).

## Seeded dev accounts

Password for every seeded staff account: `ElevatorFix!dev`. Accounts: `admin@elevatorfix.local` (ADMIN), and five technicians (`marek.tech@elevatorfix.local`, `ola.tech@elevatorfix.local`, `piotr.tech@elevatorfix.local`, `kasia.tech@elevatorfix.local`, `tomek.tech@elevatorfix.local`) spread across Warsaw with home coordinates for dispatch testing — two of them (`marek.tech`, `ola.tech`, `kasia.tech`) also carry a `specialty` string as an example of the optional field. Also seeded: 6 housing co-op buildings (1–2 elevators each) and one sample resolved ticket.
