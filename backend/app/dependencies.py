"""Authentication dependencies for endpoints.

Use them like get_db:

    @router.get("/me")
    def me(user=Depends(get_current_user)): ...          # any logged-in user

    @router.post("", dependencies=[Depends(require_admin)])  # admins only
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import get_db
from app.security import InvalidTokenError, decode_access_token

# Reads the "Authorization: Bearer <token>" header. It also adds the
# "Authorize" button to /docs, where you can paste a token.
# auto_error=False so we can return our own 401 with a clear message.
_bearer_scheme = HTTPBearer(auto_error=False)

USER_COLUMNS = "id, email, role, is_active"


def _unauthorized(detail: str) -> HTTPException:
    # 401 = "who are you?": no token, bad token, or expired token.
    # The WWW-Authenticate header tells clients which scheme to use.
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    conn=Depends(get_db),
) -> dict:
    """Return the logged-in user, or respond 401."""
    if credentials is None:
        raise _unauthorized("Not authenticated")

    try:
        user_id = decode_access_token(credentials.credentials)
    except InvalidTokenError:
        raise _unauthorized("Invalid or expired token")

    # Load the user fresh on every request, so a deactivated user or a changed
    # role takes effect immediately, even if their token hasn't expired yet.
    cursor = conn.cursor(dictionary=True)
    cursor.execute(f"SELECT {USER_COLUMNS} FROM users WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()

    if user is None or not user["is_active"]:
        raise _unauthorized("Invalid or expired token")
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Return the logged-in user if they are an admin, or respond 403."""
    if user["role"] != "admin":
        # 403 = "I know who you are, but you're not allowed to do this."
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user
