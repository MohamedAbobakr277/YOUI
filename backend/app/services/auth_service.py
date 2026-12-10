from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging
import uuid

from app.config.settings import Settings, get_settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    generate_csrf_token,
    hash_password,
    verify_password,
)
from app.models.session import SessionDocument
from app.models.user import UserDocument
from app.repositories.sessions import SessionRepository
from app.repositories.users import DuplicateEmailError, UserRepository

logger = logging.getLogger("youi.auth")

# Pre-computed Argon2 hash used to equalize timing when a login email does not exist.
_DUMMY_ARGON2_HASH = hash_password("YouiDummyTimingPassword1!")


class EmailAlreadyExistsError(Exception):
    """Raised when registering with an email that is already in use."""


class InvalidCredentialsError(Exception):
    """Raised when login email or password verification fails."""


class InactiveAccountError(Exception):
    """Raised when an inactive user attempts authentication or protected access."""


class InvalidSessionError(Exception):
    """Raised when a session token is missing, invalid, expired, or revoked."""


@dataclass(frozen=True)
class LoginResult:
    user: UserDocument
    session: SessionDocument
    access_token: str
    csrf_token: str
    max_age_seconds: int


class AuthService:
    """Authentication and session lifecycle business logic."""

    def __init__(
        self,
        user_repo: UserRepository | None = None,
        session_repo: SessionRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._users = user_repo or UserRepository()
        self._sessions = session_repo or SessionRepository()
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    async def register_user(self, email: str, password: str) -> UserDocument:
        normalized_email = email.strip().lower()
        existing = await self._users.get_by_email(normalized_email)
        if existing is not None:
            raise EmailAlreadyExistsError("An account with this email already exists.")

        password_hash = hash_password(password)
        try:
            user = await self._users.create_user(
                email=normalized_email,
                hashed_password=password_hash,
            )
        except DuplicateEmailError as exc:
            raise EmailAlreadyExistsError("An account with this email already exists.") from exc

        logger.info("Registered new user id=%s", user.id)
        return user

    async def login_user(self, email: str, password: str) -> LoginResult:
        normalized_email = email.strip().lower()
        user = await self._users.get_by_email(normalized_email)
        if user is None:
            verify_password(password, _DUMMY_ARGON2_HASH)
            raise InvalidCredentialsError("Invalid email or password.")

        if not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password.")

        if not user.is_active:
            raise InactiveAccountError("This account is inactive.")

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=self.settings.jwt_expiry_minutes)
        session_id = uuid.uuid4().hex
        jti = uuid.uuid4().hex

        session = await self._sessions.create_session(
            session_id=session_id,
            user_id=user.id,
            jti=jti,
            created_at=now,
            expires_at=expires_at,
        )
        access_token = create_access_token(
            user_id=user.id,
            session_id=session_id,
            jti=jti,
            issued_at=now,
            expires_at=expires_at,
            settings=self.settings,
        )
        csrf_token = generate_csrf_token(session_id=session_id, settings=self.settings)
        max_age_seconds = int((expires_at - now).total_seconds())

        logger.info("User logged in id=%s session_id=%s", user.id, session_id)
        return LoginResult(
            user=user,
            session=session,
            access_token=access_token,
            csrf_token=csrf_token,
            max_age_seconds=max_age_seconds,
        )

    async def logout_session(self, session_id: str) -> None:
        revoked = await self._sessions.revoke_session(session_id)
        logger.info("Logged out session_id=%s revoked=%s", session_id, revoked)

    async def get_user_by_id(self, user_id: str) -> UserDocument | None:
        return await self._users.get_by_id(user_id)

    async def validate_session_token(self, token: str) -> tuple[SessionDocument, UserDocument]:
        try:
            payload = decode_access_token(token, settings=self.settings)
        except InvalidTokenError as exc:
            raise InvalidSessionError("Authentication required.") from exc

        user_id = str(payload["sub"])
        session_id = str(payload["sid"])
        jti = str(payload["jti"])

        session = await self._sessions.get_by_session_id(session_id)
        if session is None:
            raise InvalidSessionError("Session not found.")
        if session.user_id != user_id or session.jti != jti:
            raise InvalidSessionError("Session token mismatch.")
        if not session.is_valid():
            raise InvalidSessionError("Session expired or revoked.")

        user = await self._users.get_by_id(user_id)
        if user is None:
            raise InvalidSessionError("Authenticated user not found.")

        return session, user
