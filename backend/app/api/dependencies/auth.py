from fastapi import Depends, HTTPException, Request, status

from app.config.settings import get_settings
from app.core.security import verify_csrf_token
from app.db.mongodb import DatabaseConnectionError
from app.models.session import SessionDocument
from app.models.user import UserDocument
from app.repositories.users import RepositoryError
from app.services.auth_service import AuthService, InvalidSessionError


def get_auth_service() -> AuthService:
    """Dependency providing the authentication service."""
    return AuthService()


def _unauthorized(code: str = "AUTHENTICATION_REQUIRED", message: str = "Authentication required.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"error": {"code": code, "message": message}},
    )


def _forbidden(code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"error": {"code": code, "message": message}},
    )


async def get_current_session(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionDocument:
    """Validate the HttpOnly JWT cookie and verify server-side session state."""
    cached_session = getattr(request.state, "_auth_session", None)
    if cached_session is not None:
        return cached_session

    settings = get_settings()
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise _unauthorized()

    try:
        session, user = await auth_service.validate_session_token(token)
    except InvalidSessionError:
        raise _unauthorized(code="INVALID_SESSION", message="Invalid, expired, or revoked session.")
    except (RepositoryError, DatabaseConnectionError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "SERVICE_UNAVAILABLE",
                    "message": "Authentication service temporarily unavailable.",
                }
            },
        )

    request.state._auth_session = session
    request.state._auth_user = user
    return session


async def get_current_user(
    request: Request,
    session: SessionDocument = Depends(get_current_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserDocument:
    """Return the authenticated, active user for the current valid session."""
    user: UserDocument | None = getattr(request.state, "_auth_user", None)
    if user is None:
        try:
            user = await auth_service.get_user_by_id(session.user_id)
        except (RepositoryError, DatabaseConnectionError):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error": {
                        "code": "SERVICE_UNAVAILABLE",
                        "message": "Authentication service temporarily unavailable.",
                    }
                },
            )
        if user is None:
            raise _unauthorized(code="INVALID_SESSION", message="Authenticated user not found.")
        request.state._auth_user = user

    if not user.is_active:
        raise _forbidden(code="ACCOUNT_INACTIVE", message="User account is inactive.")

    return user


async def require_active_user(
    current_user: UserDocument = Depends(get_current_user),
) -> UserDocument:
    """Explicit alias dependency ensuring the authenticated user is active."""
    return current_user


async def verify_csrf_protection(
    request: Request,
    session: SessionDocument = Depends(get_current_session),
) -> None:
    """Verify the signed, session-bound CSRF token on cookie-authenticated mutations."""
    settings = get_settings()
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get(settings.csrf_header_name)

    if not verify_csrf_token(
        cookie_token=cookie_token,
        header_token=header_token,
        session_id=session.session_id,
        settings=settings,
    ):
        raise _forbidden(
            code="CSRF_VALIDATION_FAILED",
            message="Missing or invalid CSRF token.",
        )
