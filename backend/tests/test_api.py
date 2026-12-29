"""Comprehensive Pytest suite for TestGenius AI backend security, services, and API routes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.accessibility_checker import run_accessibility_checks
from app.services.change_detector import detect_snapshot_changes
from app.services.coverage_analyzer import calculate_element_coverage
from app.services.element_detector import extract_elements_from_html
from app.services.test_generator import detect_duplicate_test_cases
from app.utils.security import URLSecurityError, validate_public_url


def test_ssrf_blocks_private_and_local_targets():
    blocked_urls = [
        "http://localhost:8000",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "ftp://example.com",
        "https://user:secret@example.com",
    ]
    for url in blocked_urls:
        with pytest.raises(URLSecurityError):
            validate_public_url(url, allow_private=False)


def test_element_detector_extracts_all_required_types():
    sample_html = """
    <html>
      <body>
        <header><nav><a href="/home">Home</a></nav></header>
        <h1>Welcome</h1>
        <h3>Skipped Heading</h3>
        <form id="loginForm" action="/login" method="POST">
          <label for="emailInput">Email</label>
          <input id="emailInput" type="email" name="email" placeholder="you@example.com" required />
          <input id="pwInput" type="password" name="password" required />
          <input type="search" name="q" placeholder="Search..." />
          <input type="text" name="username" />
          <input type="checkbox" name="remember" />
          <input type="radio" name="role" value="qa" />
          <select name="region"><option value="us">US</option><option value="eu">EU</option></select>
          <textarea name="notes"></textarea>
          <button type="submit">Sign In</button>
          <button type="button"></button>
        </form>
        <img src="/logo.png" />
      </body>
    </html>
    """
    elements = extract_elements_from_html(sample_html)
    types = {e["element_type"] for e in elements}
    for expected in (
        "nav_link",
        "heading",
        "form",
        "label",
        "email_field",
        "password_field",
        "search_field",
        "input_field",
        "checkbox",
        "radio_button",
        "dropdown",
        "textarea",
        "submit_button",
        "button",
        "image",
    ):
        assert expected in types, f"Missing element type: {expected}"


def test_accessibility_checker_flags_issues():
    sample_html = """
    <html><body>
      <h2>Subheading First</h2>
      <h4>Skipped H3</h4>
      <img src="/banner.png" />
      <input type="text" name="unlabeled" />
      <button type="button"></button>
    </body></html>
    """
    elements = extract_elements_from_html(sample_html)
    issues = run_accessibility_checks(elements)
    codes = {i["rule_code"] for i in issues}
    assert "A11Y-IMG-ALT" in codes
    assert "A11Y-FORM-LABEL" in codes
    assert "A11Y-BTN-NAME" in codes
    assert "A11Y-H1-MISSING" in codes


def test_coverage_calculation():
    elements = [
        {"id": 1, "element_type": "email_field", "element_name": "email", "selector": "#email", "is_eligible_for_coverage": True},
        {"id": 2, "element_type": "password_field", "element_name": "pw", "selector": "#pw", "is_eligible_for_coverage": True},
        {"id": 3, "element_type": "image", "element_name": "logo", "selector": "img", "is_eligible_for_coverage": False},
    ]
    cases = [{"id": 10, "related_element_id": 1}]
    cov = calculate_element_coverage(elements, cases)
    assert cov["total_eligible_elements"] == 2
    assert cov["covered_elements"] == 1
    assert cov["coverage_percentage"] == 50.0


def test_duplicate_detection_and_self_healing():
    dups = detect_duplicate_test_cases(
        [
            {"id": 1, "case_code": "TC-001", "scenario": "Accept valid email in login field", "description": "Verify valid email input"},
            {"id": 2, "case_code": "TC-002", "scenario": "Accept valid email in login field", "description": "Verify valid email input works"},
        ]
    )
    assert len(dups) == 1
    assert dups[0]["similarity_score"] >= 72.0

    changes = detect_snapshot_changes(
        {
            "elements_fingerprint": [
                {"type": "submit_button", "selector": "#btn-old", "accessible_name": "Submit Order"}
            ],
            "links_fingerprint": [],
        },
        [
            {"element_type": "submit_button", "selector": "#btn-new", "accessible_name": "Submit Order", "element_name": "submit"}
        ],
        [],
    )
    assert any(c.get("healing_selector_suggestion") == "#btn-new" for c in changes)


def test_api_health_and_ssrf_endpoint():
    with TestClient(app) as tc:
        r = tc.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        bad = tc.post("/api/analyze", json={"url": "http://127.0.0.1:8080"})
        assert bad.status_code == 400
        assert "SSRF" in bad.json()["detail"] or "blocked" in bad.json()["detail"].lower()

        dash = tc.get("/api/dashboard")
        assert dash.status_code == 200
        assert "stats" in dash.json()


def test_full_end_to_end_pipeline_and_exports():
    with TestClient(app) as tc:
        # 1. Seed realistic demo analysis
        seeded = tc.post("/api/seed-demo")
        assert seeded.status_code == 200
        analysis_id = seeded.json()["analysis"]["id"]

        try:
            # 2. Check agents (all 10 completed)
            agents_res = tc.get(f"/api/agents/status/{analysis_id}")
            assert agents_res.status_code == 200
            agents = agents_res.json()["agents"]
            assert len(agents) == 10
            assert all(a["status"] == "Completed" for a in agents)

            # 3. Check elements, coverage, a11y, responsive, bugs, testdata, api-scenarios
            els = tc.get(f"/api/elements/{analysis_id}").json()["elements"]
            assert len(els) > 5

            cov = tc.get(f"/api/coverage/{analysis_id}").json()
            assert cov["coverage_percentage"] > 0

            a11y = tc.get(f"/api/accessibility/{analysis_id}").json()
            assert "issues" in a11y

            resp = tc.get(f"/api/responsive/{analysis_id}").json()
            assert len(resp["viewports"]) == 3

            bugs = tc.get(f"/api/bugs/{analysis_id}").json()
            assert len(bugs["predictions"]) >= 1

            td = tc.get(f"/api/testdata/{analysis_id}").json()
            assert len(td["items"]) >= 6

            api_sc = tc.get(f"/api/api-scenarios/{analysis_id}").json()
            assert len(api_sc["scenarios"]) >= 1

            # 4. Test Case CRUD & Execution Result separation
            cases = tc.get(f"/api/testcases/{analysis_id}").json()["test_cases"]
            assert len(cases) >= 5
            first_id = cases[0]["id"]

            upd = tc.put(f"/api/testcases/{first_id}", json={"status": "Pass", "tester_notes": "Verified manually"})
            assert upd.status_code == 200
            assert upd.json()["test_case"]["status"] == "Pass"

            # 5. Automation Script Generation & Download
            scripts = tc.get(f"/api/automation/{analysis_id}").json()["scripts"]
            assert len(scripts) >= 1
            dl = tc.get(f"/api/automation/download/{scripts[0]['id']}")
            assert dl.status_code == 200
            assert "sync_playwright" in dl.text

            # 6. Grounded AI Chatbot
            chat = tc.post("/api/chat", json={"analysis_id": analysis_id, "message": "Which elements are not covered?"})
            assert chat.status_code == 200
            assert "coverage" in chat.json()["reply"].lower()

            # 7. Excel & PDF Exports
            xlsx = tc.get(f"/api/export/excel/{analysis_id}")
            assert xlsx.status_code == 200
            assert xlsx.content[:2] == b"PK"

            pdf = tc.get(f"/api/export/pdf/{analysis_id}")
            assert pdf.status_code == 200
            assert pdf.content[:4] == b"%PDF"
        finally:
            tc.delete(f"/api/analysis/{analysis_id}")
