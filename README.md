# FastAPI MySQL Web App

A product catalogue app: a FastAPI + MySQL backend API and a separate HTML/CSS/JS frontend.

```
Browser ──loads page──► frontend (static files, :5500)
   └─────fetch JSON──► backend API (FastAPI, :8000/api/v1) ──► MySQL
```

The frontend and backend run, and later deploy, independently. The backend allows the frontend's
address through CORS (`CORS_ORIGINS` in `backend/.env`).

## Project structure

```
fastapi-mysql-webapp/
├── backend/
│   ├── app/
│   │   ├── __init__.py        # Marks app/ as a Python package
│   │   ├── main.py            # Creates the FastAPI app: DB pool at startup, CORS, routers under /api/v1
│   │   ├── config.py          # Loads settings from .env into a typed `settings` object
│   │   ├── database.py        # MySQL connection pool and the `get_db` dependency
│   │   ├── security.py        # Password hashing (Argon2) and JWT create/verify: no FastAPI, no DB
│   │   ├── dependencies.py    # `get_current_user` / `require_admin`: turn the Bearer token into a user, or 401/403
│   │   ├── schemas.py         # Pydantic models that validate requests and shape responses
│   │   └── routers/
│   │       ├── __init__.py    # Marks routers/ as a Python package
│   │       ├── auth.py        # /api/v1/auth/login and /api/v1/auth/me
│   │       └── products.py    # CRUD endpoints for /api/v1/products (writes are admin-only)
│   ├── scripts/
│   │   └── create_user.py     # Command-line tool to create users (no sign-up page yet)
│   ├── sql/
│   │   └── schema.sql         # CREATE TABLE statements for the database
│   ├── .env.example           # Template of required settings (copy to .env)
│   ├── .env                   # Your local settings and password (git-ignored)
│   └── requirements.txt       # Python dependencies
├── frontend/
│   ├── index.html             # Product admin page (requires login)
│   ├── login.html             # Sign-in page
│   ├── css/styles.css         # Styling (colours and spacing set at the top)
│   └── js/
│       ├── config.js          # API address, currency, page size: the only file that changes per environment
│       ├── auth.js            # Token storage (localStorage) and login/logout redirects
│       ├── api.js             # The only file that calls the backend: adds the token, handles errors and 401s
│       ├── login.js           # Login page logic
│       └── app.js             # Product page logic: form, table, edit/delete, filter, paging
├── .gitignore                 # Files git should not track
└── README.md
```

## Prerequisites

- Python 3.13
- MySQL 8, running locally or in Docker
- A modern browser

## Backend setup

All commands in this section run from `backend/`.

```bash
cd backend
```

**1. Create and activate a virtual environment**

```bash
python3 -m venv venv
source venv/bin/activate
```

**2. Install dependencies**

```bash
python -m pip install -r requirements.txt
```

**3. Start MySQL** (skip if you already have MySQL running)

```bash
docker run -d --name fastapi-mysql \
  -e MYSQL_ROOT_PASSWORD=<your-password> \
  -e MYSQL_DATABASE=product_db \
  -p 3307:3306 mysql:8
```

This makes MySQL available on `localhost:3307`.

**4. Configure the app**

```bash
cp .env.example .env
```

Edit `.env` and set:
- `DB_PORT` (for example `3307` for the Docker command above) and `DB_PASSWORD`
- `JWT_SECRET_KEY`: generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`

**5. Create the tables**

```bash
# MySQL in Docker:
docker exec -i fastapi-mysql mysql -u root -p product_db < sql/schema.sql

# MySQL installed locally:
mysql -u root -p product_db < sql/schema.sql
```

**6. Create an admin user**

```bash
source venv/bin/activate
python -m scripts.create_user you@example.com              # asks for a password (min. 8 characters)
python -m scripts.create_user someone@example.com --role customer
```

## Run

Use two terminals: one for the backend, one for the frontend.

**Terminal 1: backend API**

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

**Terminal 2: frontend**

```bash
cd frontend
python3 -m http.server 5500
```

Open **http://localhost:5500** and sign in with the user from step 6.

| URL | Purpose |
|---|---|
| http://localhost:5500 | Frontend (product admin page) |
| http://127.0.0.1:8000/docs | Interactive API docs (try every endpoint) |
| http://127.0.0.1:8000/health | Is the API server running? |
| http://127.0.0.1:8000/db-health | Can the API reach MySQL? |

Stop either server with `Ctrl+C`.

## Configuration

| Setting | Where | Purpose |
|---|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | `backend/.env` | MySQL connection |
| `CORS_ORIGINS` | `backend/.env` | Comma-separated frontend addresses allowed to call the API |
| `JWT_SECRET_KEY` | `backend/.env` | Signs login tokens. Required, at least 32 characters, never commit it |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `backend/.env` | How long a login lasts (default 30) |
| `API_BASE_URL` | `frontend/js/config.js` | Where the frontend sends API requests |
| `CURRENCY`, `LOCALE`, `PAGE_SIZE` | `frontend/js/config.js` | Price display (EUR) and products per page |

If you serve the frontend from a different address or port, add it to `CORS_ORIGINS` and restart the backend.

## API endpoints

All business endpoints are versioned under `/api/v1`.

| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/api/v1/auth/login` | public | Email + password → access token |
| GET | `/api/v1/auth/me` | logged in | The user the token belongs to |
| GET | `/api/v1/products` | public | List products (`?status=active\|inactive`, `?limit=`, `?offset=`) |
| GET | `/api/v1/products/{id}` | public | Get one product |
| POST | `/api/v1/products` | admin | Create a product |
| PATCH | `/api/v1/products/{id}` | admin | Update only the fields sent |
| DELETE | `/api/v1/products/{id}` | admin | Delete a product |

Protected endpoints need the header `Authorization: Bearer <token>`. Missing, invalid or expired
token → `401`. Logged in but not an admin → `403`.

Example:

```bash
# 1. Log in and keep the token
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "your-password"}' | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# 2. Use it
curl -X POST http://127.0.0.1:8000/api/v1/products \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Pen", "description": "Blue ink", "price": "1.99"}'
```

In `/docs`, call `/auth/login`, copy the `access_token`, click **Authorize** and paste it.

## Troubleshooting

| Error | Fix |
|---|---|
| `command not found: uvicorn` | Activate the venv: `source venv/bin/activate` (inside `backend/`) |
| `No module named 'app'` or `DB_PASSWORD Field required` | Run backend commands from `backend/`, where `.env` is |
| `Can't connect to MySQL server on 'localhost:XXXX'` | MySQL isn't running, or `DB_PORT` in `.env` is wrong |
| API returns 500 on `/api/v1/products` | The tables haven't been created; run step 5 |
| Page says "Cannot reach the API" | Backend not running, or the page's address is missing from `CORS_ORIGINS` (check the browser console) |
| `JWT_SECRET_KEY Field required` on startup | Add `JWT_SECRET_KEY` to `backend/.env` (setup step 4) |
| Can't sign in with a user you know exists | Create users with `scripts/create_user.py` (setup step 6), and check `is_active` |
| API returns 403 "Admin privileges required" | The user is a `customer`. Writes need an `admin` user |
| Page is blank, console shows a CORS or module error | Open the page through `http://localhost:5500`, not by double-clicking `index.html` (`file://` doesn't work) |
