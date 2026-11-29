# FastAPI MySQL Web App

A product catalogue API built with FastAPI and MySQL.

## Project structure

```
fastapi-mysql-webapp/
├── app/
│   ├── __init__.py        # Marks app/ as a Python package
│   ├── main.py            # Creates the FastAPI app, opens the DB pool at startup, registers routers
│   ├── config.py          # Loads settings from .env into a typed `settings` object
│   ├── database.py        # MySQL connection pool and the `get_db` dependency
│   ├── schemas.py         # Pydantic models that validate requests and shape responses
│   └── routers/
│       ├── __init__.py    # Marks routers/ as a Python package
│       └── products.py    # CRUD endpoints for /products
├── sql/
│   └── schema.sql         # CREATE TABLE statements for the database
├── .env.example           # Template of required settings (copy to .env)
├── .env                   # Your local settings and password (git-ignored)
├── .gitignore             # Files git should not track
└── requirements.txt       # Python dependencies
```

## Prerequisites

- Python 3.13
- MySQL 8, running locally or in Docker

## Setup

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

Edit `.env` and set `DB_PORT` (for example `3307` for the Docker command above) and `DB_PASSWORD`.

**5. Create the tables**

```bash
# MySQL in Docker:
docker exec -i fastapi-mysql mysql -u root -p product_db < sql/schema.sql

# MySQL installed locally:
mysql -u root -p product_db < sql/schema.sql
```

## Run

From the project root, with the virtual environment activated:

```bash
uvicorn app.main:app --reload
```

| URL | Purpose |
|---|---|
| http://127.0.0.1:8000/docs | Interactive API docs (try every endpoint) |
| http://127.0.0.1:8000/health | Is the web server running? |
| http://127.0.0.1:8000/db-health | Can the app reach MySQL? |

Stop the server with `Ctrl+C`.

## API endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/products` | Create a product |
| GET | `/products` | List products (`?status=active\|inactive`, `?limit=`, `?offset=`) |
| GET | `/products/{id}` | Get one product |
| PATCH | `/products/{id}` | Update only the fields sent |
| DELETE | `/products/{id}` | Delete a product |

Example:

```bash
curl -X POST http://127.0.0.1:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "Pen", "description": "Blue ink", "price": 1.99}'
```

## Troubleshooting

| Error | Fix |
|---|---|
| `command not found: uvicorn` | Activate the venv: `source venv/bin/activate` |
| `No module named 'app'` or `DB_PASSWORD Field required` | Run commands from the project root, where `.env` is |
| `Can't connect to MySQL server on 'localhost:XXXX'` | MySQL isn't running, or `DB_PORT` in `.env` is wrong |
| `/products` returns 500 | The tables haven't been created; run step 5 |
