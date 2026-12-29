"""Tests for remaining backend API routes not covered in test_api.py."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_remaining_analysis_and_settings_routes():
    with TestClient(app) as tc:
        seeded = tc.post("/api/seed-demo")
        assert seeded.status_code == 200
        analysis_id = seeded.json()["analysis"]["id"]

        try:
            # GET /api/analysis/{id}
            res = tc.get(f"/api/analysis/{analysis_id}")
            assert res.status_code == 200
            assert res.json()["analysis"]["id"] == analysis_id

            # GET /api/elements/{id} with filter
            els_filtered = tc.get(f"/api/elements/{analysis_id}?element_type=email_field")
            assert els_filtered.status_code == 200
            assert all(e["element_type"] == "email_field" for e in els_filtered.json()["elements"])

            # GET /api/history
            hist = tc.get("/api/history")
            assert hist.status_code == 200
            assert any(h["id"] == analysis_id for h in hist.json()["history"])

            # POST /api/agents/run/{id}
            rerun = tc.post(f"/api/agents/run/{analysis_id}")
            assert rerun.status_code == 200
            assert len(rerun.json()["agents"]) == 10

            # GET /api/screenshots/{filename} 404 check
            missing_shot = tc.get("/api/screenshots/nonexistent_file_12345.png")
            assert missing_shot.status_code == 404

            # GET & PUT /api/settings (restore original after)
            orig = tc.get("/api/settings")
            assert orig.status_code == 200
            orig_timeout = orig.json()["security"]["analysis_timeout_seconds"]

            upd = tc.put("/api/settings", json={"analysis_timeout_seconds": 25})
            assert upd.status_code == 200
            assert upd.json()["security"]["analysis_timeout_seconds"] == 25

            tc.put("/api/settings", json={"analysis_timeout_seconds": orig_timeout})
        finally:
            tc.delete(f"/api/analysis/{analysis_id}")


def test_remaining_testing_routes():
    with TestClient(app) as tc:
        seeded = tc.post("/api/seed-demo")
        assert seeded.status_code == 200
        analysis_id = seeded.json()["analysis"]["id"]

        try:
            # POST /api/testcases/{id} (manual create)
            created = tc.post(
                f"/api/testcases/{analysis_id}",
                json={
                    "scenario": "Manual login boundary test",
                    "description": "Verify max length email handling",
                    "preconditions": "Login page open",
                    "test_steps": ["Enter 256-char email", "Click Sign In"],
                    "test_data": "email=" + ("a" * 245) + "@example.com",
                    "expected_result": "Validation message shown cleanly",
                    "priority": "Medium",
                    "category": "Edge",
                },
            )
            assert created.status_code == 200
            manual_id = created.json()["test_case"]["id"]

            # Create a near-duplicate to test duplicate check & merge
            dup = tc.post(
                f"/api/testcases/{analysis_id}",
                json={
                    "scenario": "Manual login boundary test",
                    "description": "Verify max length email handling works",
                    "preconditions": "Login page open",
                    "test_steps": ["Enter 256-char email", "Click Sign In"],
                    "test_data": "email=" + ("a" * 245) + "@example.com",
                    "expected_result": "Validation message shown cleanly",
                    "priority": "Medium",
                    "category": "Edge",
                },
            )
            assert dup.status_code == 200
            dup_id = dup.json()["test_case"]["id"]

            dup_check = tc.post(f"/api/testcases/{analysis_id}/duplicates/check")
            assert dup_check.status_code == 200
            assert len(dup_check.json()["duplicates"]) >= 1

            merged = tc.post(
                f"/api/testcases/{analysis_id}/duplicates/merge",
                json={"keep_id": manual_id, "remove_ids": [dup_id]},
            )
            assert merged.status_code == 200
            assert merged.json()["removed_count"] == 1

            # DELETE /api/testcases/{test_case_id}
            deleted = tc.delete(f"/api/testcases/{manual_id}")
            assert deleted.status_code == 200
            assert deleted.json()["deleted"] is True

            # POST /api/testcases/for-element/{id}
            els = tc.get(f"/api/elements/{analysis_id}").json()["elements"]
            for_el = tc.post(
                f"/api/testcases/for-element/{analysis_id}",
                json={"element_id": els[0]["id"]},
            )
            assert for_el.status_code == 200
            assert len(for_el.json()["created"]) >= 1

            # POST /api/testcases/generate/{id}
            regen = tc.post(f"/api/testcases/generate/{analysis_id}", json={})
            assert regen.status_code == 200
            assert regen.json()["generated_count"] >= 1

            # GET /api/risk/{id}
            risk = tc.get(f"/api/risk/{analysis_id}")
            assert risk.status_code == 200
            assert "distribution" in risk.json()

            # GET /api/visual/{id} and /compare
            vis = tc.get(f"/api/visual/{analysis_id}")
            assert vis.status_code == 200
            assert "issues" in vis.json()

            cmp_res = tc.get(f"/api/visual/{analysis_id}/compare")
            assert cmp_res.status_code == 200
            assert "compared" in cmp_res.json()

            # POST /api/testdata/generate/{id}
            td_gen = tc.post(f"/api/testdata/generate/{analysis_id}")
            assert td_gen.status_code == 200
            assert len(td_gen.json()["items"]) >= 1
        finally:
            tc.delete(f"/api/analysis/{analysis_id}")


def test_remaining_automation_changes_chat_and_reports_routes():
    with TestClient(app) as tc:
        seeded = tc.post("/api/seed-demo")
        assert seeded.status_code == 200
        analysis_id = seeded.json()["analysis"]["id"]

        try:
            # POST /api/automation/generate/{id}
            gen = tc.post(f"/api/automation/generate/{analysis_id}", json={})
            assert gen.status_code == 200
            scripts = gen.json()["scripts"]
            assert len(scripts) >= 1
            script_id = scripts[0]["id"]

            # PUT /api/automation/script/{script_id}
            upd = tc.put(
                f"/api/automation/script/{script_id}",
                json={"script_content": scripts[0]["script_content"] + "\n# edited", "is_approved": False},
            )
            assert upd.status_code == 200
            assert "# edited" in upd.json()["script"]["script_content"]

            # POST /api/automation/execute/{id} without approval -> 400
            unapproved = tc.post(
                f"/api/automation/execute/{analysis_id}",
                json={"script_id": script_id, "approve_execution": False},
            )
            assert unapproved.status_code == 400

            # GET /api/changes/{id}
            changes = tc.get(f"/api/changes/{analysis_id}")
            assert changes.status_code == 200
            assert "changes" in changes.json()

            # GET /api/chat/{id}
            tc.post("/api/chat", json={"analysis_id": analysis_id, "message": "Summarize risk"})
            chat_hist = tc.get(f"/api/chat/{analysis_id}")
            assert chat_hist.status_code == 200
            assert len(chat_hist.json()["messages"]) >= 2

            # GET /api/reports/{id}
            rep = tc.get(f"/api/reports/{analysis_id}")
            assert rep.status_code == 200
            assert rep.json()["analysis"]["id"] == analysis_id

            # Additional downloadable exports: coverage, accessibility, visual, automation zip
            cov_exp = tc.get(f"/api/export/coverage/{analysis_id}")
            assert cov_exp.status_code == 200
            assert "coverage" in cov_exp.json()

            a11y_exp = tc.get(f"/api/export/accessibility/{analysis_id}")
            assert a11y_exp.status_code == 200
            assert "issues" in a11y_exp.json()

            vis_exp = tc.get(f"/api/export/visual/{analysis_id}")
            assert vis_exp.status_code == 200
            assert "findings" in vis_exp.json()

            auto_exp = tc.get(f"/api/export/automation/{analysis_id}")
            assert auto_exp.status_code == 200
            assert auto_exp.content[:2] == b"PK"

            # SSE live agent stream
            stream_res = tc.get(f"/api/agents/stream/{analysis_id}")
            assert stream_res.status_code == 200
            assert "data:" in stream_res.text
        finally:
            tc.delete(f"/api/analysis/{analysis_id}")


def test_jwt_auth_register_login_and_me():
    import uuid
    uniq = uuid.uuid4().hex[:8]
    with TestClient(app) as tc:
        reg = tc.post(
            "/api/auth/register",
            json={
                "username": f"qa_{uniq}",
                "email": f"qa_{uniq}@example.com",
                "password": "StrongPassword123!",
                "full_name": "QA Tester",
            },
        )
        assert reg.status_code == 200
        token = reg.json()["access_token"]
        assert token

        login = tc.post(
            "/api/auth/login",
            json={"username_or_email": f"qa_{uniq}", "password": "StrongPassword123!"},
        )
        assert login.status_code == 200
        assert login.json()["user"]["username"] == f"qa_{uniq}"

        me = tc.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["user"]["email"] == f"qa_{uniq}@example.com"

        bad_me = tc.get("/api/auth/me")
        assert bad_me.status_code == 401

        # Password reset flow
        req_reset = tc.post("/api/auth/request-reset", json={"username_or_email": f"qa_{uniq}"})
        assert req_reset.status_code == 200
        reset_token = req_reset.json()["reset_token"]

        confirm = tc.post(
            "/api/auth/reset-password",
            json={"reset_token": reset_token, "new_password": "NewStrongPassword456!"},
        )
        assert confirm.status_code == 200
        assert confirm.json()["reset"] is True

        relogin = tc.post(
            "/api/auth/login",
            json={"username_or_email": f"qa_{uniq}", "password": "NewStrongPassword456!"},
        )
        assert relogin.status_code == 200

        # User isolation: fresh user starts with 0 analyses in dashboard & history
        headers = {"Authorization": f"Bearer {relogin.json()['access_token']}"}
        user_dash = tc.get("/api/dashboard", headers=headers)
        assert user_dash.status_code == 200
        assert user_dash.json()["stats"]["total_websites_analyzed"] == 0
        assert "execution_distribution" in user_dash.json()["charts"]


def test_executions_and_safe_api_probe_guards():
    with TestClient(app) as tc:
        ex = tc.get("/api/executions")
        assert ex.status_code == 200
        assert "executions" in ex.json()

        bad_method = tc.post("/api/api-scenarios/probe", json={"url": "https://example.com", "method": "DELETE"})
        assert bad_method.status_code == 400

        bad_ssrf = tc.post("/api/api-scenarios/probe", json={"url": "http://127.0.0.1:8000/api/health", "method": "GET"})
        assert bad_ssrf.status_code == 400
