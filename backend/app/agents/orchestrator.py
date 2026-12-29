"""Master AI Orchestrator coordinating all 10 specialized QA agents."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.agents.accessibility_agent import run_accessibility_agent
from app.agents.automation_agent import run_automation_agent
from app.agents.coverage_agent import run_coverage_agent
from app.agents.functional_agent import run_functional_analysis_agent
from app.agents.report_agent import run_report_generation_agent
from app.agents.risk_agent import run_risk_prioritization_agent
from app.agents.security_agent import run_security_review_agent
from app.agents.test_generation_agent import run_test_generation_agent
from app.agents.ui_agent import run_ui_detection_agent
from app.agents.website_agent import run_website_analysis_agent
from app.models import (
    AccessibilityIssue,
    AgentExecution,
    AnalysisSnapshot,
    ApiScenario,
    AutomationScript,
    BugPrediction,
    CoverageReport,
    GeneratedReport,
    TestCase,
    TestData,
    TestExecutionResult,
    VisualIssue,
    WebsiteAnalysis,
    WebsiteChange,
)
from app.services.change_detector import detect_snapshot_changes
from app.services.test_generator import (
    discover_api_scenarios,
    generate_synthetic_test_data,
    predict_potential_bugs,
)

logger = logging.getLogger(__name__)

AGENT_DEFINITIONS = [
    (1, "Website Analysis Agent", "Understands webpage structure, purpose, and core functionalities"),
    (2, "UI Detection Agent", "Inspects visible UI components, screenshot heuristics, and layout anomalies"),
    (3, "Functional Analysis Agent", "Identifies user interaction flows and form behavior indicators"),
    (4, "Security Review Agent", "Audits observable HTTP security headers and suggests safe validation cases"),
    (5, "Test Case Generation Agent", "Generates Positive, Negative, Functional, and Edge test cases"),
    (6, "Risk Prioritization Agent", "Assigns High/Medium/Low priorities with impact & likelihood rationale"),
    (7, "Test Coverage Agent", "Maps detected elements to test cases and highlights coverage gaps"),
    (8, "Accessibility Agent", "Scans for missing labels, alt text, heading hierarchy, and contrast issues"),
    (9, "Automation Agent", "Generates downloadable Playwright Python test scripts with assertions"),
    (10, "Report Generation Agent", "Aggregates multi-agent insights into structured QA summary reports"),
]


def initialize_agent_rows(db: Session, analysis_id: int) -> list[AgentExecution]:
    """Create initial Waiting rows for all 10 agents."""
    db.query(AgentExecution).filter(AgentExecution.analysis_id == analysis_id).delete()
    rows: list[AgentExecution] = []
    for order, name, role in AGENT_DEFINITIONS:
        row = AgentExecution(
            analysis_id=analysis_id,
            agent_order=order,
            agent_name=name,
            agent_role=role,
            status="Waiting",
            logs=["Queued for Master AI Orchestrator execution."],
        )
        db.add(row)
        rows.append(row)
    db.commit()
    for r in rows:
        db.refresh(r)
    return rows


async def run_master_orchestrator(
    db: Session,
    analysis: WebsiteAnalysis,
    extra_scan_data: dict[str, Any] | None = None,
) -> WebsiteAnalysis:
    """
    Execute all 10 specialized agents sequentially, updating live status in AgentExecution
    and persisting test cases, coverage, accessibility, visual, automation, and report artifacts.
    """
    extra = extra_scan_data or {}
    agent_rows = initialize_agent_rows(db, analysis.id)
    row_by_order = {r.agent_order: r for r in agent_rows}

    elements_dicts = [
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
        for el in analysis.elements
    ]

    context: dict[str, Any] = {
        "analysis_id": analysis.id,
        "url": analysis.url,
        "final_url": analysis.final_url or analysis.url,
        "page_title": analysis.page_title,
        "meta_description": analysis.meta_description,
        "security_headers": analysis.security_headers or {},
        "screenshot_path": analysis.screenshot_path,
        "elements": elements_dicts,
        "visual_heuristics": extra.get("visual_heuristics", []),
        "low_contrast_samples": extra.get("low_contrast_samples", []),
        "html_excerpt": extra.get("html_excerpt", ""),
        "api_links": extra.get("api_links", []),
    }

    async def execute_step(order: int, runner_fn) -> dict[str, Any]:
        row = row_by_order[order]
        row.status = "Running"
        row.started_at = datetime.now(timezone.utc)
        row.logs = (row.logs or []) + [f"Started {row.agent_name}..."]
        analysis.progress = min(95, 25 + order * 7)
        analysis.status_message = f"Running {row.agent_name}..."
        db.commit()

        t0 = time.perf_counter()
        try:
            result = await runner_fn(context)
            elapsed = int((time.perf_counter() - t0) * 1000)
            row.status = "Completed"
            row.completed_at = datetime.now(timezone.utc)
            row.duration_ms = elapsed
            row.summary = result.get("summary", "Completed.")
            row.output_json = {k: v for k, v in result.items() if k not in ("test_cases", "scripts")}
            row.logs = (row.logs or []) + result.get("logs", []) + [f"Completed in {elapsed} ms."]
            db.commit()
            return result
        except Exception as exc:
            elapsed = int((time.perf_counter() - t0) * 1000)
            logger.exception("Agent %s failed", row.agent_name)
            row.status = "Failed"
            row.completed_at = datetime.now(timezone.utc)
            row.duration_ms = elapsed
            row.error_message = str(exc)
            row.logs = (row.logs or []) + [f"Error: {exc}"]
            db.commit()
            return {}

    # Agent 1: Website Analysis
    res1 = await execute_step(1, run_website_analysis_agent)
    context["page_purpose"] = res1.get("page_purpose", "")
    analysis.page_purpose = res1.get("page_purpose", analysis.page_purpose)
    analysis.ai_mode = res1.get("ai_mode", "mock")
    db.commit()

    # Agent 2: UI Detection
    res2 = await execute_step(2, run_ui_detection_agent)
    visual_findings = res2.get("visual_findings", [])
    context["visual_findings"] = visual_findings
    db.query(VisualIssue).filter(VisualIssue.analysis_id == analysis.id).delete()
    for vf in visual_findings:
        db.add(VisualIssue(analysis_id=analysis.id, **vf))
    db.commit()

    # Agent 3: Functional Analysis
    res3 = await execute_step(3, run_functional_analysis_agent)
    context["workflows"] = res3.get("workflows", [])

    # Agent 4: Security Review
    res4 = await execute_step(4, run_security_review_agent)
    context["security_observations"] = res4.get("observations", [])
    context["security_cases"] = res4.get("suggested_security_cases", [])

    # Agent 5: Test Case Generation
    res5 = await execute_step(5, run_test_generation_agent)
    generated_cases = res5.get("test_cases", [])
    if res5.get("ai_mode") == "live":
        analysis.ai_mode = "live"
    context["test_cases"] = generated_cases

    # Agent 6: Risk Prioritization
    res6 = await execute_step(6, run_risk_prioritization_agent)
    prioritized_cases = res6.get("test_cases", generated_cases)
    context["test_cases"] = prioritized_cases

    # Persist test cases
    db.query(TestCase).filter(TestCase.analysis_id == analysis.id).delete()
    db.commit()
    persisted_cases: list[dict[str, Any]] = []
    for tc in prioritized_cases:
        tc_row = TestCase(
            analysis_id=analysis.id,
            related_element_id=tc.get("related_element_id"),
            case_code=tc["case_code"],
            scenario=tc["scenario"],
            description=tc["description"],
            preconditions=tc.get("preconditions", "Webpage is loaded."),
            test_steps=tc.get("test_steps", []),
            test_data=tc.get("test_data"),
            expected_result=tc["expected_result"],
            priority=tc.get("priority", "Medium"),
            category=tc.get("category", "Functional"),
            related_element_label=tc.get("related_element_label"),
            generation_reason=tc.get("generation_reason"),
            confidence_level=tc.get("confidence_level", "Medium"),
            assumptions=tc.get("assumptions"),
            risk_reason=tc.get("risk_reason"),
            is_inferred=bool(tc.get("is_inferred", True)),
            status="Not Executed",
        )
        db.add(tc_row)
        db.flush()
        tc_copy = dict(tc)
        tc_copy["id"] = tc_row.id
        persisted_cases.append(tc_copy)
    db.commit()
    context["test_cases"] = persisted_cases

    # Agent 7: Coverage Analysis
    res7 = await execute_step(7, run_coverage_agent)
    cov = res7.get("coverage_report", {})
    context["coverage_report"] = cov
    db.query(CoverageReport).filter(CoverageReport.analysis_id == analysis.id).delete()
    db.add(
        CoverageReport(
            analysis_id=analysis.id,
            total_eligible_elements=cov.get("total_eligible_elements", 0),
            covered_elements=cov.get("covered_elements", 0),
            uncovered_elements=cov.get("uncovered_elements", 0),
            coverage_percentage=cov.get("coverage_percentage", 0.0),
            breakdown_by_type=cov.get("breakdown_by_type", {}),
            uncovered_element_ids=cov.get("uncovered_element_ids", []),
            missing_scenarios=cov.get("missing_scenarios", []),
        )
    )
    db.commit()

    # Agent 8: Accessibility Audit
    res8 = await execute_step(8, run_accessibility_agent)
    a11y_issues = res8.get("accessibility_issues", [])
    context["accessibility_issues"] = a11y_issues
    db.query(AccessibilityIssue).filter(AccessibilityIssue.analysis_id == analysis.id).delete()
    for issue in a11y_issues:
        db.add(AccessibilityIssue(analysis_id=analysis.id, **issue))
    db.commit()

    # Agent 9: Automation Script Generation
    res9 = await execute_step(9, run_automation_agent)
    scripts = res9.get("scripts", [])
    context["scripts"] = scripts
    db.query(AutomationScript).filter(AutomationScript.analysis_id == analysis.id).delete()
    for sc in scripts:
        db.add(AutomationScript(analysis_id=analysis.id, **sc))
    db.commit()

    # Agent 10: Report Generation
    res10 = await execute_step(10, run_report_generation_agent)
    rep_summary = res10.get("report_summary", {})
    db.query(GeneratedReport).filter(
        GeneratedReport.analysis_id == analysis.id,
        GeneratedReport.report_type == "summary",
    ).delete()
    db.add(
        GeneratedReport(
            analysis_id=analysis.id,
            report_type="summary",
            summary_json=rep_summary,
        )
    )

    # Populate synthetic test data, API scenarios, bug predictions, and change detection
    db.query(TestData).filter(TestData.analysis_id == analysis.id).delete()
    for td in generate_synthetic_test_data(elements_dicts):
        db.add(TestData(analysis_id=analysis.id, **td))

    db.query(ApiScenario).filter(ApiScenario.analysis_id == analysis.id).delete()
    for api_sc in discover_api_scenarios(analysis.url, elements_dicts, context.get("api_links", [])):
        db.add(ApiScenario(analysis_id=analysis.id, **api_sc))

    db.query(BugPrediction).filter(BugPrediction.analysis_id == analysis.id).delete()
    exec_results = [
        {
            "test_case_id": er.test_case_id,
            "execution_status": er.execution_status,
            "actual_result": er.actual_result,
        }
        for er in db.query(TestExecutionResult).filter(TestExecutionResult.analysis_id == analysis.id).all()
    ]
    for bp in predict_potential_bugs(elements_dicts, a11y_issues, visual_findings, persisted_cases, exec_results):
        db.add(BugPrediction(analysis_id=analysis.id, **bp))

    # Compare with previous snapshot of same domain if present
    prev_snapshot = (
        db.query(AnalysisSnapshot)
        .filter(
            AnalysisSnapshot.domain == analysis.domain,
            AnalysisSnapshot.analysis_id != analysis.id,
        )
        .order_by(AnalysisSnapshot.created_at.desc())
        .first()
    )
    if prev_snapshot:
        curr_snap = (
            db.query(AnalysisSnapshot)
            .filter(AnalysisSnapshot.analysis_id == analysis.id)
            .order_by(AnalysisSnapshot.created_at.desc())
            .first()
        )
        changes = detect_snapshot_changes(
            {
                "elements_fingerprint": prev_snapshot.elements_fingerprint,
                "links_fingerprint": prev_snapshot.links_fingerprint,
            },
            elements_dicts,
            curr_snap.links_fingerprint if curr_snap else [],
        )
        db.query(WebsiteChange).filter(WebsiteChange.analysis_id == analysis.id).delete()
        for ch in changes:
            db.add(
                WebsiteChange(
                    analysis_id=analysis.id,
                    previous_analysis_id=prev_snapshot.analysis_id,
                    **ch,
                )
            )

    analysis.page_summary = {
        "functionalities": res1.get("detected_functionalities", []),
        "workflows": res3.get("workflows", []),
        "security_observations": res4.get("observations", []),
        "recommendations": rep_summary.get("recommendations", []),
    }
    analysis.status = "completed"
    analysis.progress = 100
    analysis.status_message = "Analysis and multi-agent orchestration completed."
    db.commit()
    db.refresh(analysis)
    return analysis
