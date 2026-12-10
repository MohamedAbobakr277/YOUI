from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import secrets
import hashlib
from jose import JWTError, jwt
from app.models.user import UserCreate, UserResponse
from app.repositories.users import UserRepository
from app.repositories.sessions import SessionRepository
from app.config.settings import get_settings


class AuthService:
    def __init__(self):
        self.user_repo = UserRepository()
        self.session_repo = SessionRepository()
        self.settings = get_settings()

    def hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str, password_hash: str) -> bool:
        return hashlib.sha256(password.encode()).hexdigest() == password_hash

    def create_access_token(self, data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=self.settings.jwt_access_token_expire_minutes)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, self.settings.jwt_secret, algorithm=self.settings.jwt_algorithm)
        return encoded_jwt

    def decode_access_token(self, token: str) -> Optional[dict]:
        try:
            payload = jwt.decode(token, self.settings.jwt_secret, algorithms=[self.settings.jwt_algorithm])
            return payload
        except JWTError:
            return None

    def _doc_to_user_response(self, doc: Dict[str, Any]) -> UserResponse:
        return UserResponse(
            id=str(doc["_id"]),
            email=doc["email"],
            created_at=doc.get("created_at", datetime.utcnow()),
            is_active=doc.get("is_active", True)
        )

    async def register(self, user_data: UserCreate) -> UserResponse:
        existing_user = await self.user_repo.find_by_email(user_data.email)
        if existing_user:
            raise ValueError("Email already registered")
        
        password_hash = self.hash_password(user_data.password)
        user_doc = await self.user_repo.create(user_data, password_hash)
        return self._doc_to_user_response(user_doc)

    async def login(self, email: str, password: str) -> tuple[UserResponse, str, str]:
        user_doc = await self.user_repo.find_by_email(email)
        if not user_doc or not self.verify_password(password, user_doc.get("password_hash", "")):
            raise ValueError("Invalid email or password")
        
        if not user_doc.get("is_active", True):
            raise ValueError("Account is inactive")
        
        user_id = str(user_doc["_id"])
        access_token = self.create_access_token({"sub": user_id, "email": user_doc["email"]})
        csrf_token = secrets.token_urlsafe(32)
        
        return self._doc_to_user_response(user_doc), access_token, csrf_token

    async def get_current_user(self, user_id: str) -> Optional[UserResponse]:
        user_doc = await self.user_repo.find_by_id(user_id)
        if user_doc and user_doc.get("is_active", True):
            return self._doc_to_user_response(user_doc)
        return None

    async def logout(self, session_token: str) -> bool:
        return await self.session_repo.deactivate(session_token)
