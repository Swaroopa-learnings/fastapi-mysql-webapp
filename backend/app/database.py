"""MySQL connection handling.

This is the only module that knows how to connect to MySQL. The rest of the
app gets a connection by declaring the `get_db` dependency:

    @app.get("/items")
    def list_items(conn = Depends(get_db)):
        cursor = conn.cursor(dictionary=True)
        ...
"""

import mysql.connector
from fastapi import HTTPException, status
from mysql.connector import pooling
from mysql.connector.errors import PoolError

from app.config import settings

POOL_NAME = "product_pool"
POOL_SIZE = 5  # max simultaneous connections; mysql-connector allows up to 32

# One pool shared by the whole app. Created by init_pool() at startup rather
# than at import time, so importing this module never opens a connection.
_pool: pooling.MySQLConnectionPool | None = None


def init_pool() -> None:
    """Create the connection pool. Call once when the app starts.

    Connects to MySQL immediately, so a wrong password, unknown database or a
    stopped MySQL server raises an error here and the app refuses to start.
    """
    global _pool
    _pool = pooling.MySQLConnectionPool(
        pool_name=POOL_NAME,
        pool_size=POOL_SIZE,
        pool_reset_session=True,  # clear session state when a connection is reused
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )


def connect():
    """Open one standalone (non-pooled) connection.

    For command-line scripts that run outside the web app, such as
    scripts/create_user.py. The caller must close it.
    """
    return mysql.connector.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )


def get_db():
    """FastAPI dependency: lend one pooled connection to a request.

    Code before `yield` runs before the endpoint; the `finally` block always
    runs afterwards, so the connection is returned to the pool even if the
    endpoint raises an error.

    Transactions: autocommit is off. Endpoints that write data must call
    conn.commit() themselves. If the endpoint raises, uncommitted changes
    are rolled back here.
    """
    if _pool is None:
        raise RuntimeError("Database pool not initialised. Call init_pool() at startup.")

    try:
        conn = _pool.get_connection()
    except PoolError:
        # All POOL_SIZE connections are in use. This library does not wait
        # for a free one; it fails immediately, so tell the client to retry.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database busy, please try again.",
        )
    except mysql.connector.Error:
        # The pool tried to reconnect a dropped connection and failed
        # (e.g. MySQL was stopped after the app started).
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable.",
        )

    try:
        yield conn
    except Exception:
        try:
            conn.rollback()
        except mysql.connector.Error:
            pass  # connection already broken; don't hide the original error
        raise
    finally:
        conn.close()  # returns the connection to the pool; does not disconnect
