"""Routes for Automation Scripts, Website Changes & Self-Healing, AI Chatbot, and Reports/Exports."""

from __future__ import annotations

import io
import json
import zipfile
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.agents.automation_agent import build_playwright_script
from app.database import get_db
from app.models import (
    AutomationScript,
    ChatHistory,
    CoverageReport,
    DetectedElement,
    GeneratedReport,
    TestCase,
    TestExecutionResult,
    User,
    WebsiteAnalysis,
    WebsiteChange,
)
from app.routes.auth import get_optional_current_user
from app.schemas import (
    AutomationExecuteRequest,
    AutomationGenerateRequest,
    AutomationScriptUpdate,
    ChatRequest,
    HealingApplyRequest,
)
from app.services.automation_runner import execute_approved_script
from app.services.coverage_analyzer import calculate_element_coverage
from app.services.excel_exporter import generate_excel_report
from app.services.llm_client import llm_client
from app.services.pdf_exporter import generate_pdf_report

router = APIRouter(prefix="/api", tags=["Automation, Changes, Chat & Reports"])


def _serialize_script(sc: AutomationScript) -> dict[str, Any]:
    return {
        "id": sc.id,
        "analysis_id": sc.analysis_id,
        "test_case_id": sc.test_case_id,
        "script_name": sc.script_name,
        "framework": sc.framework,
        "target_url": sc.target_url,
        "selectors_used": sc.selectors_used or [],
        "script_content": sc.script_content,
        "is_approved": sc.is_approved,
        "last_execution_status": sc.last_execution_status,
        "last_execution_output": sc.last_execution_output,
        "created_at": sc.created_at.isoformat() if sc.created_at else None,
        "updated_at": sc.updated_at.isoformat() if sc.updated_at else None,
    }


