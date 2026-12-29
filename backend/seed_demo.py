"""Seed realistic sample website analysis data into SQLite for demonstration."""

from __future__ import annotations

import asyncio
from app.database import SessionLocal, init_db
from app.models import (
    AnalysisSnapshot,
    DetectedElement,
    ResponsiveCheck,
    User,
    WebsiteAnalysis,
)
from app.services.element_detector import compute_dom_fingerprint, extract_elements_from_html
from app.agents.orchestrator import run_master_orchestrator


SAMPLE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <title>Demo Cloud SaaS Portal - Sign In</title>
  <meta name="description" content="Sample enterprise SaaS login and search portal for QA demonstration." />
</head>
<body>
  <header>
    <nav>
      <a href="/features">Features</a>
      <a href="/pricing">Pricing</a>
      <a href="/api-docs">API Docs</a>
      <a href="/support">Support</a>
    </nav>
  </header>
  <main>
    <h1>Sign in to Cloud Portal</h1>
    <form id="auth-form" action="/auth/login" method="POST">
      <label for="login-email">Work Email</label>
      <input id="login-email" type="email" name="email" placeholder="name@company.com" required />
      <label for="login-password">Password</label>
      <input id="login-password" type="password" name="password" placeholder="Enter password" required />
      <label for="workspace-region">Region</label>
      <select id="workspace-region" name="region">
        <option value="us-east">US East</option>
        <option value="eu-west">EU West</option>
      </select>
      <input id="remember-me" type="checkbox" name="remember" />
      <label for="remember-me">Keep me signed in</label>
      <button id="login-submit" type="submit">Sign In</button>
    </form>
    <section>
      <h3>Help Center Search</h3>
      <input id="help-search" type="search" name="query" placeholder="Search documentation..." />
      <button id="search-btn" type="button">Search</button>
      <img src="/assets/hero-diagram.png" />
    </section>
  </main>
</body>
</html>
"""


async def seed():
    init_db()
    db = SessionLocal()
    try:
        user = db.query(User).first()
        if not user:
            user = User(username="qa_architect", email="qa@testgenius.local", full_name="Senior QA Engineer")
            db.add(user)
            db.commit()
            db.refresh(user)

        analysis = WebsiteAnalysis(
            user_id=user.id,
            url="https://demo-portal.example.org/login",
            final_url="https://demo-portal.example.org/login",
            domain="demo-portal.example.org",
            page_title="Demo Cloud SaaS Portal - Sign In",
            meta_description="Sample enterprise SaaS login and search portal for QA demonstration.",
            status="analyzing",
            progress=40,
            http_status=200,
            load_time_ms=420,
            dom_nodes_count=38,
            security_headers={"strict-transport-security": "max-age=31536000"},
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)

        elements = extract_elements_from_html(SAMPLE_HTML)
        for el in elements:
            db.add(DetectedElement(analysis_id=analysis.id, **el))

        dom_hash, el_fp = compute_dom_fingerprint(elements)
        db.add(
            AnalysisSnapshot(
                analysis_id=analysis.id,
                domain=analysis.domain,
                url=analysis.url,
                dom_hash=dom_hash,
                elements_fingerprint=el_fp,
                links_fingerprint=[{"text": "API Docs", "href": "/api-docs"}],
            )
        )

        for vp, w, h, ov in (("Desktop", 1440, 900, 0), ("Tablet", 768, 1024, 0), ("Mobile", 390, 844, 18)):
            db.add(
                ResponsiveCheck(
                    analysis_id=analysis.id,
                    viewport_name=vp,
                    width=w,
                    height=h,
                    has_horizontal_overflow=ov > 0,
                    overflow_px=ov,
                    visible_elements_count=len(elements),
                    hidden_nav_items=1 if vp == "Mobile" else 0,
                    clipped_elements_count=1 if ov > 0 else 0,
                    layout_notes=f"{vp} {w}x{h} sample responsive telemetry.",
                )
            )
        db.commit()
        db.refresh(analysis)

        await run_master_orchestrator(
            db,
            analysis,
            extra_scan_data={
                "api_links": [{"href": "https://demo-portal.example.org/api-docs", "text": "API Docs"}],
                "html_excerpt": "Sign in to Cloud Portal Work Email Password Region Search documentation",
            },
        )
        print(f"Seeded sample analysis id={analysis.id} with {len(analysis.test_cases)} test cases.")
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(seed())
