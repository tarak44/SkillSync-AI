import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.organization import Organization
from app.models.user import User
from app.schemas.auth import LoginRequest, OrganizationRegistrationRequest, UserCreateRequest


def _slugify(value: str) -> str:
    lowered = value.strip().lower()
    lowered = re.sub(r"[^a-z0-9]+", "-", lowered)
    return lowered.strip("-")


class AuthService:
    def register_organization_admin(self, db: Session, payload: OrganizationRegistrationRequest) -> tuple[Organization, User, str]:
        slug = _slugify(payload.organization_slug)
        existing_org = db.scalar(select(Organization).where(Organization.slug == slug))
        if existing_org:
            raise AppException("Organization slug is already in use.", status_code=409, error_code="organization_exists")

        existing_user = db.scalar(select(User).where(User.email == payload.email))
        if existing_user:
            raise AppException("User email is already registered.", status_code=409, error_code="user_exists")

        organization = Organization(name=payload.organization_name, slug=slug)
        db.add(organization)
        db.flush()

        user = User(
            organization_id=organization.id,
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
            role="admin",
        )
        db.add(user)
        db.commit()
        db.refresh(organization)
        db.refresh(user)
        token = create_access_token(subject=user.id, organization_id=organization.id, role=user.role)
        return organization, user, token

    def create_user(self, db: Session, organization_id: str, payload: UserCreateRequest) -> User:
        existing_user = db.scalar(
            select(User).where(
                User.organization_id == organization_id,
                User.email == payload.email,
            )
        )
        if existing_user:
            raise AppException("User email already exists in this organization.", status_code=409, error_code="user_exists")

        user = User(
            organization_id=organization_id,
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
            role=payload.role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def authenticate(self, db: Session, payload: LoginRequest) -> tuple[User, str]:
        user = db.scalar(select(User).where(User.email == payload.email))
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise AppException("Invalid email or password.", status_code=401, error_code="invalid_credentials")
        if not user.is_active:
            raise AppException("User account is inactive.", status_code=403, error_code="inactive_user")

        token = create_access_token(subject=user.id, organization_id=user.organization_id, role=user.role)
        return user, token

