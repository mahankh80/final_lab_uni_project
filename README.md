# Service Booking and Management System

A production-style **Service Booking and Management System** built as a university final project, designed to scale into a commercial product.

- **Backend API:** English (REST + OpenAPI)
- **Frontend UI:** Persian (RTL) — see `frontend/`
- **Roles:** Admin, Service Provider, Customer

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| API | FastAPI, Pydantic v2, Uvicorn |
| Database | PostgreSQL, SQLAlchemy 2.0 (async), Alembic |
| Auth | JWT (access + refresh), Passlib (bcrypt) |
| Frontend | Next.js, Tailwind CSS, shadcn/ui |

---

## Architecture

Feature-based clean architecture. Business logic lives in **services**, never in routers.

```
app/
├── api/v1/          # API router aggregation
├── core/            # Config, database, security, enums, exceptions
├── models/          # SQLAlchemy ORM models
├── schemas/         # Pydantic Create / Update / Response DTOs
├── repositories/    # Data access layer
├── services/        # Business logic
├── routers/         # HTTP endpoints (thin controllers)
├── utils/           # Shared helpers & FastAPI dependencies
├── main.py          # Application factory
alembic/             # Database migrations
tests/               # Unit tests
static/              # Static assets
uploads/             # User-uploaded files
```

### Design principles

- **SOLID** — single-responsibility services and repositories
- **DRY** — shared base model, repository, response wrapper
- **Dependency injection** — FastAPI `Depends()` + service constructors
- **Type hints** everywhere

---

## Domain Models

| Entity | Description |
|--------|-------------|
| `User` | Account with `full_name`, email, phone, avatar, roles |
| `ProviderProfile` | Provider-specific profile |
| `CustomerProfile` | Customer-specific profile |
| `ServiceCategory` | Service categories (seeded) |
| `Service` | Bookable services with price, duration, slug |
| `WorkingDay` / `WorkingPeriod` | Provider availability |
| `TimeSlot` | Generated bookable slots |
| `Booking` | Reservation with state machine |
| `Payment` | Payment records linked to bookings |
| `Review` | Customer reviews after completed bookings |
| `Notification` | In-app notifications per user |

All entities use UUID primary keys and `created_at` / `updated_at` timestamps. Soft delete is applied where appropriate.

---

## API Response Format

**Success:**

```json
{
  "success": true,
  "message": "Success",
  "data": { },
  "errors": null
}
```

**Error:**

```json
{
  "success": false,
  "message": "Resource not found.",
  "data": null,
  "errors": { "field": "email" }
}
```

Paginated lists wrap items inside `data`:

```json
{
  "success": true,
  "message": "Success",
  "data": {
    "items": [],
    "total": 0,
    "page": 1,
    "size": 20,
    "pages": 0
  }
}
```

---

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Node.js 20+ (for frontend)

### 1. Clone and create virtual environment

```bash
cd final
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` — at minimum set:

- `DATABASE_URL` — PostgreSQL connection string
- `SECRET_KEY` — long random string for JWT signing

### 4. Create database

```sql
CREATE DATABASE service_booking_db;
```

---

## Migrations

Migration chain:

```
001_auth_users → … → 006_provider_social_links → 007_booking_slot_partial_unique
```

Run all migrations:

```bash
alembic upgrade head
```

Create a new migration after model changes:

```bash
alembic revision --autogenerate -m "describe_change"
alembic upgrade head
```

Rollback one step:

```bash
alembic downgrade -1
```

### Demo data (presentation)

After migrations, seed demo accounts, services, schedule, and slots:

```bash
python scripts/seed_demo_data.py
```

Demo credentials (password `Demo1234!` for all):

| Role | Email |
|------|-------|
| Customer | customer@example.com |
| Provider | provider@example.com |
| Admin | admin@example.com |

---

## Run

### Backend

```bash
# Development
python run.py

# Or directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API: http://localhost:8000/api/v1
- Swagger docs: http://localhost:8000/docs
- Health check: http://localhost:8000/api/v1/health

### Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Frontend: http://localhost:3000

---

## Tests

```bash
pytest
```

---

## Main API Modules

| Module | Prefix | Description |
|--------|--------|-------------|
| Auth | `/auth` | Register, login, refresh, logout |
| Users | `/users` | Profile, change password |
| Categories | `/categories` | List active categories |
| Services | `/services` | CRUD, search, reviews |
| Bookings | `/bookings` | Customer booking workflow |
| Payments | `/payments` | Simulated online payment |
| Reviews | `/reviews` | Submit and list reviews |
| Notifications | `/notifications` | User notifications |
| Provider | `/provider` | Schedule, slots, bookings |
| Admin | `/admin` | Oversight endpoints |

---

## Security

- Passwords hashed with bcrypt — never returned in API responses
- JWT access tokens (short-lived) + refresh tokens (stored hashed in DB)
- Role-based access control via dependency injection
- Email uniqueness enforced at database level
- CORS configured via environment variables

---

## Project Structure (Full Tree)

```
final/
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 001_auth_users.py
│       ├── 002_service_catalog.py
│       ├── 003_scheduling_engine.py
│       ├── 004_bookings.py
│       └── 005_payments_reviews_notifications.py
├── alembic.ini
├── app/
│   ├── api/v1/router.py
│   ├── core/
│   ├── models/
│   ├── repositories/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── utils/
│   └── main.py
├── frontend/                 # Next.js Persian RTL UI
├── static/
├── tests/
├── uploads/
├── .env.example
├── pytest.ini
├── requirements.txt
├── run.py
└── README.md
```

---

## License

University final project — free to extend for commercial use.
