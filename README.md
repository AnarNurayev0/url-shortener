# URL Shortener & Click Analytics API

![CI Tests](https://github.com/AnarNurayev0/url-shortener/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)

**Live:** [s-url.anarnurayev.me/docs](https://s-url.anarnurayev.me/docs)

A high-performance URL shortening and click analytics REST API built with **FastAPI**, **SQLModel**, **PostgreSQL**, and **Redis**. Designed with JWT authentication, cache-aside redirects, background click tracking, privacy-preserving IP hashing, GeoIP country detection, and Redis-backed rate limiting.

---

## Features

- **JWT Authentication & Security:** User registration (can be disabled with `ALLOW_REGISTRATION=false`) and login using OAuth2 Bearer tokens (`PyJWT`) with Argon2 password hashing (`pwdlib`).
- **URL Shortening & Custom Aliases:** Generate unique short codes automatically or specify custom aliases with optional expiration timestamps and strict URL validation (blocks private/loopback/reserved IPs, credentials, and self-redirects).
- **Low-Latency Redirects (Cache-Aside):** Uses Redis caching (`link_sender:{code}`) with automatic TTL calculation based on link expiration, plus immediate cache invalidation on deletion.
- **Asynchronous Click Analytics:** Records click metadata (`ip_hash`, `country_code`, `user_agent`, `referrer`) via FastAPI `BackgroundTasks` without blocking redirect responses.
- **Privacy-First IP Hashing:** Hashes client IP addresses with HMAC-SHA256 before persistence instead of storing raw IPs.
- **GeoIP Country Lookup:** Optional country-level tracking using a MaxMind/DB-IP `.mmdb` database (`geoip2`).
- **Sliding-Window Rate Limiting:** Protects link creation, lookup, and redirect endpoints using Redis-backed rate limit dependencies (`429 Too Many Requests` with `Retry-After` headers).
- **Soft Delete Lifecycle:** Deactivates links safely via `is_active` flags while returning `410 Gone` for deactivated or expired links.
- **Database Migrations & CI:** Managed with Alembic migrations and verified automatically on every push via GitHub Actions (`pytest`).

---

## Tech Stack

- **Framework:** FastAPI, Uvicorn
- **Authentication & Security:** PyJWT, `pwdlib` (Argon2)
- **ORM & Migrations:** SQLModel, SQLAlchemy, Alembic
- **Database & Cache:** PostgreSQL 16, Redis 7
- **GeoIP:** `geoip2`, `maxminddb`
- **Testing & CI:** Pytest, FastAPI `TestClient`, GitHub Actions
- **Containerization:** Docker, Docker Compose

---

## Project Structure

```text
url-shortener/
├── .github/workflows/   # GitHub Actions CI pipeline
├── alembic/             # Database migration scripts
├── app/                 # FastAPI entry point, DB engine, security, and settings
├── bin/                 # Heroku build hooks (GeoIP download)
├── models/              # SQLModel database models (User, Link, Click)
├── routers/             # API route handlers (auth, links, redirects)
├── schemas/             # Pydantic request/response schemas (auth, user, link)
├── services/            # Business logic (Redis, rate limiter, analytics, geo, hashing)
├── tests/               # Pytest integration test suite
├── .env.example
├── .python-version
├── Dockerfile
├── Procfile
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

Copy `.env.example` to `.env` and adjust the values as needed:

```bash
cp .env.example .env
```

> **Note:** You can generate secure random secrets for `IP_HASH_SECRET` and `JWT_SECRET_KEY` using:
>
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

Example configuration:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/url_shortener
REDIS_URL=redis://localhost:6379/0
BASE_URL=http://localhost:8000
IP_HASH_SECRET=change-this-to-a-random-secret
GEOIP_DB_PATH=data/dbip-country-lite-2026-12.mmdb
JWT_SECRET_KEY=change-this-to-a-random-secret
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
ALLOW_REGISTRATION=true
TRUST_PROXY=false
```

- `ALLOW_REGISTRATION`: set to `false` to close new sign-ups.
- `TRUST_PROXY`: set to `true` only behind a reverse proxy (e.g. Heroku). The client IP is then taken from the last `X-Forwarded-For` entry.

---

### Option A: Run with Docker Compose (Recommended)

Start the FastAPI service, PostgreSQL, and Redis containers with a single command (migrations run automatically on container startup):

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

| Method | Endpoint | Description | Auth | Rate Limit |
| :--- | :--- | :--- | :---: | :--- |
| `POST` | `/v1/auth/register` | Register a new user account | No | 10 req / 60s |
| `POST` | `/v1/auth/login` | Authenticate and obtain a JWT Bearer token | No | 10 req / 60s |
| `POST` | `/v1/links/` | Create a shortened URL (optional custom alias / expiration) | Yes | 10 req / 60s |
| `GET` | `/v1/links/{id}` | Retrieve link metadata by ID | Yes | 50 req / 60s |
| `DELETE` | `/v1/links/{id}` | Soft-delete a link and invalidate its Redis cache | Yes | — |
| `GET` | `/v1/links/{id}/stats` | Get total click count for a link | Yes | — |
| `GET` | `/v1/links/{id}/stats/daily` | Get daily click counts grouped by date | Yes | — |
| `GET` | `/v1/links/{id}/stats/referrers` | Get click breakdown by HTTP referrer (`Direct` fallback) | Yes | — |
| `GET` | `/v1/links/{id}/stats/user_agent` | Get click breakdown by device type (`Desktop`, `Mobile`, `Tablet`, `Unknown`) | Yes | — |
| `GET` | `/{code}` | Redirect to the target URL (`302`) and record click analytics | No | 100 req / 60s |

### Example Workflow

**1. Register a user:**
```bash
curl -X POST "https://s-url.anarnurayev.me/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "strongpassword123"
  }'
```

**2. Log in to get a JWT token:**
```bash
curl -X POST "https://s-url.anarnurayev.me/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=strongpassword123"
```

**Response (`200 OK`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**3. Create a short link:**
```bash
curl -X POST "https://s-url.anarnurayev.me/v1/links/" \
  -H "Authorization: Bearer <YOUR_ACCESS_TOKEN>" \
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
  "short_url": "https://s-url.anarnurayev.me/py",
  "is_active": true,
  "created_at": "2026-12-25T15:00:00Z",
  "expires_at": null,
  "user_id": 1
}
```

---

## Deployment (Heroku)

The app runs with the `Procfile` (migrations run in the release phase). `bin/post_compile` downloads the GeoIP database during the build. PostgreSQL can be hosted externally (e.g. Supabase, session pooler URL).

```bash
heroku create <app-name>
heroku addons:create heroku-redis:mini
heroku config:set DATABASE_URL="<postgres-url>" BASE_URL="https://s-url.anarnurayev.me" \
  JWT_SECRET_KEY="<random>" IP_HASH_SECRET="<random>" \
  TRUST_PROXY=true GEOIP_DB_PATH=data/dbip-country-lite.mmdb
git push heroku main
```

After creating your account, close sign-ups with `heroku config:set ALLOW_REGISTRATION=false`.

---

## Running Tests

Tests run against an isolated PostgreSQL test database (`url_shortener_test`) and Redis database (`db=15`). Make sure PostgreSQL and Redis are running locally, then execute:

```bash
pytest -v
```

---

## Attribution

[IP Geolocation by DB-IP](https://db-ip.com)

---

## License

This project is licensed under the [MIT License](LICENSE).