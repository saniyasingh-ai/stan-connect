"""Isolated tests for server-side authentication and session security."""

import unittest
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie

from fastapi import HTTPException, Response
from pydantic import ValidationError
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.config import settings
from app.database import Base
from app.models import AuthSession, Creator, User
from app.routes.auth import (
    current_user,
    get_current_session,
    get_current_user,
    login,
    logout,
    register,
    require_csrf,
)
from app.schemas import UserLogin, UserRegister, UserResponse
from app.seed import seed_creators
from app.services.auth import hash_session_token, verify_password


def make_request(cookies=None, headers=None, method="POST"):
    request_headers = list((headers or {}).items())
    if cookies:
        request_headers.append(
            ("cookie", "; ".join(f"{name}={value}" for name, value in cookies.items()))
        )
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": "/api/auth/test",
            "raw_path": b"/api/auth/test",
            "query_string": b"",
            "headers": [(key.lower().encode(), value.encode()) for key, value in request_headers],
            "server": ("testserver", 80),
            "client": ("testclient", 1234),
        }
    )


def cookies_from_response(response):
    cookies = SimpleCookie()
    for header in response.headers.getlist("set-cookie"):
        cookies.load(header)
    return cookies


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.assertEqual(seed_creators(self.session), 16)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def create_account(self, email="Creator@Example.com", password="a-long-test-password"):
        response = Response()
        user = register(
            UserRegister(email=email, password=password),
            response,
            self.session,
        )
        return user, response, cookies_from_response(response)

    def test_registration_normalizes_email_hashes_password_and_does_not_claim_creator(self):
        creator_count = self.session.scalar(select(func.count()).select_from(Creator))
        user, response, cookies = self.create_account()

        self.assertEqual(user.email, "creator@example.com")
        self.assertNotEqual(user.password_hash, "a-long-test-password")
        self.assertTrue(verify_password("a-long-test-password", user.password_hash))
        self.assertIsNone(user.creator_id)
        self.assertEqual(
            self.session.scalar(select(func.count()).select_from(Creator)),
            creator_count,
        )
        self.assertIn(settings.session_cookie_name, cookies)
        self.assertTrue(cookies[settings.session_cookie_name]["httponly"])
        self.assertEqual(cookies[settings.session_cookie_name]["samesite"].lower(), "none")
        self.assertIn(settings.csrf_cookie_name, cookies)
        self.assertFalse(cookies[settings.csrf_cookie_name]["httponly"])
        self.assertEqual(
            self.session.scalar(select(func.count()).select_from(AuthSession)),
            1,
        )

        safe_response = UserResponse.model_validate(user)
        self.assertFalse(hasattr(safe_response, "password_hash"))
        self.assertNotIn("password_hash", safe_response.model_dump())
        self.assertEqual(self.session.scalar(select(func.count()).select_from(Creator)), 16)
        self.assertEqual(response.status_code, 200)

    def test_duplicate_email_is_rejected(self):
        self.create_account()

        with self.assertRaises(HTTPException) as error:
            self.create_account(email="CREATOR@example.com")

        self.assertEqual(error.exception.status_code, 409)

    def test_email_and_password_inputs_are_validated(self):
        with self.assertRaises(ValidationError):
            UserRegister(email="not-an-email", password="a-long-test-password")
        with self.assertRaises(ValidationError):
            UserRegister(email="valid@example.com", password="short")
        with self.assertRaises(ValidationError):
            UserRegister(email="valid@example.com", password="x" * 129)

    def test_successful_login_creates_hashed_session_and_me_returns_safe_user(self):
        user, _, _ = self.create_account()
        response = Response()
        logged_in = login(
            UserLogin(email="CREATOR@example.com", password="a-long-test-password"),
            response,
            self.session,
        )
        cookies = cookies_from_response(response)
        raw_token = cookies[settings.session_cookie_name].value
        raw_token_hash = hash_session_token(raw_token)
        stored_session = self.session.scalar(
            select(AuthSession).where(AuthSession.token_hash == raw_token_hash)
        )

        self.assertEqual(logged_in.id, user.id)
        self.assertNotEqual(stored_session.token_hash, raw_token)
        self.assertEqual(stored_session.token_hash, raw_token_hash)
        self.assertNotEqual(stored_session.csrf_token_hash, cookies[settings.csrf_cookie_name].value)
        request = make_request(
            cookies={settings.session_cookie_name: raw_token},
            method="GET",
        )
        current_session = get_current_session(request, self.session)
        safe_user = UserResponse.model_validate(
            current_user(get_current_user(current_session))
        )
        self.assertEqual(safe_user.email, "creator@example.com")
        self.assertNotIn("password_hash", safe_user.model_dump())

    def test_login_failures_use_same_generic_message(self):
        self.create_account()
        errors = []
        for email, password in (
            ("missing@example.com", "a-long-test-password"),
            ("creator@example.com", "wrong-password-value"),
        ):
            with self.assertRaises(HTTPException) as error:
                login(UserLogin(email=email, password=password), Response(), self.session)
            self.assertEqual(error.exception.status_code, 401)
            errors.append(error.exception.detail)
        self.assertEqual(errors[0], errors[1])

    def test_me_without_session_and_with_expired_session_is_unauthorized(self):
        with self.assertRaises(HTTPException) as missing:
            get_current_session(make_request(method="GET"), self.session)
        self.assertEqual(missing.exception.status_code, 401)

        user, _, _ = self.create_account()
        expired_token = "expired-session-token"
        self.session.add(
            AuthSession(
                user_id=user.id,
                token_hash=hash_session_token(expired_token),
                csrf_token_hash=hash_session_token("expired-csrf-token"),
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
                created_at=datetime.now(timezone.utc) - timedelta(days=1),
            )
        )
        self.session.commit()
        with self.assertRaises(HTTPException) as expired:
            get_current_session(
                make_request(
                    cookies={settings.session_cookie_name: expired_token},
                    method="GET",
                ),
                self.session,
            )
        self.assertEqual(expired.exception.status_code, 401)

    def test_csrf_required_for_logout_and_logout_revokes_session(self):
        user, _, cookies = self.create_account()
        raw_token = cookies[settings.session_cookie_name].value
        csrf_token = cookies[settings.csrf_cookie_name].value
        request = make_request(
            cookies={
                settings.session_cookie_name: raw_token,
                settings.csrf_cookie_name: csrf_token,
            },
            method="POST",
        )
        auth_session = get_current_session(request, self.session)

        with self.assertRaises(HTTPException) as missing_csrf:
            require_csrf(
                make_request(cookies={settings.session_cookie_name: raw_token}),
                auth_session,
            )
        self.assertEqual(missing_csrf.exception.status_code, 403)

        with self.assertRaises(HTTPException) as wrong_csrf:
            require_csrf(
                make_request(
                    cookies={
                        settings.session_cookie_name: raw_token,
                        settings.csrf_cookie_name: csrf_token,
                    },
                    headers={"X-CSRF-Token": "wrong-token"},
                ),
                auth_session,
            )
        self.assertEqual(wrong_csrf.exception.status_code, 403)

        require_csrf(
            make_request(
                cookies={
                    settings.session_cookie_name: raw_token,
                    settings.csrf_cookie_name: csrf_token,
                },
                headers={"X-CSRF-Token": csrf_token},
            ),
            auth_session,
        )
        response = Response()
        result = logout(response, auth_session, None, self.session)
        self.assertEqual(result, {"status": "ok"})
        self.assertIsNotNone(auth_session.revoked_at)
        self.assertTrue(
            any("Max-Age=0" in header for header in response.headers.getlist("set-cookie"))
        )
        with self.assertRaises(HTTPException) as revoked:
            get_current_session(
                make_request(
                    cookies={settings.session_cookie_name: raw_token},
                    method="GET",
                ),
                self.session,
            )
        self.assertEqual(revoked.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()