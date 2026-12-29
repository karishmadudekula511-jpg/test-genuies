"""Routes for Test Cases, Coverage, Risk, Accessibility, Visual, Responsive, Bugs, API Scenarios, and Test Data."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AccessibilityIssue,
    AnalysisSnapshot,
    ApiScenario,
    BugPrediction,
    CoverageReport,
    DetectedElement,
    ResponsiveCheck,
    TestCase,
    TestData,
    TestExecutionResult,
    VisualIssue,
    WebsiteAnalysis,
)
from app.schemas import (
    DuplicateActionRequest,
    GenerateForElementRequest,
    TestCaseCreate,
    TestCaseUpdate,
)
from app.services.coverage_analyzer import calculate_element_coverage
from app.services.test_generator import (
    detect_duplicate_test_cases,
    generate_synthetic_test_data,
    generate_targeted_test_case_for_element,
    generate_test_cases_for_analysis,
    predict_potential_bugs,
)
from app.services.visual_analyzer import compare_screenshots

router = APIRouter(prefix="/api", tags=["Testing & Quality Modules"])


def _serialize_tc(tc: TestCase) -> dict[str, Any]:
    return {
        "id": tc.id,
        "analysis_id": tc.analysis_id,
        "related_element_id": tc.related_element_id,
        "case_code": tc.case_code,
        "scenario": tc.scenario,
        "description": tc.description,
        "preconditions": tc.preconditions,
        "test_steps": tc.test_steps or [],
        "test_data": tc.test_data,
        "expected_result": tc.expected_result,
        "priority": tc.priority,
        "category": tc.category,
        "related_element_label": tc.related_element_label,
        "generation_reason": tc.generation_reason,
        "confidence_level": tc.confidence_level,
        "assumptions": tc.assumptions,
        "risk_reason": tc.risk_reason,
        "is_inferred": tc.is_inferred,
        "status": tc.status,
        "tester_notes": tc.tester_notes,
        "needs_review": tc.needs_review,
        "created_at": tc.created_at.isoformat() if tc.created_at else None,
        "updated_at": tc.updated_at.isoformat() if tc.updated_at else None,
    }


def _recalculate_coverage(db: Session, analysis_id: int) -> dict[str, Any]:
    elements = [
        {
            "id": e.id,
            "element_type": e.element_type,
            "element_name": e.element_name,
            "selector": e.selector,
            "is_eligible_for_coverage": e.is_eligible_for_coverage,
        }
        for e in db.query(DetectedElement).filter(DetectedElement.analysis_id == analysis_id).all()
    ]
    cases = [
        {"id": t.id, "related_element_id": t.related_element_id}
        for t in db.query(TestCase).filter(TestCase.analysis_id == analysis_id).all()
    ]
    cov = calculate_element_coverage(elements, cases)
    db.query(CoverageReport).filter(CoverageReport.analysis_id == analysis_id).delete()
    db.add(
        CoverageReport(
            analysis_id=analysis_id,
            total_eligible_elements=cov["total_eligible_elements"],
            covered_elements=cov["covered_elements"],
            uncovered_elements=cov["uncovered_elements"],
            coverage_percentage=cov["coverage_percentage"],
            breakdown_by_type=cov["breakdown_by_type"],
            uncovered_element_ids=cov["uncovered_element_ids"],
            missing_scenarios=cov["missing_scenarios"],
        )
    )
    db.commit()
    return cov


@router.post("/testcases/generate/{analysis_id}")
async def generate_testcases(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    elements = [
        {
            "id": e.id,
            "element_type": e.element_type,
            "element_name": e.element_name,
            "html_tag": e.html_tag,
            "placeholder": e.placeholder,
            "required": e.required,
            "accessible_name": e.accessible_name,
            "selector": e.selector,
            "attributes": e.attributes,
            "is_eligible_for_coverage": e.is_eligible_for_coverage,
        }
        for e in analysis.elements
    ]
    cases, ai_mode = await generate_test_cases_for_analysis(
        {
            "url": analysis.url,
            "page_title": analysis.page_title,
            "page_purpose": analysis.page_purpose,
        },
        elements,
    )

    db.query(TestCase).filter(TestCase.analysis_id == analysis_id).delete()
    db.commit()

    saved: list[TestCase] = []
    for tc in cases:
        row = TestCase(analysis_id=analysis_id, **tc)
        db.add(row)
        saved.append(row)
    analysis.ai_mode = ai_mode
    db.commit()
    for r in saved:
        db.refresh(r)

    cov = _recalculate_coverage(db, analysis_id)
    return {
        "ai_mode": ai_mode,
        "generated_count": len(saved),
        "coverage": cov,
        "test_cases": [_serialize_tc(r) for r in saved],
    }


@router.post("/testcases/for-element/{analysis_id}")
def generate_for_element(
    analysis_id: int,
    payload: GenerateForElementRequest,
    db: Session = Depends(get_db),
):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    el = (
        db.query(DetectedElement)
        .filter(DetectedElement.id == payload.element_id, DetectedElement.analysis_id == analysis_id)
        .first()
    )
    if not el:
        raise HTTPException(status_code=404, detail="Detected element not found.")

    existing_count = db.query(TestCase).filter(TestCase.analysis_id == analysis_id).count()
    cases = generate_targeted_test_case_for_element(
        {"url": analysis.url},
        {
            "id": el.id,
            "element_type": el.element_type,
            "element_name": el.element_name,
            "html_tag": el.html_tag,
            "placeholder": el.placeholder,
            "required": el.required,
            "accessible_name": el.accessible_name,
            "selector": el.selector,
            "attributes": el.attributes,
        },
        existing_count=existing_count,
    )
    created = []
    for c in cases:
        row = TestCase(analysis_id=analysis_id, **c)
        db.add(row)
        db.flush()
        created.append(_serialize_tc(row))
    db.commit()

    cov = _recalculate_coverage(db, analysis_id)
    return {"created": created, "coverage": cov}


@router.post("/testcases/{analysis_id}")
def create_test_case(
    analysis_id: int,
    payload: TestCaseCreate,
    db: Session = Depends(get_db),
):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    existing_count = db.query(TestCase).filter(TestCase.analysis_id == analysis_id).count()
    row = TestCase(
        analysis_id=analysis_id,
        case_code=f"TC-{existing_count + 1:03d}",
        scenario=payload.scenario,
        description=payload.description,
        preconditions=payload.preconditions,
        test_steps=payload.test_steps,
        test_data=payload.test_data,
        expected_result=payload.expected_result,
        priority=payload.priority,
        category=payload.category,
        related_element_id=payload.related_element_id,
        related_element_label=payload.related_element_label,
        generation_reason=payload.generation_reason,
        confidence_level=payload.confidence_level,
        assumptions=payload.assumptions,
        risk_reason=payload.risk_reason,
        is_inferred=payload.is_inferred,
        status="Not Executed",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    _recalculate_coverage(db, analysis_id)
    return {"test_case": _serialize_tc(row)}


@router.get("/testcases/{analysis_id}")
def get_test_cases(
    analysis_id: int,
    category: str | None = None,
    priority: str | None = None,
    status: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    q = db.query(TestCase).filter(TestCase.analysis_id == analysis_id)
    if category and category != "all":
        q = q.filter(TestCase.category == category)
    if priority and priority != "all":
        q = q.filter(TestCase.priority == priority)
    if status and status != "all":
        q = q.filter(TestCase.status == status)

    rows = q.order_by(TestCase.id.asc()).all()
    if search:
        s_low = search.lower()
        rows = [
            r
            for r in rows
            if s_low in (r.scenario or "").lower()
            or s_low in (r.case_code or "").lower()
            or s_low in (r.description or "").lower()
            or s_low in (r.related_element_label or "").lower()
        ]

    executions = (
        db.query(TestExecutionResult)
        .filter(TestExecutionResult.analysis_id == analysis_id)
        .order_by(TestExecutionResult.executed_at.desc())
        .limit(50)
        .all()
    )

    return {
        "analysis_id": analysis_id,
        "total": len(rows),
        "test_cases": [_serialize_tc(r) for r in rows],
        "execution_results": [
            {
                "id": er.id,
                "test_case_id": er.test_case_id,
                "execution_status": er.execution_status,
                "execution_mode": er.execution_mode,
                "duration_ms": er.duration_ms,
                "actual_result": er.actual_result,
                "executed_at": er.executed_at.isoformat() if er.executed_at else None,
            }
            for er in executions
        ],
    }


@router.put("/testcases/{test_case_id}")
def update_test_case(
    test_case_id: int,
    payload: TestCaseUpdate,
    db: Session = Depends(get_db),
):
    tc = db.query(TestCase).filter(TestCase.id == test_case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found.")

    prev_status = tc.status
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(tc, k, v)

    # Keep execution results separate from scenario definition
    if "status" in data and data["status"] != prev_status and data["status"] in ("Pass", "Fail", "Blocked"):
        db.add(
            TestExecutionResult(
                analysis_id=tc.analysis_id,
                test_case_id=tc.id,
                execution_status=data["status"],
                execution_mode="manual",
                actual_result=payload.tester_notes or f"Tester marked status as {data['status']}.",
            )
        )

    db.commit()
    db.refresh(tc)
    return {"test_case": _serialize_tc(tc)}


@router.delete("/testcases/{test_case_id}")
def delete_test_case(test_case_id: int, db: Session = Depends(get_db)):
    tc = db.query(TestCase).filter(TestCase.id == test_case_id).first()
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found.")
    analysis_id = tc.analysis_id
    db.delete(tc)
    db.commit()
    _recalculate_coverage(db, analysis_id)
    return {"deleted": True, "test_case_id": test_case_id}


@router.post("/testcases/{analysis_id}/duplicates/check")
def check_duplicates(analysis_id: int, db: Session = Depends(get_db)):
    rows = db.query(TestCase).filter(TestCase.analysis_id == analysis_id).order_by(TestCase.id.asc()).all()
    payload = [
        {
            "id": r.id,
            "case_code": r.case_code,
            "scenario": r.scenario,
            "description": r.description,
        }
        for r in rows
    ]
    dups = detect_duplicate_test_cases(payload)
    return {"analysis_id": analysis_id, "duplicates": dups}


@router.post("/testcases/{analysis_id}/duplicates/merge")
def merge_duplicates(
    analysis_id: int,
    payload: DuplicateActionRequest,
    db: Session = Depends(get_db),
):
    keep = db.query(TestCase).filter(TestCase.id == payload.keep_id, TestCase.analysis_id == analysis_id).first()
    if not keep:
        raise HTTPException(status_code=404, detail="Original test case to keep not found.")

    removed = 0
    for rid in payload.remove_ids:
        if rid == payload.keep_id:
            continue
        dup = db.query(TestCase).filter(TestCase.id == rid, TestCase.analysis_id == analysis_id).first()
        if dup:
            if dup.tester_notes:
                keep.tester_notes = ((keep.tester_notes or "") + f"\n[Merged {dup.case_code}]: {dup.tester_notes}").strip()
            db.delete(dup)
            removed += 1
    db.commit()
    _recalculate_coverage(db, analysis_id)
    return {"merged": True, "removed_count": removed, "kept_id": keep.id}


@router.get("/coverage/{analysis_id}")
def get_coverage(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    cov = _recalculate_coverage(db, analysis_id)
    return {"analysis_id": analysis_id, "coverage_type": "Detected Element Coverage (not code coverage)", **cov}


@router.get("/risk/{analysis_id}")
def get_risk_analysis(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    cases = db.query(TestCase).filter(TestCase.analysis_id == analysis_id).order_by(TestCase.id.asc()).all()
    counts = {"High": 0, "Medium": 0, "Low": 0}
    for c in cases:
        counts[c.priority] = counts.get(c.priority, 0) + 1
    return {
        "analysis_id": analysis_id,
        "distribution": counts,
        "test_cases": [_serialize_tc(c) for c in cases],
    }


@router.get("/accessibility/{analysis_id}")
def get_accessibility(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    issues = db.query(AccessibilityIssue).filter(AccessibilityIssue.analysis_id == analysis_id).all()
    sev_counts: dict[str, int] = {}
    for i in issues:
        sev_counts[i.severity] = sev_counts.get(i.severity, 0) + 1
    return {
        "analysis_id": analysis_id,
        "disclaimer": "Automated accessibility indicator checks only; does not represent a complete WCAG certification.",
        "severity_counts": sev_counts,
        "issues": [
            {
                "id": i.id,
                "issue_title": i.issue_title,
                "affected_element": i.affected_element,
                "selector": i.selector,
                "severity": i.severity,
                "rule_code": i.rule_code,
                "explanation": i.explanation,
                "suggested_fix": i.suggested_fix,
            }
            for i in issues
        ],
    }


@router.get("/visual/{analysis_id}")
def get_visual_issues(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    issues = db.query(VisualIssue).filter(VisualIssue.analysis_id == analysis_id).all()
    return {
        "analysis_id": analysis_id,
        "screenshot_path": analysis.screenshot_path,
        "disclaimer": "Findings represent automated visual heuristics requiring tester verification, not confirmed production defects.",
        "issues": [
            {
                "id": v.id,
                "issue_description": v.issue_description,
                "location": v.location,
                "severity": v.severity,
                "heuristic_type": v.heuristic_type,
                "is_verified_defect": v.is_verified_defect,
                "suggested_improvement": v.suggested_improvement,
                "screenshot_path": v.screenshot_path,
            }
            for v in issues
        ],
    }


@router.get("/visual/{analysis_id}/compare")
def compare_visual_sessions(analysis_id: int, db: Session = Depends(get_db)):
    curr = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not curr:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    prev_snap = (
        db.query(AnalysisSnapshot)
        .filter(
            AnalysisSnapshot.domain == curr.domain,
            AnalysisSnapshot.analysis_id != curr.id,
        )
        .order_by(AnalysisSnapshot.created_at.desc())
        .first()
    )
    if not prev_snap:
        return {"compared": False, "reason": f"No previous analysis session found for domain '{curr.domain}'."}

    result = compare_screenshots(prev_snap.screenshot_path, curr.screenshot_path)
    result["previous_analysis_id"] = prev_snap.analysis_id
    result["current_analysis_id"] = curr.id
    return result


@router.get("/responsive/{analysis_id}")
def get_responsive_checks(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    rows = db.query(ResponsiveCheck).filter(ResponsiveCheck.analysis_id == analysis_id).all()
    return {
        "analysis_id": analysis_id,
        "viewports": [
            {
                "id": r.id,
                "viewport_name": r.viewport_name,
                "width": r.width,
                "height": r.height,
                "has_horizontal_overflow": r.has_horizontal_overflow,
                "overflow_px": r.overflow_px,
                "visible_elements_count": r.visible_elements_count,
                "hidden_nav_items": r.hidden_nav_items,
                "clipped_elements_count": r.clipped_elements_count,
                "layout_notes": r.layout_notes,
                "screenshot_path": r.screenshot_path,
            }
            for r in rows
        ],
    }


@router.get("/bugs/{analysis_id}")
def get_bug_predictions(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    # Refresh predictions using latest execution results
    elements = [{"id": e.id, "element_type": e.element_type, "required": e.required, "selector": e.selector, "attributes": e.attributes, "is_eligible_for_coverage": e.is_eligible_for_coverage} for e in analysis.elements]
    a11y = [{"severity": a.severity, "affected_element": a.affected_element, "explanation": a.explanation} for a in analysis.accessibility_issues]
    vis = [{"severity": v.severity, "location": v.location, "issue_description": v.issue_description} for v in analysis.visual_issues]
    tcs = [{"id": t.id, "related_element_id": t.related_element_id} for t in analysis.test_cases]
    execs = [
        {"test_case_id": er.test_case_id, "execution_status": er.execution_status, "actual_result": er.actual_result}
        for er in db.query(TestExecutionResult).filter(TestExecutionResult.analysis_id == analysis_id).all()
    ]
    preds = predict_potential_bugs(elements, a11y, vis, tcs, execs)
    db.query(BugPrediction).filter(BugPrediction.analysis_id == analysis_id).delete()
    saved = []
    for p in preds:
        row = BugPrediction(analysis_id=analysis_id, **p)
        db.add(row)
        db.flush()
        saved.append(row)
    db.commit()

    return {
        "analysis_id": analysis_id,
        "disclaimer": "Predictive risk indicators based on DOM structure and recorded execution results. Predictions are not confirmed defects until verified.",
        "predictions": [
            {
                "id": p.id,
                "potential_issue": p.potential_issue,
                "related_element": p.related_element,
                "risk_level": p.risk_level,
                "explanation": p.explanation,
                "suggested_test": p.suggested_test,
                "evidence_source": p.evidence_source,
            }
            for p in saved
        ],
    }


@router.get("/api-scenarios/{analysis_id}")
def get_api_scenarios(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    rows = db.query(ApiScenario).filter(ApiScenario.analysis_id == analysis_id).all()
    return {
        "analysis_id": analysis_id,
        "scenarios": [
            {
                "id": s.id,
                "endpoint": s.endpoint,
                "http_method": s.http_method,
                "source_reference": s.source_reference,
                "request_params": s.request_params,
                "expected_status_codes": s.expected_status_codes,
                "scenario_title": s.scenario_title,
                "validation_notes": s.validation_notes,
            }
            for s in rows
        ],
    }


@router.post("/api-scenarios/probe")
async def probe_api_endpoint(payload: dict):
    """Execute a safe read-only HTTP probe (GET/HEAD/OPTIONS) against a validated public URL."""
    import time
    import httpx
    from app.utils.security import URLSecurityError, validate_public_url

    raw_url = str(payload.get("url") or "").strip()
    method = str(payload.get("method") or "GET").strip().upper()
    if method not in ("GET", "HEAD", "OPTIONS"):
        raise HTTPException(
            status_code=400,
            detail="Only safe read-only HTTP methods (GET, HEAD, OPTIONS) are permitted for live API probing.",
        )

    try:
        normalized_url, _ = validate_public_url(raw_url)
    except URLSecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            resp = await client.request(
                method,
                normalized_url,
                headers={"User-Agent": "TestGeniusAI-API-Probe/1.0"},
            )
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "url": normalized_url,
            "method": method,
            "status_code": resp.status_code,
            "duration_ms": elapsed_ms,
            "content_type": resp.headers.get("content-type", ""),
            "headers": {k: v for k, v in list(resp.headers.items())[:12]},
            "body_preview": (resp.text or "")[:800] if method != "HEAD" else "",
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"API probe request failed: {exc}")


@router.get("/testdata/{analysis_id}")
def get_test_data(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    rows = db.query(TestData).filter(TestData.analysis_id == analysis_id).all()
    return {
        "analysis_id": analysis_id,
        "items": [
            {
                "id": r.id,
                "category": r.category,
                "field_name": r.field_name,
                "sample_value": r.sample_value,
                "description": r.description,
                "is_synthetic": r.is_synthetic,
            }
            for r in rows
        ],
    }


@router.post("/testdata/generate/{analysis_id}")
def regenerate_test_data(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    elements = [
        {"element_type": e.element_type, "element_name": e.element_name, "selector": e.selector}
        for e in analysis.elements
    ]
    items = generate_synthetic_test_data(elements)
    db.query(TestData).filter(TestData.analysis_id == analysis_id).delete()
    saved = []
    for item in items:
        row = TestData(analysis_id=analysis_id, **item)
        db.add(row)
        db.flush()
        saved.append(row)
    db.commit()
    return {
        "analysis_id": analysis_id,
        "items": [
            {
                "id": r.id,
                "category": r.category,
                "field_name": r.field_name,
                "sample_value": r.sample_value,
                "description": r.description,
                "is_synthetic": r.is_synthetic,
            }
            for r in saved
        ],
    }
