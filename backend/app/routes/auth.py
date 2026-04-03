from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_auth_service, get_current_user, require_roles
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    OrganizationRegistrationRequest,
    OrganizationResponse,
    UserCreateRequest,
    UserResponse,
)
from app.services.auth import AuthService


router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register-admin", status_code=status.HTTP_201_CREATED)
def register_admin(
    payload: OrganizationRegistrationRequest,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
):
    organization, user, token = auth_service.register_organization_admin(db, payload)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
        "organization": OrganizationResponse.model_validate(organization),
    }


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    user, token = auth_service.authenticate(db, payload)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(require_roles("admin")),
) -> UserResponse:
    user = auth_service.create_user(db, current_user.organization_id, payload)
    return UserResponse.model_validate(user)


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)

