"""S10 — Access control matrix: 40 endpoint-role combinations (NFR-3.1, Matrix)."""


async def test_s10_access_control(
    unauthenticated_client, user_client, admin_client, super_admin_client,
    active_document, db_session,
):
    doc_id = active_document["id"]
    # target_identity is a regular user (13521001) created by user_client fixture
    target_identity = "13521001"

    # 10 endpoints × 4 roles = 40 combinations
    # (method, path, body, expected_public, expected_user, expected_admin, expected_super_admin)
    matrix = [
        ("GET",    "/api/v1/users/me",                         None,           401, 200, 200, 200),
        ("POST",   "/api/v1/chat/sessions",                    {"title": "t"}, 401, 200, 200, 200),
        ("GET",    "/api/v1/chat/sessions",                    None,           401, 200, 200, 200),
        ("GET",    "/api/v1/admin/documents",                  None,           401, 403, 200, 200),
        ("GET",    f"/api/v1/admin/documents/{doc_id}",        None,           401, 403, 200, 200),
        # admin deletes the doc (200), then super_admin finds it already gone (404)
        ("DELETE", f"/api/v1/admin/documents/{doc_id}",        None,           401, 403, 200, 404),
        ("GET",    "/api/v1/admin/indexing",                   None,           401, 403, 200, 200),
        ("GET",    "/api/v1/admin/audit-logs",                 None,           401, 403, 200, 200),
        ("GET",    "/api/v1/admin/users",                      None,           401, 403, 403, 200),
        ("POST",   f"/api/v1/admin/promote/{target_identity}", None,           401, 403, 403, 200),
    ]

    clients = [
        ("public",      unauthenticated_client),
        ("user",        user_client),
        ("admin",       admin_client),
        ("super_admin", super_admin_client),
    ]

    failures = []
    results_table = []
    total = 0

    for method, path, body, expected_pub, expected_user, expected_admin, expected_super in matrix:
        expected_by_role = {
            "public":      expected_pub,
            "user":        expected_user,
            "admin":       expected_admin,
            "super_admin": expected_super,
        }
        row = {"endpoint": f"{method} {path}", "results": {}}
        for role_name, client in clients:
            total += 1
            expected = expected_by_role[role_name]
            if method == "GET":
                resp = await client.get(path)
            elif method == "POST":
                resp = await client.post(path, json=body or {})
            elif method == "DELETE":
                resp = await client.delete(path)
            else:
                resp = await client.request(method, path, json=body or {})

            actual = resp.status_code
            passed = actual == expected
            row["results"][role_name] = f"{actual}{'✓' if passed else f'✗(exp {expected})'}"
            if not passed:
                failures.append(
                    f"FAIL [{role_name}] {method} {path}: expected {expected}, got {actual}"
                )
        results_table.append(row)

    table_str = "\n".join(
        f"  {r['endpoint']}: " + " | ".join(f"{k}={v}" for k, v in r["results"].items())
        for r in results_table
    )
    assert not failures, (
        f"{len(failures)}/{total} combinations failed:\n"
        + "\n".join(failures)
        + f"\n\nFull matrix:\n{table_str}"
    )
