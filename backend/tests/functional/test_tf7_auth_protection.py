"""TF-7 — Authentication and route protection (black-box)."""


async def test_tf7a_valid_token(user_client, admin_client):
    """Valid tokens allow access to protected endpoints."""
    resp = await user_client.get("/api/v1/users/me")
    assert resp.status_code == 200
    body = resp.json()
    assert "email" in body or "identity_number" in body

    resp = await admin_client.get("/api/v1/users/me")
    assert resp.status_code == 200
    assert resp.json().get("is_admin") is True


async def test_tf7b_no_token_rejected(unauthenticated_client):
    """Requests without a token receive 401."""
    resp = await unauthenticated_client.get("/api/v1/users/me")
    assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"

    resp = await unauthenticated_client.get("/api/v1/chat/sessions")
    assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"

    resp = await unauthenticated_client.get("/api/v1/admin/documents")
    assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"


async def test_tf7c_user_cannot_access_admin(user_client):
    """Regular (non-admin) users get 403 on admin endpoints."""
    resp = await user_client.get("/api/v1/admin/documents")
    assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"

    resp = await user_client.post(
        "/api/v1/admin/documents/upload",
        files={"file": ("x.pdf", b"%PDF-1.4", "application/pdf")},
        data={"name": "Test"},
    )
    assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"

    resp = await user_client.get("/api/v1/admin/indexing")
    assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"

    resp = await user_client.get("/api/v1/admin/audit-logs")
    assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
