"""Demo authentication endpoints using signed HTTPOnly cookies."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User
from backend.app.schemas import LoginRequest, UserOut
from backend.app.security import (
    SESSION_COOKIE_NAME,
    create_session_token,
    get_current_user,
    record_audit,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        institution_id=user.institution_id,
        institution_name=user.institution.name if user.institution else None,
    )


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> UserOut:
    """Authenticate a demo institution staff or admin account."""
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or user.status != "active" or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_session_token(user)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 12,
        path="/",
    )
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="demo_login",
        entity_type="user",
        entity_id=user.id,
        metadata={"username": user.username},
    )
    db.commit()
    return serialize_user(user)


@router.post("/logout")
def logout(response: Response) -> dict:
    """Clear the active demo session cookie."""
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"message": "Signed out."}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated demo user's profile."""
    return serialize_user(current_user)
