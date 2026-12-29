"""Agent 4: Security Review Agent - inspects passive public security indicators and suggests safe QA checks."""

from __future__ import annotations

from typing import Any


async def run_security_review_agent(context: dict[str, Any]) -> dict[str, Any]:
    url = context.get("final_url") or context.get("url", "")
    headers = {k.lower(): v for k, v in (context.get("security_headers") or {}).items()}
    elements = context.get("elements", [])

    observations: list[dict[str, str]] = []
    suggested_security_cases: list[dict[str, Any]] = []

    if not url.startswith("https://"):
        observations.append(
            {
                "indicator": "Transport Security (HTTPS)",
                "status": "Missing",
                "detail": "Target URL does not use HTTPS.",
                "recommendation": "Enforce HTTPS with TLS redirection.",
            }
        )

    expected_headers = {
        "content-security-policy": "Content-Security-Policy (CSP) helps mitigate XSS and unauthorized script injection.",
        "strict-transport-security": "HSTS enforces strict HTTPS connections.",
        "x-frame-options": "X-Frame-Options helps defend against clickjacking.",
        "x-content-type-options": "X-Content-Type-Options: nosniff prevents MIME-type sniffing.",
        "referrer-policy": "Referrer-Policy restricts leaking sensitive URL parameters.",
    }
    for h_key, explanation in expected_headers.items():
        if h_key not in headers:
            observations.append(
                {
                    "indicator": h_key,
                    "status": "Absent in response headers",
                    "detail": explanation,
                    "recommendation": f"Verify whether '{h_key}' should be configured at the web server / CDN edge.",
                }
            )

    # Safe security validation scenarios (no exploitation)
    pw_fields = [e for e in elements if e.get("element_type") == "password_field"]
    if pw_fields:
        suggested_security_cases.append(
            {
                "scenario": "Verify password field masks characters and disables insecure autocomplete exposure",
                "description": "Passive DOM check confirming password input uses type='password' over HTTPS.",
                "preconditions": f"Page {url} is loaded.",
                "test_steps": [
                    f"Inspect password field '{pw_fields[0].get('selector')}'",
                    "Confirm input attribute type='password'",
                    "Confirm page origin uses HTTPS",
                ],
                "test_data": "None (read-only DOM inspection)",
                "expected_result": "Password characters are masked and form posts only over HTTPS.",
                "priority": "High",
                "category": "Security",
                "related_element_id": pw_fields[0].get("id"),
                "related_element_label": pw_fields[0].get("element_name"),
                "generation_reason": "Passive security hygiene review for credential input.",
                "confidence_level": "High",
                "assumptions": "Non-intrusive client check only; no exploitation attempted.",
                "is_inferred": False,
            }
        )

    if "content-security-policy" not in headers:
        suggested_security_cases.append(
            {
                "scenario": "Verify HTTP security headers presence (CSP & X-Frame-Options)",
                "description": "Validate response headers from primary GET request for baseline browser hardening.",
                "preconditions": f"Public endpoint {url} is reachable.",
                "test_steps": [
                    "Send safe GET request to target URL",
                    "Inspect HTTP response headers for CSP, HSTS, X-Frame-Options, and X-Content-Type-Options",
                ],
                "test_data": "HTTP GET response headers",
                "expected_result": "Inferred: Recommended defensive headers are present per organizational security policy.",
                "priority": "Medium",
                "category": "Security",
                "related_element_id": None,
                "related_element_label": "HTTP Response Headers",
                "generation_reason": "Security Review Agent flagged absent Content-Security-Policy header.",
                "confidence_level": "High",
                "assumptions": "Passive header observation only.",
                "is_inferred": True,
            }
        )

    logs = [
        f"Reviewed {len(headers)} observable security response header(s) passively.",
        f"Flagged {len(observations)} security observation(s) and created {len(suggested_security_cases)} safe validation scenario(s).",
    ]

    return {
        "observations": observations,
        "suggested_security_cases": suggested_security_cases,
        "summary": f"Passive security review completed with {len(observations)} observation(s).",
        "logs": logs,
    }
