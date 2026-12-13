# URL Shortener & Click Analytics API

![CI Tests](https://github.com/AnarNurayev0/url-shortener/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)

A high-performance URL shortening and click analytics REST API built with **FastAPI**, **SQLModel**, **PostgreSQL**, and **Redis**. Designed with cache-aside redirects, background click tracking, privacy-preserving IP hashing, and Redis-backed rate limiting.

---

## Features

- **URL Shortening & Custom Aliases:** Generate unique short codes automatically or specify custom aliases with optional expiration timestamps.
- **Low-Latency Redirects (Cache-Aside):** Uses Redis caching (`link_sender:{code}`) with automatic TTL calculation based on link expiration, plus immediate cache invalidation on deletion.
- **Asynchronous Click Analytics:** Records click metadata (`ip_hash`, `country_code`, `user_agent`, `referrer`) via FastAPI `BackgroundTasks` without blocking redirect responses.
- **Privacy-First IP Hashing:** Hashes client IP addresses with HMAC-SHA256 before persistence instead of storing raw IPs.
- **Sliding-Window Rate Limiting:** Protects link creation, lookup, and redirect endpoints using Redis-backed rate limit dependencies (`429 Too Many Requests` with `Retry-After` headers).
- **Soft Delete Lifecycle:** Deactivates links safely via `is_active` flags while returning `410 Gone` for deactivated or expired links.
- **Database Migrations & CI:** Managed with Alembic migrations and verified automatically on every push via GitHub Actions (`pytest`).

---

## Tech Stack

- **Framework:** FastAPI, Uvicorn
- **ORM & Migrations:** SQLModel, SQLAlchemy, Alembic
- **Database & Cache:** PostgreSQL 16, Redis 7
- **Testing & CI:** Pytest, FastAPI `TestClient`, GitHub Actions
- **Containerization:** Docker, Docker Compose

---

## Project Structure

```text
url-shortener/
├── .github/workflows/   # GitHub Actions CI pipeline
├── alembic/             # Database migration scripts
├── app/                 # FastAPI app entry point, DB engine, and settings
├── models/              # SQLModel database models (Link, Click)
├── routers/             # API route handlers (links, redirects)
├── schemas/             # Pydantic request/response schemas
├── services/            # Business logic (Redis, rate limiter, analytics, geo, hashing)
├── tests/               # Pytest integration test suite
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/AnarNurayev0/url-shortener.git
cd url-shortener
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and adjust the values if needed:

```bash
cp .env.example .env
```

Example configuration:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/url_shortener
REDIS_URL=redis://localhost:6379/0
BASE_URL=http://localhost:8000/v1
IP_HASH_SECRET=change-this-to-a-strong-secret-key
```

---

### Option A: Run with Docker Compose (Recommended)

Start the FastAPI service, PostgreSQL, and Redis containers with a single command:

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000`, and interactive Swagger documentation at `http://localhost:8000/docs`.

---

### Option B: Run Locally (Without Docker for App)

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

4. **Start the development server:**
   ```bash
   uvicorn app.main:app --reload
   ```

---

## API Endpoints

| Method | Endpoint | Description | Rate Limit |
| :--- | :--- | :--- | :--- |
| `POST` | `/v1/links/` | Create a shortened URL (optional custom alias / expiration) | 10 req / 60s |
| `GET` | `/v1/links/{id}` | Retrieve link metadata by ID | 50 req / 60s |
| `DELETE` | `/v1/links/{id}` | Soft-delete a link and invalidate its Redis cache | — |
| `GET` | `/v1/links/{id}/stats` | Get total click count for a link | — |
| `GET` | `/v1/links/{id}/stats/daily` | Get daily click counts grouped by date | — |
| `GET` | `/v1/links/{id}/stats/referrers` | Get click breakdown by HTTP referrer (`Direct` fallback) | — |
| `GET` | `/v1/links/{id}/stats/user_agent` | Get click breakdown by device type (`Desktop`, `Mobile`, `Tablet`, `Unknown`) | — |
| `GET` | `/v1/{code}` | Redirect to the target URL (`302`) and record click analytics | 100 req / 60s |

### Example Request

**Create a short link:**
```bash
curl -X POST "http://localhost:8000/v1/links/" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.python.org",
    "alias": "py"
  }'
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "code": "py",
  "url": "https://www.python.org",
  "short_url": "http://localhost:8000/v1/py",
  "is_active": true,
  "created_at": "2026-12-13T15:00:00Z",
  "expires_at": null
}
```

---

## Running Tests

Tests run against an isolated PostgreSQL test database (`url_shortener_test`) and Redis database (`db=15`). Make sure PostgreSQL and Redis are running locally, then execute:

```bash
pytest -v
```

---

## License

This project is licensed under the [MIT License](LICENSE).