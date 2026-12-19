"""Tests for Argon2id password hashing, sessions, CSRF, rate limiting, and ownership isolation."""

from __future__ import annotations

from app.core.security import auth_rate_limiter, hash_password, verify_password
from tests.conftest import auth_headers, register_user


def test_argon2id_hashing_and_verification():
    raw = "MyVeryStrongPass99!"
    hashed = hash_password(raw)
    assert hashed.startswith("$argon2id$")
    assert raw not in hashed
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPassword99!", hashed) is False


def test_register_login_me_logout_and_csrf(test_env):
    client, settings, _ = test_env

    # Weak password rejected
    weak = client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "short", "full_name": "Weak"},
    )
    assert weak.status_code == 422
    assert weak.json()["error"]["code"] == "WEAK_PASSWORD"

    # Valid registration creates personal workspace & sets HttpOnly cookie
    reg = register_user(client, "alice@example.com", "AliceStrong123!", "Alice")
    assert reg["default_workspace_id"] is not None
    assert reg["csrf_token"]
    assert settings.session_cookie_name in client.cookies

    # Duplicate email returns 409
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "AliceStrong123!", "full_name": "Alice2"},
    )
    assert dup.status_code == 409

    # /auth/me works
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["user"]["email"] == "alice@example.com"

    # State-changing request WITHOUT CSRF token is rejected
    no_csrf = client.patch("/api/v1/users/me", json={"full_name": "Hacked"})
    assert no_csrf.status_code == 403

    # State-changing request WITH valid CSRF token succeeds
    ok_patch = client.patch(
        "/api/v1/users/me",
        json={"full_name": "Alice Updated"},
        headers=auth_headers(reg),
    )
    assert ok_patch.status_code == 200
    assert ok_patch.json()["full_name"] == "Alice Updated"

    # Logout revokes session
    logout_resp = client.post("/api/v1/auth/logout", headers=auth_headers(reg))
    assert logout_resp.status_code == 200
    after_logout = client.get("/api/v1/auth/me")
    assert after_logout.status_code == 401

    # Invalid login returns generic message
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword123!"},
    )
    assert bad_login.status_code == 401
    nonexistent = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword123!"},
    )
    assert nonexistent.status_code == 401
    assert bad_login.json()["error"]["message"] == nonexistent.json()["error"]["message"]


def test_login_rate_limiting(test_env):
    client, settings, _ = test_env
    auth_rate_limiter.reset()
    # Exhaust configured attempts
    last_status = None
    for _ in range(settings.login_rate_limit_max_attempts + 1):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "brute@example.com", "password": "WrongPassword123!"},
        )
        last_status = resp.status_code
    assert last_status == 429
    assert "Retry-After" in resp.headers


def test_cross_user_workspace_ownership_isolation(test_env):
    client, _, _ = test_env
    alice = register_user(client, "alice@example.com")
    alice_ws_id = alice["default_workspace_id"]

    # Alice creates a source
    src_resp = client.post(
        "/api/v1/sources",
        json={"workspace_id": alice_ws_id, "name": "Alice Private Journal", "source_type": "journal"},
        headers=auth_headers(alice),
    )
    assert src_resp.status_code == 201
    alice_src_id = src_resp.json()["id"]

    # Logout and register Bob
    client.post("/api/v1/auth/logout", headers=auth_headers(alice))
    bob = register_user(client, "bob@example.com")

    # Bob cannot access Alice's workspace or source
    assert client.get(f"/api/v1/workspaces/{alice_ws_id}").status_code == 404
    assert client.get(f"/api/v1/sources/{alice_src_id}").status_code == 404
    assert (
        client.post(
            "/api/v1/sources",
            json={"workspace_id": alice_ws_id, "name": "Inject", "source_type": "journal"},
            headers=auth_headers(bob),
        ).status_code
        == 404
    )
