from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.dependencies.auth import (
    get_auth_service,
    get_current_session,
    get_current_user,
    verify_csrf_protection,
)
from app.api.middleware.rate_limit import rate_limit_auth
from app.config.settings import get_settings
from app.core.security import clear_auth_cookies, set_auth_cookies
from app.db.mongodb import DatabaseConnectionError
from app.models.session import SessionDocument
from app.models.user import UserDocument
from app.repositories.users import RepositoryError
from app.schemas.auth import (
    AuthMessageResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)
from app.services.auth_service import (
    AuthService,
    EmailAlreadyExistsError,
    InactiveAccountError,
    InvalidCredentialsError,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth("register"))],
)
async def register(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    try:
        user = await auth_service.register_user(
            email=str(payload.email),
            password=payload.password,
        )
    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": {
                    "code": "EMAIL_ALREADY_EXISTS",
                    "message": "An account with this email already exists.",
                }
            },
        )
    except (RepositoryError, DatabaseConnectionError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "DATABASE_UNAVAILABLE",
                    "message": "Unable to complete registration right now.",
                }
            },
        )
    return UserResponse.from_user_doc(user)


@router.post(
    "/login",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limit_auth("login"))],
)
async def login(
    payload: LoginRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    settings = get_settings()
    try:
        result = await auth_service.login_user(
            email=str(payload.email),
            password=payload.password,
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "Invalid email or password.",
                }
            },
        )
    except InactiveAccountError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": {
                    "code": "ACCOUNT_INACTIVE",
                    "message": "User account is inactive.",
                }
            },
        )
    except (RepositoryError, DatabaseConnectionError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "DATABASE_UNAVAILABLE",
                    "message": "Unable to complete login right now.",
                }
            },
        )

    set_auth_cookies(
        response,
        access_token=result.access_token,
        csrf_token=result.csrf_token,
        max_age_seconds=result.max_age_seconds,
        settings=settings,
    )
    return UserResponse.from_user_doc(result.user)


@router.post(
    "/logout",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_200_OK,
)
async def logout(
    response: Response,
    session: SessionDocument = Depends(get_current_session),
    _: None = Depends(verify_csrf_protection),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthMessageResponse:
    settings = get_settings()
    try:
        await auth_service.logout_session(session.session_id)
    except (RepositoryError, DatabaseConnectionError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "DATABASE_UNAVAILABLE",
                    "message": "Unable to complete logout right now.",
                }
            },
        )

    clear_auth_cookies(response, settings=settings)
    return AuthMessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def get_me(
    current_user: UserDocument = Depends(get_current_user),
) -> UserResponse:
    return UserResponse.from_user_doc(current_user)
