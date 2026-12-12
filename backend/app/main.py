from contextlib import asynccontextmanager

import mysql.connector
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import get_db, init_pool
from app.routers import auth, products

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts, before any request is handled.
    # If MySQL is unreachable or credentials are wrong, this raises and the
    # server refuses to start.
    init_pool()
    yield
    # Code after `yield` runs on shutdown. Nothing to clean up: the pool has no
    # public close method, and connections are freed when the process exits.


app = FastAPI(lifespan=lifespan)

# CORS: lets the separately hosted frontend call this API from the browser.
# Without it, the browser blocks responses to pages from other origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],  # Authorization carries the JWT
)

# Business endpoints are versioned: /api/v1/products. A future /api/v2 can
# change them without breaking clients still on v1.
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(products.router, prefix=API_PREFIX)


@app.get("/")
def get_hello():
    return {"message": "Welcome to the FastAPI MySQL web app"}


@app.get("/health")
def health_check():
    # Is the web server alive? Does not touch the database.
    return {"status": "ok"}


@app.get("/db-health")
def db_health_check(conn=Depends(get_db)):
    # Is the database reachable? Runs the cheapest possible query.
    # Plain `def` (not `async def`) because mysql-connector is blocking;
    # FastAPI runs plain `def` endpoints in a worker thread.
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
    except mysql.connector.Error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database query failed.",
        )
    return {"status": "ok", "database": "connected"}

if __name__ == '__main__':
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)