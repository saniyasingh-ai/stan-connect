"""Account registration, login, logout, and current-user endpoints."""

import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.database import get_db
from app.models import AuthSession, Creator, User
from app.schemas import UserLogin, UserRegister, UserResponse
from app.services.auth import hash_password, hash_session_token, new_session_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_auth_cookies(
    response: Response,
    session_token: str,
    csrf_token: str,
    max_age: int,
) -> None:
    cookie_options = {
        "secure": settings.session_cookie_secure,
        "samesite": "none",
        "path": "/",
        "max_age": max_age,
    }
    response.set_cookie(
        key=settings.session_cookie_name,
        value=session_token,
        httponly=True,
        **cookie_options,
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        **cookie_options,
    )


def _create_session(db: Session, user: User) -> tuple[str, str, AuthSession]:
    now = datetime.now(timezone.utc)
    session_token = new_session_token()
    csrf_token = new_session_token()
    auth_session = AuthSession(
        user=user,
        token_hash=hash_session_token(session_token),
        csrf_token_hash=hash_session_token(csrf_token),
        created_at=now,
        expires_at=now + timedelta(hours=settings.session_ttl_hours),
    )
    db.add(auth_session)
    return session_token, csrf_token, auth_session


def _new_auth_session(db: Session, user: User, response: Response) -> None:
    session_token, csrf_token, auth_session = _create_session(db, user)
    db.add(auth_session)
    db.commit()
    _set_auth_cookies(
        response,
        session_token,
        csrf_token,
        settings.session_ttl_hours * 60 * 60,
    )


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    payload: UserRegister,
    response: Response,
    db: Session = Depends(get_db),
):
    """Create an account without linking or claiming an existing creator."""
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        creator_id=None,
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
        _new_auth_session(db, user, response)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with that email already exists.",
        ) from error
    db.refresh(user)
    return user


@router.post("/login", response_model=UserResponse)
def login(
    payload: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
):
    """Verify credentials and issue an opaque server-side session cookie."""
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active or not verify_password(
        payload.password,
        user.password_hash if user is not None else _DUMMY_PASSWORD_HASH,
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    _new_auth_session(db, user, response)
    db.refresh(user)
    return user


def _dummy_password_hash() -> str:
    return hash_password(secrets.token_urlsafe(32))


_DUMMY_PASSWORD_HASH = _dummy_password_hash()


def get_current_session(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthSession:
    """Load a non-revoked, unexpired session from the HttpOnly cookie."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise HTTPException(status_code=401, detail="Authentication required.")

    auth_session = db.scalar(
        select(AuthSession)
        .options(selectinload(AuthSession.user))
        .where(
            AuthSession.token_hash == hash_session_token(raw_token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(timezone.utc),
        )
    )
    if auth_session is None or not auth_session.user.is_active:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return auth_session


def get_current_user(
    auth_session: AuthSession = Depends(get_current_session),
) -> User:
    return auth_session.user


def get_current_creator(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Creator:
    """Resolve the creator linked to the authenticated account."""
    if user.creator_id is None:
        raise HTTPException(
            status_code=403,
            detail="Your account is not linked to a creator profile. Link a creator profile before using this action.",
        )
    creator = db.get(Creator, user.creator_id)
    if creator is None:
        raise HTTPException(
            status_code=403,
            detail="Your account is not linked to an available creator profile.",
        )
    return creator


def require_csrf(
    request: Request,
    auth_session: AuthSession = Depends(get_current_session),
) -> None:
    """Validate the readable CSRF cookie and matching request header."""
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get("X-CSRF-Token")
    if (
        not cookie_token
        or not header_token
        or not hmac.compare_digest(cookie_token, header_token)
        or not hmac.compare_digest(
            hash_session_token(header_token), auth_session.csrf_token_hash
        )
    ):
        raise HTTPException(status_code=403, detail="CSRF validation failed.")


@router.get("/me", response_model=UserResponse)
def current_user(user: User = Depends(get_current_user)):
    """Return safe information for the authenticated account."""
    return user


@router.post("/logout")
def logout(
    response: Response,
    auth_session: AuthSession = Depends(get_current_session),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    """Revoke the current session after CSRF validation and clear its cookies."""
    auth_session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="none",
    )
    response.delete_cookie(
        key=settings.csrf_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=False,
        samesite="none",
    )
    return {"status": "ok"}