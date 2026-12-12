"""Create a user from the command line (there is no sign-up page yet).

Run from backend/ with the venv active:

    python -m scripts.create_user admin@example.com            # role: admin
    python -m scripts.create_user jane@example.com --role customer

The password is asked for interactively and never shown or stored in shell history.
"""

import argparse
import getpass
import sys

from mysql.connector import errorcode
from mysql.connector.errors import IntegrityError

from app.database import connect
from app.schemas import UserRole
from app.security import hash_password

MIN_PASSWORD_LENGTH = 8


def create_user(conn, email: str, password: str, role: UserRole) -> int:
    """Insert a user and return the new id. Raises IntegrityError if the email exists."""
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (email, hashed_password, role) VALUES (%s, %s, %s)",
        (email.strip().lower(), hash_password(password), role),
    )
    conn.commit()
    user_id = cursor.lastrowid
    cursor.close()
    return user_id


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a user.")
    parser.add_argument("email")
    parser.add_argument("--role", choices=["admin", "customer"], default="admin")
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.", file=sys.stderr)
        return 1
    if getpass.getpass("Repeat password: ") != password:
        print("Passwords don't match.", file=sys.stderr)
        return 1

    conn = connect()
    try:
        user_id = create_user(conn, args.email, password, args.role)
    except IntegrityError as error:
        if error.errno == errorcode.ER_DUP_ENTRY:
            print(f"A user with email {args.email} already exists.", file=sys.stderr)
            return 1
        raise
    finally:
        conn.close()

    print(f"Created {args.role} user #{user_id}: {args.email.strip().lower()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
