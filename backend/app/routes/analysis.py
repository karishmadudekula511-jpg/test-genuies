"""Routes for dashboard metrics, website URL analysis, detected elements, agents, history, and settings."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.orchestrator import initialize_agent_rows, run_master_orchestrator
from app.config import SCREENSHOTS_DIR, settings
from app.database import SessionLocal, get_db
from app.models import (
    AccessibilityIssue,
    AgentExecution,
    AnalysisSnapshot,
    AutomationScript,
    BugPrediction,
    CoverageReport,
    DetectedElement,
    GeneratedReport,
    ResponsiveCheck,
    TestCase,
    TestExecutionResult,
    User,
    VisualIssue,
    WebsiteAnalysis,
)
from app.routes.auth import get_optional_current_user
from app.schemas import AnalyzeRequest, SettingsUpdateRequest
from app.services.llm_client import llm_client
from app.services.website_analyzer import analyze_website_url
from app.utils.security import URLSecurityError, validate_public_url

router = APIRouter(prefix="/api", tags=["Analysis & Dashboard"])


def _serialize_analysis(a: WebsiteAnalysis) -> dict[str, Any]:
    return {
        "id": a.id,
        "url": a.url,
        "final_url": a.final_url,
        "domain": a.domain,
        "page_title": a.page_title,
        "meta_description": a.meta_description,
        "status": a.status,
        "progress": a.progress,
        "status_message": a.status_message,
        "error_message": a.error_message,
        "http_status": a.http_status,
        "load_time_ms": a.load_time_ms,
        "dom_nodes_count": a.dom_nodes_count,
        "page_purpose": a.page_purpose,
        "ai_mode": a.ai_mode,
        "screenshot_path": a.screenshot_path,
        "security_headers": a.security_headers or {},
        "page_summary": a.page_summary or {},
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
    }


@router.get("/dashboard")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    uid = current_user.id if current_user else None
    wa_q = db.query(WebsiteAnalysis)
    if uid is not None:
        wa_q = wa_q.filter(WebsiteAnalysis.user_id == uid)

    user_analysis_ids = [row[0] for row in wa_q.with_entities(WebsiteAnalysis.id).all()]

    def _by_analysis(model_cls):
        q = db.query(func.count(model_cls.id))
        if uid is not None:
            q = q.filter(model_cls.analysis_id.in_(user_analysis_ids)) if user_analysis_ids else q.filter(False)
        return q

    total_websites = len(user_analysis_ids) if uid is not None else (db.query(func.count(WebsiteAnalysis.id)).scalar() or 0)
    total_cases = _by_analysis(TestCase).scalar() or 0
    positive_cases = _by_analysis(TestCase).filter(TestCase.category == "Positive").scalar() or 0
    negative_cases = _by_analysis(TestCase).filter(TestCase.category == "Negative").scalar() or 0
    functional_cases = _by_analysis(TestCase).filter(TestCase.category == "Functional").scalar() or 0
    edge_cases = _by_analysis(TestCase).filter(TestCase.category == "Edge").scalar() or 0
    security_cases = _by_analysis(TestCase).filter(TestCase.category == "Security").scalar() or 0

    a11y_count = _by_analysis(AccessibilityIssue).scalar() or 0
    visual_count = _by_analysis(VisualIssue).scalar() or 0
    bug_pred_count = _by_analysis(BugPrediction).scalar() or 0
    potential_issues = a11y_count + visual_count + bug_pred_count
    scripts_count = _by_analysis(AutomationScript).scalar() or 0

    cov_q = db.query(func.avg(CoverageReport.coverage_percentage))
    if uid is not None:
        cov_q = cov_q.filter(CoverageReport.analysis_id.in_(user_analysis_ids)) if user_analysis_ids else cov_q.filter(False)
    avg_cov = cov_q.scalar()
    coverage_pct = round(float(avg_cov), 1) if avg_cov is not None else 0.0

    high_risk = _by_analysis(TestCase).filter(TestCase.priority == "High").scalar() or 0
    med_risk = _by_analysis(TestCase).filter(TestCase.priority == "Medium").scalar() or 0
    low_risk = _by_analysis(TestCase).filter(TestCase.priority == "Low").scalar() or 0

    exec_pass = _by_analysis(TestExecutionResult).filter(TestExecutionResult.execution_status == "Pass").scalar() or 0
    exec_fail = _by_analysis(TestExecutionResult).filter(TestExecutionResult.execution_status == "Fail").scalar() or 0
    exec_blocked = _by_analysis(TestExecutionResult).filter(TestExecutionResult.execution_status.in_(["Blocked", "Error"])).scalar() or 0

    recent_analyses = wa_q.order_by(WebsiteAnalysis.created_at.desc()).limit(8).all()

    coverage_series = []
    for a in reversed(recent_analyses):
        cov = (
            db.query(CoverageReport)
            .filter(CoverageReport.analysis_id == a.id)
            .order_by(CoverageReport.id.desc())
            .first()
        )
        tc_cnt = db.query(func.count(TestCase.id)).filter(TestCase.analysis_id == a.id).scalar() or 0
        coverage_series.append(
            {
                "name": a.domain[:22] or f"#{a.id}",
                "analysis_id": a.id,
                "coverage": cov.coverage_percentage if cov else 0,
                "test_cases": tc_cnt,
            }
        )

    ag_q = db.query(AgentExecution)
    rep_q = db.query(GeneratedReport)
    if uid is not None:
        ag_q = ag_q.filter(AgentExecution.analysis_id.in_(user_analysis_ids)) if user_analysis_ids else ag_q.filter(False)
        rep_q = rep_q.filter(GeneratedReport.analysis_id.in_(user_analysis_ids)) if user_analysis_ids else rep_q.filter(False)

    recent_agents = ag_q.order_by(AgentExecution.id.desc()).limit(12).all()
    latest_reports = rep_q.order_by(GeneratedReport.created_at.desc()).limit(6).all()

    return {
        "stats": {
            "total_websites_analyzed": total_websites,
            "total_test_cases": total_cases,
            "positive_test_cases": positive_cases,
            "negative_test_cases": negative_cases,
            "functional_test_cases": functional_cases,
            "edge_test_cases": edge_cases,
            "security_test_cases": security_cases,
            "potential_issues_detected": potential_issues,
            "test_coverage_percentage": coverage_pct,
            "accessibility_issues": a11y_count,
            "automation_scripts_generated": scripts_count,
        },
        "charts": {
            "test_case_distribution": [
                {"name": "Positive", "value": positive_cases},
                {"name": "Negative", "value": negative_cases},
                {"name": "Functional", "value": functional_cases},
                {"name": "Edge", "value": edge_cases},
                {"name": "Security", "value": security_cases},
            ],
            "risk_distribution": [
                {"name": "High", "value": high_risk},
                {"name": "Medium", "value": med_risk},
                {"name": "Low", "value": low_risk},
            ],
            "execution_distribution": [
                {"name": "Pass", "value": exec_pass},
                {"name": "Fail", "value": exec_fail},
                {"name": "Blocked/Error", "value": exec_blocked},
            ],
            "coverage_history": coverage_series,
        },
        "recent_analyses": [
            {
                **_serialize_analysis(a),
                "elements_count": db.query(func.count(DetectedElement.id)).filter(DetectedElement.analysis_id == a.id).scalar() or 0,
                "test_cases_count": db.query(func.count(TestCase.id)).filter(TestCase.analysis_id == a.id).scalar() or 0,
            }
            for a in recent_analyses
        ],
        "agent_activity": [
            {
                "id": ag.id,
                "analysis_id": ag.analysis_id,
                "agent_name": ag.agent_name,
                "status": ag.status,
                "duration_ms": ag.duration_ms,
                "summary": ag.summary,
            }
            for ag in recent_agents
        ],
        "latest_reports": [
            {
                "id": r.id,
                "analysis_id": r.analysis_id,
                "report_type": r.report_type,
                "file_name": r.file_name,
                "summary_json": r.summary_json,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in latest_reports
        ],
        "llm_config": llm_client.get_runtime_config(),
    }


@router.post("/analyze")
async def analyze_url(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    try:
        normalized_url, _ = validate_public_url(payload.url)
    except URLSecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    owner = current_user or db.query(User).first()
    analysis = WebsiteAnalysis(
        user_id=owner.id if owner else None,
        url=normalized_url,
        domain="",
        status="analyzing",
        progress=10,
        status_message="Validated public destination URL. Launching isolated Playwright session...",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    try:
        scan = await analyze_website_url(
            normalized_url,
            analysis_id=analysis.id,
            capture_responsive=payload.capture_responsive,
        )
    except URLSecurityError as exc:
        analysis.status = "failed"
        analysis.error_message = str(exc)
        analysis.status_message = "Blocked by URL security check."
        db.commit()
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        analysis.status = "failed"
        analysis.error_message = str(exc)
        analysis.status_message = "Website analysis failed."
        db.commit()
        raise HTTPException(status_code=502, detail=f"Failed to analyze website: {exc}")

    analysis.final_url = scan["final_url"]
    analysis.domain = scan["domain"]
    analysis.page_title = scan["page_title"]
    analysis.meta_description = scan["meta_description"]
    analysis.http_status = scan["http_status"]
    analysis.load_time_ms = scan["load_time_ms"]
    analysis.dom_nodes_count = scan["dom_nodes_count"]
    analysis.screenshot_path = scan["screenshot_path"]
    analysis.security_headers = scan["security_headers"]
    analysis.progress = 30
    analysis.status_message = "DOM extracted and screenshot captured. Saving detected elements..."
    db.commit()

    # Save detected elements
    for el in scan["elements"]:
        db.add(DetectedElement(analysis_id=analysis.id, **el))

    # Save snapshot for change detection
    db.add(
        AnalysisSnapshot(
            analysis_id=analysis.id,
            domain=scan["domain"],
            url=scan["final_url"],
            dom_hash=scan["dom_hash"],
            elements_fingerprint=scan["elements_fingerprint"],
            links_fingerprint=scan["links_fingerprint"],
            screenshot_path=scan["screenshot_path"],
        )
    )

    # Save responsive viewport results
    for vp in scan.get("responsive_results", []):
        db.add(ResponsiveCheck(analysis_id=analysis.id, **vp))

    db.commit()
    db.refresh(analysis)

    if payload.run_agents_automatically:
        analysis = await run_master_orchestrator(db, analysis, extra_scan_data=scan)
    else:
        initialize_agent_rows(db, analysis.id)
        analysis.status = "completed"
        analysis.progress = 100
        analysis.status_message = "DOM extraction completed. Ready to run AI agents."
        db.commit()
        db.refresh(analysis)

    return {
        "analysis": _serialize_analysis(analysis),
        "elements_count": len(analysis.elements),
        "warnings": scan.get("warnings", []),
        "playwright_used": scan.get("playwright_used", False),
    }


@router.get("/analysis/{analysis_id}")
def get_analysis_detail(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    cov = (
        db.query(CoverageReport)
        .filter(CoverageReport.analysis_id == analysis_id)
        .order_by(CoverageReport.id.desc())
        .first()
    )
    return {
        "analysis": _serialize_analysis(analysis),
        "counts": {
            "elements": len(analysis.elements),
            "test_cases": len(analysis.test_cases),
            "accessibility_issues": len(analysis.accessibility_issues),
            "visual_issues": len(analysis.visual_issues),
            "automation_scripts": len(analysis.automation_scripts),
            "bug_predictions": len(analysis.bug_predictions),
            "changes": len(analysis.changes),
            "coverage_percentage": cov.coverage_percentage if cov else 0.0,
        },
    }


@router.get("/elements/{analysis_id}")
def get_detected_elements(
    analysis_id: int,
    element_type: str | None = None,
    db: Session = Depends(get_db),
):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    query = db.query(DetectedElement).filter(DetectedElement.analysis_id == analysis_id)
    if element_type and element_type != "all":
        query = query.filter(DetectedElement.element_type == element_type)
    items = query.order_by(DetectedElement.id.asc()).all()

    type_counts: dict[str, int] = {}
    for el in db.query(DetectedElement).filter(DetectedElement.analysis_id == analysis_id).all():
        type_counts[el.element_type] = type_counts.get(el.element_type, 0) + 1

    return {
        "analysis_id": analysis_id,
        "total": len(items),
        "type_counts": type_counts,
        "elements": [
            {
                "id": el.id,
                "element_type": el.element_type,
                "element_name": el.element_name,
                "html_tag": el.html_tag,
                "element_id": el.element_id,
                "placeholder": el.placeholder,
                "required": el.required,
                "accessible_name": el.accessible_name,
                "selector": el.selector,
                "alternative_selectors": el.alternative_selectors,
                "attributes": el.attributes,
                "bounding_box": el.bounding_box,
                "is_visible": el.is_visible,
                "is_eligible_for_coverage": el.is_eligible_for_coverage,
            }
            for el in items
        ],
    }


@router.post("/agents/run/{analysis_id}")
async def run_agents_for_analysis(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    analysis = await run_master_orchestrator(db, analysis)
    return {
        "analysis": _serialize_analysis(analysis),
        "agents": get_agent_statuses(analysis_id, db)["agents"],
    }


@router.get("/agents/status/{analysis_id}")
def get_agent_statuses(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    rows = (
        db.query(AgentExecution)
        .filter(AgentExecution.analysis_id == analysis_id)
        .order_by(AgentExecution.agent_order.asc())
        .all()
    )
    return {
        "analysis_id": analysis_id,
        "ai_mode": analysis.ai_mode,
        "agents": [
            {
                "id": r.id,
                "agent_order": r.agent_order,
                "agent_name": r.agent_name,
                "agent_role": r.agent_role,
                "status": r.status,
                "started_at": r.started_at.isoformat() if r.started_at else None,
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
                "duration_ms": r.duration_ms,
                "summary": r.summary,
                "output_json": r.output_json,
                "logs": r.logs or [],
                "error_message": r.error_message,
            }
            for r in rows
        ],
    }


@router.get("/agents/stream/{analysis_id}")
async def stream_agent_statuses(analysis_id: int):
    """Server-Sent Events stream of live agent execution status updates."""
    db_check = SessionLocal()
    try:
        exists = db_check.query(WebsiteAnalysis.id).filter(WebsiteAnalysis.id == analysis_id).first()
    finally:
        db_check.close()
    if not exists:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    async def event_generator():
        for _ in range(150):  # max ~60s stream
            db_tick = SessionLocal()
            try:
                payload = get_agent_statuses(analysis_id, db_tick)
            finally:
                db_tick.close()
            yield f"data: {json.dumps(payload)}\n\n"
            agents = payload.get("agents", [])
            if agents and all(a["status"] in ("Completed", "Failed") for a in agents):
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history")
def get_analysis_history(
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    q = db.query(WebsiteAnalysis)
    if current_user is not None:
        q = q.filter(WebsiteAnalysis.user_id == current_user.id)
    rows = q.order_by(WebsiteAnalysis.created_at.desc()).all()
    history = []
    for a in rows:
        cov = (
            db.query(CoverageReport)
            .filter(CoverageReport.analysis_id == a.id)
            .order_by(CoverageReport.id.desc())
            .first()
        )
        history.append(
            {
                **_serialize_analysis(a),
                "elements_count": db.query(func.count(DetectedElement.id)).filter(DetectedElement.analysis_id == a.id).scalar() or 0,
                "test_cases_count": db.query(func.count(TestCase.id)).filter(TestCase.analysis_id == a.id).scalar() or 0,
                "coverage_percentage": cov.coverage_percentage if cov else 0.0,
            }
        )
    return {"history": history}


@router.delete("/analysis/{analysis_id}")
def delete_analysis(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    db.delete(analysis)
    db.commit()
    return {"deleted": True, "analysis_id": analysis_id}


@router.get("/screenshots/{filename}")
def get_screenshot(filename: str):
    safe_name = Path(filename).name
    target = SCREENSHOTS_DIR / safe_name
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Screenshot not found.")
    return FileResponse(str(target), media_type="image/png")


@router.get("/settings")
def get_settings():
    return {
        "llm": llm_client.get_runtime_config(),
        "security": {
            "analysis_timeout_seconds": settings.ANALYSIS_TIMEOUT_SECONDS,
            "max_page_size_bytes": settings.MAX_PAGE_SIZE_BYTES,
            "allow_private_networks": settings.ALLOW_PRIVATE_NETWORKS,
            "allow_automation_execution": settings.ALLOW_AUTOMATION_EXECUTION,
        },
    }


@router.put("/settings")
def update_settings(payload: SettingsUpdateRequest):
    if payload.llm_provider is not None:
        settings.LLM_PROVIDER = payload.llm_provider.strip().lower()
    if payload.llm_model is not None:
        settings.LLM_MODEL = payload.llm_model.strip()
    if payload.llm_base_url is not None:
        settings.LLM_BASE_URL = payload.llm_base_url.strip()
    if payload.llm_api_key is not None and payload.llm_api_key != "***":
        settings.LLM_API_KEY = payload.llm_api_key.strip()
    if payload.analysis_timeout_seconds is not None:
        settings.ANALYSIS_TIMEOUT_SECONDS = max(5, min(60, payload.analysis_timeout_seconds))
    if payload.allow_automation_execution is not None:
        settings.ALLOW_AUTOMATION_EXECUTION = payload.allow_automation_execution
    return get_settings()


@router.post("/seed-demo")
async def seed_demo_analysis(
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Populate a realistic sample website analysis record in SQLite for instant demonstration."""
    from seed_demo import SAMPLE_HTML
    from app.services.element_detector import compute_dom_fingerprint, extract_elements_from_html

    user = current_user or db.query(User).first()
    analysis = WebsiteAnalysis(
        user_id=user.id if user else None,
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

    analysis = await run_master_orchestrator(
        db,
        analysis,
        extra_scan_data={
            "api_links": [{"href": "https://demo-portal.example.org/api-docs", "text": "API Docs"}],
            "html_excerpt": "Sign in to Cloud Portal Work Email Password Region Search documentation",
        },
    )
    return {"analysis": _serialize_analysis(analysis)}