@router.get("/automation/{analysis_id}")
def get_automation_scripts(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    scripts = (
        db.query(AutomationScript)
        .filter(AutomationScript.analysis_id == analysis_id)
        .order_by(AutomationScript.id.desc())
        .all()
    )
    return {"analysis_id": analysis_id, "scripts": [_serialize_script(s) for s in scripts]}


@router.post("/automation/generate/{analysis_id}")
def generate_automation_scripts(
    analysis_id: int,
    payload: AutomationGenerateRequest,
    db: Session = Depends(get_db),
):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    q = db.query(TestCase).filter(TestCase.analysis_id == analysis_id)
    if payload.test_case_ids:
        q = q.filter(TestCase.id.in_(payload.test_case_ids))
    selected_cases = q.order_by(TestCase.id.asc()).all()
    if not selected_cases:
        raise HTTPException(status_code=400, detail="No test cases found to convert to scripts.")

    elements_by_id = {
        e.id: {
            "id": e.id,
            "selector": e.selector,
            "element_type": e.element_type,
            "element_name": e.element_name,
        }
        for e in analysis.elements
    }

    created = []
    target_url = analysis.final_url or analysis.url
    for tc in selected_cases[:15]:
        tc_dict = {
            "id": tc.id,
            "case_code": tc.case_code,
            "scenario": tc.scenario,
            "test_data": tc.test_data,
            "category": tc.category,
            "priority": tc.priority,
        }
        el_dict = elements_by_id.get(tc.related_element_id)
        sc_data = build_playwright_script(target_url, tc_dict, el_dict)
        row = AutomationScript(analysis_id=analysis_id, **sc_data)
        db.add(row)
        db.flush()
        created.append(row)
    db.commit()

    return {
        "analysis_id": analysis_id,
        "generated_count": len(created),
        "scripts": [_serialize_script(s) for s in created],
    }


@router.put("/automation/script/{script_id}")
def update_automation_script(
    script_id: int,
    payload: AutomationScriptUpdate,
    db: Session = Depends(get_db),
):
    sc = db.query(AutomationScript).filter(AutomationScript.id == script_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Automation script not found.")
    sc.script_content = payload.script_content
    if payload.is_approved is not None:
        sc.is_approved = payload.is_approved
    db.commit()
    db.refresh(sc)
    return {"script": _serialize_script(sc)}


@router.post("/automation/execute/{analysis_id}")
async def execute_automation_script(
    analysis_id: int,
    payload: AutomationExecuteRequest,
    db: Session = Depends(get_db),
):
    sc = (
        db.query(AutomationScript)
        .filter(AutomationScript.id == payload.script_id, AutomationScript.analysis_id == analysis_id)
        .first()
    )
    if not sc:
        raise HTTPException(status_code=404, detail="Automation script not found.")

    if not payload.approve_execution and not sc.is_approved:
        raise HTTPException(
            status_code=400,
            detail="Explicit user review and approval is required before executing generated scripts.",
        )

    sc.is_approved = True
    result = await execute_approved_script(sc.script_content, sc.target_url)
    sc.last_execution_status = result["status"]
    sc.last_execution_output = result["output"]

    if sc.test_case_id:
        db.add(
            TestExecutionResult(
                analysis_id=analysis_id,
                test_case_id=sc.test_case_id,
                automation_script_id=sc.id,
                execution_status=result["status"],
                execution_mode="playwright",
                duration_ms=result["duration_ms"],
                actual_result=result["output"][:1000],
                logs=result["output"],
                screenshot_path=result.get("screenshot_path"),
            )
        )
        tc = db.query(TestCase).filter(TestCase.id == sc.test_case_id).first()
        if tc and result["status"] in ("Pass", "Fail", "Blocked"):
            tc.status = result["status"]

    db.commit()
    db.refresh(sc)
    return {"script": _serialize_script(sc), "execution": result}


@router.get("/automation/download/{script_id}")
def download_automation_script(script_id: int, db: Session = Depends(get_db)):
    sc = db.query(AutomationScript).filter(AutomationScript.id == script_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Automation script not found.")
    return PlainTextResponse(
        content=sc.script_content,
        media_type="text/x-python",
        headers={"Content-Disposition": f'attachment; filename="{sc.script_name}"'},
    )


@router.get("/executions")
def get_execution_history(
    analysis_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Return test execution history scoped to the authenticated user."""
    q = db.query(TestExecutionResult).join(
        WebsiteAnalysis, TestExecutionResult.analysis_id == WebsiteAnalysis.id
    )
    if current_user is not None:
        q = q.filter(WebsiteAnalysis.user_id == current_user.id)
    if analysis_id is not None:
        q = q.filter(TestExecutionResult.analysis_id == analysis_id)

    rows = q.order_by(TestExecutionResult.executed_at.desc()).limit(100).all()
    return {
        "executions": [
            {
                "id": r.id,
                "analysis_id": r.analysis_id,
                "test_case_id": r.test_case_id,
                "case_code": r.test_case.case_code if r.test_case else None,
                "scenario": r.test_case.scenario if r.test_case else None,
                "automation_script_id": r.automation_script_id,
                "execution_status": r.execution_status,
                "execution_mode": r.execution_mode,
                "duration_ms": r.duration_ms,
                "actual_result": r.actual_result,
                "logs": r.logs,
                "screenshot_path": r.screenshot_path,
                "executed_at": r.executed_at.isoformat() if r.executed_at else None,
            }
            for r in rows
        ]
    }


@router.get("/changes/{analysis_id}")
def get_website_changes(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    changes = db.query(WebsiteChange).filter(WebsiteChange.analysis_id == analysis_id).all()
    prev_analysis = None
    if changes and changes[0].previous_analysis_id:
        prev_obj = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == changes[0].previous_analysis_id).first()
        if prev_obj:
            prev_analysis = {
                "id": prev_obj.id,
                "url": prev_obj.url,
                "created_at": prev_obj.created_at.isoformat() if prev_obj.created_at else None,
            }

    return {
        "analysis_id": analysis_id,
        "previous_analysis": prev_analysis,
        "changes": [
            {
                "id": c.id,
                "change_type": c.change_type,
                "element_summary": c.element_summary,
                "previous_value": c.previous_value,
                "current_value": c.current_value,
                "suggested_test_update": c.suggested_test_update,
                "healing_selector_suggestion": c.healing_selector_suggestion,
                "healing_reason": c.healing_reason,
                "healing_applied": c.healing_applied,
            }
            for c in changes
        ],
    }


@router.post("/changes/{analysis_id}/apply-healing")
def apply_self_healing(
    analysis_id: int,
    payload: HealingApplyRequest,
    db: Session = Depends(get_db),
):
    ch = (
        db.query(WebsiteChange)
        .filter(WebsiteChange.id == payload.change_id, WebsiteChange.analysis_id == analysis_id)
        .first()
    )
    if not ch or not ch.healing_selector_suggestion:
        raise HTTPException(status_code=404, detail="Self-healing suggestion not found.")

    updated_scripts = 0
    old_sel = ch.previous_value or ""
    new_sel = ch.healing_selector_suggestion
    scripts = db.query(AutomationScript).filter(AutomationScript.analysis_id == analysis_id).all()
    for sc in scripts:
        if payload.script_id and sc.id != payload.script_id:
            continue
        if old_sel and old_sel in sc.script_content:
            sc.script_content = sc.script_content.replace(old_sel, new_sel)
            sc.selectors_used = [new_sel if s == old_sel else s for s in (sc.selectors_used or [])]
            updated_scripts += 1

    ch.healing_applied = True
    db.commit()
    return {"applied": True, "updated_scripts": updated_scripts, "new_selector": new_sel}


@router.get("/chat/{analysis_id}")
def get_chat_history(analysis_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(ChatHistory)
        .filter(ChatHistory.analysis_id == analysis_id)
        .order_by(ChatHistory.created_at.asc())
        .all()
    )
    return {
        "analysis_id": analysis_id,
        "messages": [
            {
                "id": r.id,
                "role": r.role,
                "message": r.message,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }


@router.post("/chat")
async def chat_with_analysis(payload: ChatRequest, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == payload.analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    db.add(ChatHistory(analysis_id=analysis.id, role="user", message=payload.message))
    db.commit()

    elements = analysis.elements
    cases = analysis.test_cases
    a11y = analysis.accessibility_issues
    visual = analysis.visual_issues
    cov = calculate_element_coverage(
        [
            {
                "id": e.id,
                "element_type": e.element_type,
                "element_name": e.element_name,
                "selector": e.selector,
                "is_eligible_for_coverage": e.is_eligible_for_coverage,
            }
            for e in elements
        ],
        [{"id": t.id, "related_element_id": t.related_element_id} for t in cases],
    )

    reply_text = None
    if llm_client.is_live_configured():
        context_blob = {
            "url": analysis.url,
            "page_title": analysis.page_title,
            "page_purpose": analysis.page_purpose,
            "elements_count": len(elements),
            "coverage": cov,
            "test_cases": [
                {
                    "code": t.case_code,
                    "category": t.category,
                    "priority": t.priority,
                    "scenario": t.scenario,
                    "risk_reason": t.risk_reason,
                    "status": t.status,
                }
                for t in cases[:25]
            ],
            "accessibility_issues": [
                {"title": a.issue_title, "severity": a.severity, "element": a.affected_element}
                for a in a11y[:12]
            ],
            "visual_issues": [
                {"desc": v.issue_description, "severity": v.severity}
                for v in visual[:8]
            ],
        }
        reply_text, _ = await llm_client.complete_text(
            "You are TestGenius AI Assistant. Answer strictly using the provided website analysis data. Never fabricate results or test passes.",
            f"Analysis Context:\n{context_blob}\n\nUser Question: {payload.message}",
        )

    if not reply_text:
        reply_text = _build_grounded_chat_reply(payload.message, analysis, elements, cases, a11y, visual, cov)

    assistant_row = ChatHistory(
        analysis_id=analysis.id,
        role="assistant",
        message=reply_text,
        context_refs={"analysis_id": analysis.id, "coverage_pct": cov["coverage_percentage"]},
    )
    db.add(assistant_row)
    db.commit()
    db.refresh(assistant_row)

    return {
        "analysis_id": analysis.id,
        "reply": reply_text,
        "created_at": assistant_row.created_at.isoformat() if assistant_row.created_at else None,
    }


def _build_grounded_chat_reply(
    query: str,
    analysis: WebsiteAnalysis,
    elements: list[DetectedElement],
    cases: list[TestCase],
    a11y: list,
    visual: list,
    cov: dict[str, Any],
) -> str:
    q = query.lower()

    if "uncovered" in q or "coverage" in q or "missing" in q:
        uncovered = cov.get("missing_scenarios", [])
        if not uncovered:
            return (
                f"Element coverage for {analysis.url} is currently {cov['coverage_percentage']}% "
                f"({cov['covered_elements']}/{cov['total_eligible_elements']} eligible elements covered). All detected interactive elements have mapped scenarios."
            )
        lines = [f"- **{u['element_name']}** (`{u['selector']}`, {u['element_type']}): {u['suggested_scenario']}" for u in uncovered[:6]]
        return (
            f"Current Detected Element Coverage for **{analysis.url}** is **{cov['coverage_percentage']}%** "
            f"({cov['covered_elements']}/{cov['total_eligible_elements']} eligible elements).\n\n"
            f"Top uncovered elements:\n" + "\n".join(lines)
        )

    if "high priority" in q or "priority" in q or "risk" in q:
        highs = [c for c in cases if c.priority == "High"]
        if not highs:
            return f"There are currently 0 High-priority test cases out of {len(cases)} total scenarios for {analysis.url}."
        lines = [f"- **{c.case_code}** ({c.scenario}): {c.risk_reason or 'Critical interactive or security-facing control.'}" for c in highs[:5]]
        return f"**{len(highs)}** test cases are classified as **High Priority** for {analysis.url}:\n" + "\n".join(lines)

    if "accessibility" in q or "a11y" in q or "label" in q or "alt" in q:
        if not a11y:
            return f"No automated accessibility indicators were flagged on {analysis.url}. (Note: this is an indicator check, not a full WCAG certification.)"
        lines = [f"- **[{a.severity}] {a.issue_title}** on `{a.affected_element}`: {a.suggested_fix}" for a in a11y[:6]]
        return f"Found **{len(a11y)}** accessibility indicator(s) on {analysis.url}:\n" + "\n".join(lines)

    if "negative" in q or "edge" in q:
        neg_edge = [c for c in cases if c.category in ("Negative", "Edge")]
        lines = [f"- **{c.case_code} [{c.category}]**: {c.scenario} (Data: `{c.test_data or 'N/A'}`)" for c in neg_edge[:6]]
        return (
            f"Here are {len(neg_edge)} recorded Negative/Edge scenarios for {analysis.url} "
            f"(use the Coverage Analyzer or Test Case Generator to add element-specific scenarios):\n" + ("\n".join(lines) if lines else "No negative/edge cases generated yet.")
        )

    if "explain" in q and "tc-" in q:
        for c in cases:
            if c.case_code.lower() in q:
                steps = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(c.test_steps or []))
                return (
                    f"**{c.case_code}: {c.scenario}**\n"
                    f"- **Category / Priority:** {c.category} / {c.priority}\n"
                    f"- **Related Element:** {c.related_element_label or 'Page-level'}\n"
                    f"- **Generation Reason:** {c.generation_reason}\n"
                    f"- **Expected Result ({'Inferred' if c.is_inferred else 'Observed'}):** {c.expected_result}\n"
                    f"- **Steps:**\n{steps}"
                )

    return (
        f"**Analysis Summary for {analysis.url}** (`{analysis.page_title}`)\n"
        f"- **Page Purpose:** {analysis.page_purpose or 'Extracted from DOM structure'}\n"
        f"- **Detected Elements:** {len(elements)} | **Element Coverage:** {cov['coverage_percentage']}%\n"
        f"- **Test Cases:** {len(cases)} total (High: {sum(1 for c in cases if c.priority == 'High')}, "
        f"Negative: {sum(1 for c in cases if c.category == 'Negative')}, Edge: {sum(1 for c in cases if c.category == 'Edge')})\n"
        f"- **Accessibility Indicators:** {len(a11y)} | **Visual Heuristics:** {len(visual)}\n\n"
        "Ask me about *uncovered elements*, *high priority test cases*, *accessibility issues*, *negative/edge scenarios*, or *explain TC-001*."
    )


@router.get("/reports/{analysis_id}")
def get_analysis_report(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    cov = (
        db.query(CoverageReport)
        .filter(CoverageReport.analysis_id == analysis_id)
        .order_by(CoverageReport.id.desc())
        .first()
    )
    reports = (
        db.query(GeneratedReport)
        .filter(GeneratedReport.analysis_id == analysis_id)
        .order_by(GeneratedReport.created_at.desc())
        .all()
    )

    cases = analysis.test_cases
    by_cat: dict[str, int] = {}
    by_prio: dict[str, int] = {}
    for c in cases:
        by_cat[c.category] = by_cat.get(c.category, 0) + 1
        by_prio[c.priority] = by_prio.get(c.priority, 0) + 1

    return {
        "analysis": {
            "id": analysis.id,
            "url": analysis.url,
            "domain": analysis.domain,
            "page_title": analysis.page_title,
            "ai_mode": analysis.ai_mode,
            "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
        },
        "summary": {
            "detected_elements": len(analysis.elements),
            "total_test_cases": len(cases),
            "category_distribution": by_cat,
            "risk_distribution": by_prio,
            "coverage_percentage": cov.coverage_percentage if cov else 0.0,
            "accessibility_issues": len(analysis.accessibility_issues),
            "visual_heuristics": len(analysis.visual_issues),
            "bug_predictions": len(analysis.bug_predictions),
            "automation_scripts": len(analysis.automation_scripts),
            "recommendations": (analysis.page_summary or {}).get("recommendations", []),
        },
        "generated_files": [
            {
                "id": r.id,
                "report_type": r.report_type,
                "file_name": r.file_name,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in reports
        ],
    }


def _collect_export_payload(db: Session, analysis_id: int):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    cov = (
        db.query(CoverageReport)
        .filter(CoverageReport.analysis_id == analysis_id)
        .order_by(CoverageReport.id.desc())
        .first()
    )
    analysis_dict = {
        "id": analysis.id,
        "url": analysis.url,
        "domain": analysis.domain,
        "page_title": analysis.page_title,
        "created_at": analysis.created_at.isoformat() if analysis.created_at else "",
        "ai_mode": analysis.ai_mode,
        "http_status": analysis.http_status,
        "load_time_ms": analysis.load_time_ms,
    }
    elements = [
        {
            "id": e.id,
            "element_type": e.element_type,
            "element_name": e.element_name,
            "html_tag": e.html_tag,
            "element_id": e.element_id,
            "placeholder": e.placeholder,
            "required": e.required,
            "accessible_name": e.accessible_name,
            "selector": e.selector,
        }
        for e in analysis.elements
    ]
    test_cases = [
        {
            "case_code": t.case_code,
            "category": t.category,
            "priority": t.priority,
            "scenario": t.scenario,
            "description": t.description,
            "preconditions": t.preconditions,
            "test_steps": t.test_steps,
            "test_data": t.test_data,
            "expected_result": t.expected_result,
            "related_element_label": t.related_element_label,
            "confidence_level": t.confidence_level,
            "is_inferred": t.is_inferred,
            "status": t.status,
            "risk_reason": t.risk_reason,
            "tester_notes": t.tester_notes,
        }
        for t in analysis.test_cases
    ]
    cov_dict = {"coverage_percentage": cov.coverage_percentage} if cov else {"coverage_percentage": 0.0}
    a11y = [
        {
            "issue_title": a.issue_title,
            "severity": a.severity,
            "rule_code": a.rule_code,
            "affected_element": a.affected_element,
            "explanation": a.explanation,
            "suggested_fix": a.suggested_fix,
        }
        for a in analysis.accessibility_issues
    ]
    vis = [
        {
            "heuristic_type": v.heuristic_type,
            "severity": v.severity,
            "location": v.location,
            "issue_description": v.issue_description,
            "is_verified_defect": v.is_verified_defect,
            "suggested_improvement": v.suggested_improvement,
        }
        for v in analysis.visual_issues
    ]
    bugs = [
        {
            "risk_level": b.risk_level,
            "potential_issue": b.potential_issue,
            "explanation": b.explanation,
            "suggested_test": b.suggested_test,
        }
        for b in analysis.bug_predictions
    ]
    return analysis_dict, elements, test_cases, cov_dict, a11y, vis, bugs


@router.get("/export/excel/{analysis_id}")
def export_excel(analysis_id: int, db: Session = Depends(get_db)):
    payload = _collect_export_payload(db, analysis_id)
    out_path = generate_excel_report(*payload)
    db.add(
        GeneratedReport(
            analysis_id=analysis_id,
            report_type="excel",
            file_name=out_path.name,
            file_path=str(out_path),
        )
    )
    db.commit()
    return FileResponse(
        path=str(out_path),
        filename=out_path.name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/export/pdf/{analysis_id}")
def export_pdf(analysis_id: int, db: Session = Depends(get_db)):
    payload = _collect_export_payload(db, analysis_id)
    out_path = generate_pdf_report(*payload)
    db.add(
        GeneratedReport(
            analysis_id=analysis_id,
            report_type="pdf",
            file_name=out_path.name,
            file_path=str(out_path),
        )
    )
    db.commit()
    return FileResponse(
        path=str(out_path),
        filename=out_path.name,
        media_type="application/pdf",
    )


def _json_attachment_response(
    db: Session,
    analysis_id: int,
    report_type: str,
    filename: str,
    body: dict[str, Any],
) -> Response:
    """Record a downloadable JSON report in GeneratedReport and return as an attachment."""
    db.add(
        GeneratedReport(
            analysis_id=analysis_id,
            report_type=report_type,
            file_name=filename,
            file_path=f"inline://{filename}",
        )
    )
    db.commit()
    return Response(
        content=json.dumps(body, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/coverage/{analysis_id}")
def export_coverage_report(analysis_id: int, db: Session = Depends(get_db)):
    analysis_dict, _elements, _test_cases, cov_dict, _a11y, _vis, _bugs = _collect_export_payload(db, analysis_id)
    return _json_attachment_response(
        db,
        analysis_id,
        "coverage",
        f"TestGenius_Coverage_Report_{analysis_id}.json",
        {
            "report_type": "Detected Element Coverage Report (not code coverage)",
            "analysis": analysis_dict,
            "coverage": cov_dict,
        },
    )


@router.get("/export/accessibility/{analysis_id}")
def export_accessibility_report(analysis_id: int, db: Session = Depends(get_db)):
    analysis_dict, _elements, _test_cases, _cov, a11y, _vis, _bugs = _collect_export_payload(db, analysis_id)
    return _json_attachment_response(
        db,
        analysis_id,
        "accessibility",
        f"TestGenius_Accessibility_Report_{analysis_id}.json",
        {
            "report_type": "Automated Accessibility Indicator Report (not a complete WCAG certification)",
            "analysis": analysis_dict,
            "total_issues": len(a11y),
            "issues": a11y,
        },
    )


@router.get("/export/visual/{analysis_id}")
def export_visual_report(analysis_id: int, db: Session = Depends(get_db)):
    analysis_dict, _elements, _test_cases, _cov, _a11y, vis, _bugs = _collect_export_payload(db, analysis_id)
    return _json_attachment_response(
        db,
        analysis_id,
        "visual",
        f"TestGenius_Visual_Report_{analysis_id}.json",
        {
            "report_type": "Visual Heuristic Analysis Report (requires tester verification)",
            "analysis": analysis_dict,
            "total_findings": len(vis),
            "findings": vis,
        },
    )


@router.get("/export/automation/{analysis_id}")
def export_automation_bundle(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(WebsiteAnalysis).filter(WebsiteAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    scripts = db.query(AutomationScript).filter(AutomationScript.analysis_id == analysis_id).all()
    if not scripts:
        raise HTTPException(status_code=404, detail="No automation scripts generated for this analysis.")

    buf = io.BytesIO()
    seen_names: set[str] = set()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx, sc in enumerate(scripts, start=1):
            name = sc.script_name or f"test_script_{idx}.py"
            if name in seen_names:
                stem, dot, ext = name.rpartition(".")
                name = f"{stem}_{idx}.{ext}" if dot else f"{name}_{idx}"
            seen_names.add(name)
            zf.writestr(name, sc.script_content)

    filename = f"TestGenius_Playwright_Scripts_{analysis_id}.zip"
    db.add(
        GeneratedReport(
            analysis_id=analysis_id,
            report_type="automation_bundle",
            file_name=filename,
            file_path=f"inline://{filename}",
        )
    )
    db.commit()
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
