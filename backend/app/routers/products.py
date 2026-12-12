"""CRUD endpoints for products.

    POST   /products         create          (admin)
    GET    /products         list            (public; optional ?status=, ?limit=, ?offset=)
    GET    /products/{id}    read one        (public)
    PATCH  /products/{id}    partial update  (admin)
    DELETE /products/{id}    delete          (admin)

Reads are public so a future shop page can show products to everyone. Writes
require an admin token; see app/dependencies.py.

All SQL uses %s placeholders: the driver sends values separately from the
query text, so user input can never change the SQL itself (no SQL injection).
"""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.database import get_db
from app.dependencies import require_admin
from app.schemas import ProductCreate, ProductOut, ProductStatus, ProductUpdate

router = APIRouter(prefix="/products", tags=["products"])

COLUMNS = "id, name, description, price, status"

ProductId = Path(ge=1, description="Product id")

# Added to write endpoints: the request is rejected with 401/403 before the
# endpoint runs unless it carries a valid admin token.
ADMIN_ONLY = [Depends(require_admin)]


def _get_product_or_404(conn, product_id: int) -> dict:
    cursor = conn.cursor(dictionary=True)
    cursor.execute(f"SELECT {COLUMNS} FROM products WHERE id = %s", (product_id,))
    row = cursor.fetchone()
    cursor.close()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return row


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED, dependencies=ADMIN_ONLY)
def create_product(product: ProductCreate, conn=Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, description, price, status) VALUES (%s, %s, %s, %s)",
        (product.name, product.description, product.price, product.status),
    )
    conn.commit()
    new_id = cursor.lastrowid  # the AUTO_INCREMENT id MySQL just assigned
    cursor.close()
    return _get_product_or_404(conn, new_id)


@router.get("", response_model=list[ProductOut])
def list_products(
    # Named status_filter in Python to avoid clashing with fastapi's `status`
    # module; the URL still uses ?status=active.
    status_filter: ProductStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    conn=Depends(get_db),
):
    sql = f"SELECT {COLUMNS} FROM products"
    params: list = []
    if status_filter is not None:
        sql += " WHERE status = %s"
        params.append(status_filter)
    sql += " ORDER BY id LIMIT %s OFFSET %s"
    params += [limit, offset]

    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    return rows


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int = ProductId, conn=Depends(get_db)):
    return _get_product_or_404(conn, product_id)


@router.patch("/{product_id}", response_model=ProductOut, dependencies=ADMIN_ONLY)
def update_product(product: ProductUpdate, product_id: int = ProductId, conn=Depends(get_db)):
    _get_product_or_404(conn, product_id)

    # Only the fields the client actually sent, e.g. {"price": Decimal("9.99")}.
    changes = product.model_dump(exclude_unset=True)
    if changes:
        # Column names come from ProductUpdate's field names (fixed in code),
        # never from user input, so building this part with an f-string is safe.
        # The values still go through %s placeholders.
        set_clause = ", ".join(f"{column} = %s" for column in changes)
        cursor = conn.cursor()
        cursor.execute(
            f"UPDATE products SET {set_clause} WHERE id = %s",
            (*changes.values(), product_id),
        )
        conn.commit()
        cursor.close()

    return _get_product_or_404(conn, product_id)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=ADMIN_ONLY)
def delete_product(product_id: int = ProductId, conn=Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
    deleted = cursor.rowcount
    conn.commit()
    cursor.close()
    if deleted == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
