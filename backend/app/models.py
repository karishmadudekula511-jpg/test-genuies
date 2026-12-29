"""SQLAlchemy ORM models for TestGenius AI."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, default="default_tester")
    email = Column(String(255), unique=True, nullable=False, default="tester@testgenius.local")
    full_name = Column(String(150), nullable=False, default="Lead QA Engineer")
    role = Column(String(50), nullable=False, default="admin")
    password_hash = Column(String(256), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analyses = relationship("WebsiteAnalysis", back_populates="user")


class WebsiteAnalysis(Base):
    __tablename__ = "website_analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    url = Column(String(2048), nullable=False, index=True)
    final_url = Column(String(2048), nullable=True)
    domain = Column(String(255), nullable=False, index=True)
    page_title = Column(String(500), nullable=True)
    meta_description = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="pending")  # pending, analyzing, completed, failed
    progress = Column(Integer, nullable=False, default=0)
    status_message = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)

    http_status = Column(Integer, nullable=True)
    load_time_ms = Column(Integer, nullable=True)
    dom_nodes_count = Column(Integer, nullable=False, default=0)
    page_purpose = Column(Text, nullable=True)
    ai_mode = Column(String(50), nullable=False, default="mock")  # live | mock
    screenshot_path = Column(String(1024), nullable=True)
    security_headers = Column(JSON, nullable=True)
    page_summary = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="analyses")
    snapshots = relationship("AnalysisSnapshot", back_populates="analysis", cascade="all, delete-orphan")
    elements = relationship("DetectedElement", back_populates="analysis", cascade="all, delete-orphan")
    agent_executions = relationship("AgentExecution", back_populates="analysis", cascade="all, delete-orphan")
    test_cases = relationship("TestCase", back_populates="analysis", cascade="all, delete-orphan")
    coverage_reports = relationship("CoverageReport", back_populates="analysis", cascade="all, delete-orphan")
    accessibility_issues = relationship("AccessibilityIssue", back_populates="analysis", cascade="all, delete-orphan")
    visual_issues = relationship("VisualIssue", back_populates="analysis", cascade="all, delete-orphan")
    automation_scripts = relationship("AutomationScript", back_populates="analysis", cascade="all, delete-orphan")
    changes = relationship("WebsiteChange", back_populates="analysis", cascade="all, delete-orphan")
    test_data_items = relationship("TestData", back_populates="analysis", cascade="all, delete-orphan")
    chat_history = relationship("ChatHistory", back_populates="analysis", cascade="all, delete-orphan")
    generated_reports = relationship("GeneratedReport", back_populates="analysis", cascade="all, delete-orphan")
    responsive_checks = relationship("ResponsiveCheck", back_populates="analysis", cascade="all, delete-orphan")
    bug_predictions = relationship("BugPrediction", back_populates="analysis", cascade="all, delete-orphan")
    api_scenarios = relationship("ApiScenario", back_populates="analysis", cascade="all, delete-orphan")


class AnalysisSnapshot(Base):
    __tablename__ = "analysis_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    domain = Column(String(255), nullable=False, index=True)
    url = Column(String(2048), nullable=False)
    dom_hash = Column(String(128), nullable=False)
    elements_fingerprint = Column(JSON, nullable=False, default=list)
    links_fingerprint = Column(JSON, nullable=False, default=list)
    screenshot_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="snapshots")


class DetectedElement(Base):
    __tablename__ = "detected_elements"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    element_type = Column(String(80), nullable=False, index=True)
    element_name = Column(String(255), nullable=True)
    html_tag = Column(String(50), nullable=False)
    element_id = Column(String(255), nullable=True)
    placeholder = Column(String(500), nullable=True)
    required = Column(Boolean, nullable=False, default=False)
    accessible_name = Column(String(500), nullable=True)
    selector = Column(String(1000), nullable=False)
    alternative_selectors = Column(JSON, nullable=False, default=list)
    attributes = Column(JSON, nullable=False, default=dict)
    bounding_box = Column(JSON, nullable=True)
    is_visible = Column(Boolean, nullable=False, default=True)
    is_eligible_for_coverage = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="elements")
    test_cases = relationship("TestCase", back_populates="related_element")


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_order = Column(Integer, nullable=False, default=1)
    agent_name = Column(String(120), nullable=False)
    agent_role = Column(String(255), nullable=False)
    status = Column(String(40), nullable=False, default="Waiting")  # Waiting, Running, Completed, Failed
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    summary = Column(Text, nullable=True)
    output_json = Column(JSON, nullable=True)
    logs = Column(JSON, nullable=False, default=list)
    error_message = Column(Text, nullable=True)

    analysis = relationship("WebsiteAnalysis", back_populates="agent_executions")


class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    related_element_id = Column(Integer, ForeignKey("detected_elements.id", ondelete="SET NULL"), nullable=True)

    case_code = Column(String(40), nullable=False, index=True)
    scenario = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    preconditions = Column(Text, nullable=False, default="Webpage is loaded and publicly accessible.")
    test_steps = Column(JSON, nullable=False, default=list)
    test_data = Column(Text, nullable=True)
    expected_result = Column(Text, nullable=False)
    priority = Column(String(20), nullable=False, default="Medium")  # High, Medium, Low
    category = Column(String(50), nullable=False, default="Functional")  # Positive, Negative, Functional, Edge, Security
    related_element_label = Column(String(255), nullable=True)
    generation_reason = Column(Text, nullable=True)
    confidence_level = Column(String(30), nullable=False, default="Medium")
    assumptions = Column(Text, nullable=True)
    risk_reason = Column(Text, nullable=True)
    is_inferred = Column(Boolean, nullable=False, default=True)
    status = Column(String(40), nullable=False, default="Not Executed")  # Not Executed, Pass, Fail, Blocked
    tester_notes = Column(Text, nullable=True)
    needs_review = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="test_cases")
    related_element = relationship("DetectedElement", back_populates="test_cases")
    execution_results = relationship("TestExecutionResult", back_populates="test_case", cascade="all, delete-orphan")


class TestExecutionResult(Base):
    __tablename__ = "test_execution_results"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    automation_script_id = Column(Integer, ForeignKey("automation_scripts.id", ondelete="SET NULL"), nullable=True)
    execution_status = Column(String(40), nullable=False)  # Pass, Fail, Blocked, Error
    execution_mode = Column(String(40), nullable=False, default="manual")  # manual, playwright
    duration_ms = Column(Integer, nullable=True)
    actual_result = Column(Text, nullable=True)
    logs = Column(Text, nullable=True)
    screenshot_path = Column(String(512), nullable=True)
    executed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    test_case = relationship("TestCase", back_populates="execution_results")


class CoverageReport(Base):
    __tablename__ = "coverage_reports"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    total_eligible_elements = Column(Integer, nullable=False, default=0)
    covered_elements = Column(Integer, nullable=False, default=0)
    uncovered_elements = Column(Integer, nullable=False, default=0)
    coverage_percentage = Column(Float, nullable=False, default=0.0)
    breakdown_by_type = Column(JSON, nullable=False, default=dict)
    uncovered_element_ids = Column(JSON, nullable=False, default=list)
    missing_scenarios = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="coverage_reports")


class AccessibilityIssue(Base):
    __tablename__ = "accessibility_issues"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    issue_title = Column(String(255), nullable=False)
    affected_element = Column(String(500), nullable=False)
    selector = Column(String(1000), nullable=True)
    severity = Column(String(30), nullable=False, default="Medium")  # Critical, High, Medium, Low
    rule_code = Column(String(80), nullable=True)
    explanation = Column(Text, nullable=False)
    suggested_fix = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="accessibility_issues")


class VisualIssue(Base):
    __tablename__ = "visual_issues"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    issue_description = Column(Text, nullable=False)
    location = Column(String(255), nullable=False)
    severity = Column(String(30), nullable=False, default="Medium")
    heuristic_type = Column(String(80), nullable=False, default="visual_heuristic")
    is_verified_defect = Column(Boolean, nullable=False, default=False)
    suggested_improvement = Column(Text, nullable=False)
    screenshot_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="visual_issues")


class AutomationScript(Base):
    __tablename__ = "automation_scripts"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="SET NULL"), nullable=True)
    script_name = Column(String(255), nullable=False)
    framework = Column(String(50), nullable=False, default="playwright-python")
    target_url = Column(String(2048), nullable=False)
    selectors_used = Column(JSON, nullable=False, default=list)
    script_content = Column(Text, nullable=False)
    is_approved = Column(Boolean, nullable=False, default=False)
    last_execution_status = Column(String(40), nullable=True)
    last_execution_output = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="automation_scripts")


class WebsiteChange(Base):
    __tablename__ = "website_changes"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_analysis_id = Column(Integer, nullable=True)
    change_type = Column(String(50), nullable=False)  # added, removed, modified_label, modified_attr, modified_link
    element_summary = Column(String(500), nullable=False)
    previous_value = Column(Text, nullable=True)
    current_value = Column(Text, nullable=True)
    suggested_test_update = Column(Text, nullable=True)
    healing_selector_suggestion = Column(String(1000), nullable=True)
    healing_reason = Column(Text, nullable=True)
    healing_applied = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="changes")


class TestData(Base):
    __tablename__ = "test_data"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(80), nullable=False)
    field_name = Column(String(120), nullable=False)
    sample_value = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="test_data_items")


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    message = Column(Text, nullable=False)
    context_refs = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="chat_history")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    report_type = Column(String(50), nullable=False)  # summary, excel, pdf, coverage, accessibility, visual
    file_name = Column(String(255), nullable=True)
    file_path = Column(String(1024), nullable=True)
    summary_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="generated_reports")


class ResponsiveCheck(Base):
    __tablename__ = "responsive_checks"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    viewport_name = Column(String(40), nullable=False)  # Desktop, Tablet, Mobile
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    has_horizontal_overflow = Column(Boolean, nullable=False, default=False)
    overflow_px = Column(Integer, nullable=False, default=0)
    visible_elements_count = Column(Integer, nullable=False, default=0)
    hidden_nav_items = Column(Integer, nullable=False, default=0)
    clipped_elements_count = Column(Integer, nullable=False, default=0)
    layout_notes = Column(Text, nullable=True)
    screenshot_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="responsive_checks")


class BugPrediction(Base):
    __tablename__ = "bug_predictions"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    potential_issue = Column(String(255), nullable=False)
    related_element = Column(String(255), nullable=True)
    risk_level = Column(String(30), nullable=False, default="Medium")
    explanation = Column(Text, nullable=False)
    suggested_test = Column(Text, nullable=False)
    evidence_source = Column(String(80), nullable=False, default="predictive_heuristic")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="bug_predictions")


class ApiScenario(Base):
    __tablename__ = "api_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("website_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint = Column(String(1024), nullable=False)
    http_method = Column(String(16), nullable=False, default="GET")
    source_reference = Column(String(500), nullable=True)
    request_params = Column(JSON, nullable=False, default=list)
    expected_status_codes = Column(JSON, nullable=False, default=list)
    scenario_title = Column(String(255), nullable=False)
    validation_notes = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis = relationship("WebsiteAnalysis", back_populates="api_scenarios")
