from typing import Annotated

import jwt
from fastapi import Cookie, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config.settings import get_settings

bearer = HTTPBearer(auto_error=False)


def optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    access_token: str | None = Cookie(default=None),
) -> str | None:
    token = credentials.credentials if credentials else access_token
    if not token:
        return None
    settings = get_settings()
    secret = settings.jwt_secret
    if not secret:
        raise HTTPException(503, "Configure JWT_SECRET_KEY to enable authenticated conversations.")
    try:
        payload = jwt.decode(token, secret, algorithms=[settings.jwt_algorithm],
                             options={"require": ["sub", "exp"]})
        if not isinstance(payload["sub"], str) or not payload["sub"]:
            raise jwt.InvalidTokenError()
        return payload["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired access token.") from None


def current_user(user_id: Annotated[str | None, Depends(optional_user)]) -> str:
    if user_id is None:
        raise HTTPException(401, "Sign in to access this resource.")
    return user_id
