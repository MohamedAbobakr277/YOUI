from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config.settings import get_settings

bearer = HTTPBearer(auto_error=False)


def optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    x_user_id: str | None = Header(default=None),
) -> str | None:
    if credentials is None:
        return (x_user_id or "demo-user").strip()
    secret = get_settings().jwt_secret
    if not secret:
        raise HTTPException(503, "Configure YOUI_JWT_SECRET to enable authenticated conversations.")
    try:
        payload = jwt.decode(credentials.credentials, secret, algorithms=["HS256"],
                             options={"require": ["sub", "exp"]})
        if not isinstance(payload["sub"], str) or not payload["sub"]:
            raise jwt.InvalidTokenError()
        return payload["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired access token.") from None


def current_user(user_id: Annotated[str | None, Depends(optional_user)]) -> str:
    if user_id is None:
        raise HTTPException(401, "A bearer access token is required.")
    return user_id
