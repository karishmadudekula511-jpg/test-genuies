"""Pydantic schemas for API requests and responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=2048)
    run_agents_automatically: bool = True
    capture_responsive: bool = True


class TestCaseCreate(BaseModel):
    scenario: str = Field(..., min_length=3, max_length=500)
    description: str
    preconditions: str = "Webpage is loaded and accessible."
    test_steps: list[str] = Field(default_factory=list)
    test_data: Optional[str] = ""
    expected_result: str
    priority: str = "Medium"
    category: str = "Functional"
    related_element_id: Optional[int] = None
    related_element_label: Optional[str] = None
    generation_reason: Optional[str] = "Manual or targeted element addition."
    confidence_level: str = "Medium"
    assumptions: Optional[str] = "Inferred from visible webpage structure."
    risk_reason: Optional[str] = None
    is_inferred: bool = True


class TestCaseUpdate(BaseModel):
    scenario: Optional[str] = None
    description: Optional[str] = None
    preconditions: Optional[str] = None
    test_steps: Optional[list[str]] = None
    test_data: Optional[str] = None
    expected_result: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    tester_notes: Optional[str] = None
    risk_reason: Optional[str] = None


class GenerateForElementRequest(BaseModel):
    element_id: int


class AutomationGenerateRequest(BaseModel):
    test_case_ids: list[int] = Field(default_factory=list)


class AutomationScriptUpdate(BaseModel):
    script_content: str
    is_approved: Optional[bool] = None


class AutomationExecuteRequest(BaseModel):
    script_id: int
    approve_execution: bool = False


class ChatRequest(BaseModel):
    analysis_id: int
    message: str = Field(..., min_length=1, max_length=2000)


class DuplicateActionRequest(BaseModel):
    keep_id: int
    remove_ids: list[int]


class HealingApplyRequest(BaseModel):
    change_id: int
    script_id: Optional[int] = None


class SettingsUpdateRequest(BaseModel):
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None
    llm_api_key: Optional[str] = None
    analysis_timeout_seconds: Optional[int] = None
    allow_automation_execution: Optional[bool] = None


class APIErrorResponse(BaseModel):
    detail: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
