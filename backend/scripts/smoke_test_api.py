"""Safe end-to-end smoke test for the deployed Stan Connect API.

Defaults to localhost. To target production, explicitly set:
  STAN_API_BASE_URL=https://stan-connect-api-2026.onrender.com
  STAN_ALLOW_PRODUCTION=YES
  STAN_TEST_PASSWORD=<unique password, at least 12 characters>

Run from backend/:
  python scripts/smoke_test_api.py

The script creates one synthetic test account and one synthetic creator profile.
It does not use or modify any existing account/profile. The account remains in
the database after the test; use a disposable email address.
"""
from __future__ import annotations

import os
import sys
import uuid

import httpx


BASE_URL = os.getenv("STAN_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
PASSWORD = os.getenv("STAN_TEST_PASSWORD", "")
IS_PRODUCTION = "onrender.com" in BASE_URL.lower()


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"PASS: {message}")


def main() -> int:
    if IS_PRODUCTION and os.getenv("STAN_ALLOW_PRODUCTION") != "YES":
        print("Refusing production run. Set STAN_ALLOW_PRODUCTION=YES explicitly.")
        return 2
    if len(PASSWORD) < 12:
        print("Set STAN_TEST_PASSWORD to a disposable password of at least 12 characters.")
        return 2

    unique = uuid.uuid4().hex[:10]
    email = f"stan-smoke-{unique}@example.com"
    username = f"stan_smoke_{unique}"
    profile = {
        "name": "Stan Connect Smoke Test",
        "username": username,
        "city": "Gurugram",
        "locality": "Test locality",
        "niche": "Self-improvement",
        "platform": "Instagram",
        "follower_count": 500,
        "bio": "Synthetic profile created by the Stan Connect API smoke test.",
        "collaboration_goals": "Meet local creators, Make content together",
        "availability": "Flexible",
        "content_style": "Educational, Storytelling",
    }

    with httpx.Client(base_url=BASE_URL, timeout=45.0, follow_redirects=True) as client:
        health = client.get("/health")
        check(health.status_code == 200, "backend health endpoint responds")

        registration = client.post(
            "/api/auth/register",
            json={"email": email, "password": PASSWORD},
        )
        check(registration.status_code == 201, "synthetic demo account registers")
        check("stan_session" in client.cookies, "session cookie is set")
        check("stan_csrf" in client.cookies, "CSRF cookie is set")

        csrf = client.cookies.get("stan_csrf")
        check(bool(csrf), "CSRF token is available to the test client")
        headers = {"X-CSRF-Token": csrf}

        me = client.get("/api/auth/me")
        check(me.status_code == 200, "session authenticates /api/auth/me")
        user = me.json()
        check(user.get("email") == email, "authenticated account is the new test account")
        check(user.get("creator_id") is None, "new account starts without a creator profile")

        invalid_profile = dict(profile)
        invalid_profile["follower_count"] = -1
        invalid = client.post("/api/creators/me", json=invalid_profile, headers=headers)
        check(invalid.status_code == 422, "negative follower count is rejected with HTTP 422")

        created = client.post("/api/creators/me", json=profile, headers=headers)
        check(created.status_code == 201, f"creator profile is created (HTTP {created.status_code})")
        creator = created.json()
        creator_id = creator["id"]
        check(creator.get("username") == username, "created profile contains the unique test username")

        saved = client.get("/api/creators/me")
        check(saved.status_code == 200, "saved creator profile can be retrieved")
        check(saved.json().get("id") == creator_id, "retrieved profile matches the created profile")

        matches = client.get(f"/api/creators/{creator_id}/matches", params={"match_type": "all", "limit": 10})
        check(matches.status_code == 200, "authenticated creator matching endpoint responds")
        match_items = matches.json()
        check(all(item.get("creator", {}).get("id") != creator_id for item in match_items),
              "matching results never include the creator itself")
        print(f"INFO: matching returned {len(match_items)} candidate(s)")
        check(len(match_items) > 0, "matching finds compatible seeded creators for a self-improvement profile")
        check(any(item.get("match_type") == "complementary" for item in match_items),
              "self-improvement profile receives a complementary education match")

        duplicate_profile = client.post("/api/creators/me", json=profile, headers=headers)
        check(duplicate_profile.status_code == 409, "second profile creation is rejected with HTTP 409")


        print("\\nTest account email:", email)
        print("Creator profile ID:", creator_id)
        print("NOTE: This synthetic account/profile is retained; no cleanup endpoint is called.")
        print("All smoke tests passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (httpx.HTTPError, AssertionError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
