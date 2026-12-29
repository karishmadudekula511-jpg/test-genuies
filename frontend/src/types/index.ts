export type NavPage =
  | 'dashboard'
  | 'analyze'
  | 'elements'
  | 'agents'
  | 'generator'
  | 'management'
  | 'coverage'
  | 'risk'
  | 'visual'
  | 'accessibility'
  | 'responsive'
  | 'bugs'
  | 'automation'
  | 'changes'
  | 'testdata'
  | 'chatbot'
  | 'reports'
  | 'history'
  | 'settings';

export interface WebsiteAnalysis {
  id: number;
  url: string;
  final_url?: string;
  domain: string;
  page_title?: string;
  meta_description?: string;
  status: string;
  progress: number;
  status_message?: string;
  error_message?: string;
  http_status?: number;
  load_time_ms?: number;
  dom_nodes_count: number;
  page_purpose?: string;
  ai_mode: string;
  screenshot_path?: string;
  security_headers?: Record<string, string>;
  page_summary?: {
    functionalities?: string[];
    workflows?: Array<{ workflow_name: string; indicators: string[]; suggested_scenarios: string[] }>;
    security_observations?: Array<{ indicator: string; status: string; detail: string; recommendation: string }>;
    recommendations?: string[];
  };
  created_at: string;
  updated_at: string;
  elements_count?: number;
  test_cases_count?: number;
  coverage_percentage?: number;
}

export interface DetectedElement {
  id: number;
  element_type: string;
  element_name?: string;
  html_tag: string;
  element_id?: string;
  placeholder?: string;
  required: boolean;
  accessible_name?: string;
  selector: string;
  alternative_selectors: string[];
  attributes: Record<string, any>;
  bounding_box?: { x: number; y: number; width: number; height: number };
  is_visible: boolean;
  is_eligible_for_coverage: boolean;
}

export interface AgentExecutionItem {
  id: number;
  agent_order: number;
  agent_name: string;
  agent_role: string;
  status: 'Waiting' | 'Running' | 'Completed' | 'Failed';
  started_at?: string;
  completed_at?: string;
  duration_ms?: number;
  summary?: string;
  output_json?: Record<string, any>;
  logs: string[];
  error_message?: string;
}

export interface TestCase {
  id: number;
  analysis_id: number;
  related_element_id?: number | null;
  case_code: string;
  scenario: string;
  description: string;
  preconditions: string;
  test_steps: string[];
  test_data?: string;
  expected_result: string;
  priority: 'High' | 'Medium' | 'Low';
  category: 'Positive' | 'Negative' | 'Functional' | 'Edge' | 'Security';
  related_element_label?: string;
  generation_reason?: string;
  confidence_level: string;
  assumptions?: string;
  risk_reason?: string;
  is_inferred: boolean;
  status: 'Not Executed' | 'Pass' | 'Fail' | 'Blocked';
  tester_notes?: string;
  needs_review: boolean;
  created_at?: string;
}

export interface CoverageData {
  analysis_id: number;
  coverage_type: string;
  total_eligible_elements: number;
  covered_elements: number;
  uncovered_elements: number;
  coverage_percentage: number;
  breakdown_by_type: Record<string, { total: number; covered: number; percentage: number }>;
  uncovered_element_ids: number[];
  missing_scenarios: Array<{
    element_id: number;
    element_type: string;
    element_name: string;
    selector: string;
    suggested_scenario: string;
  }>;
}

export interface AccessibilityIssue {
  id: number;
  issue_title: string;
  affected_element: string;
  selector?: string;
  severity: string;
  rule_code?: string;
  explanation: string;
  suggested_fix: string;
}

export interface VisualIssue {
  id: number;
  issue_description: string;
  location: string;
  severity: string;
  heuristic_type: string;
  is_verified_defect: boolean;
  suggested_improvement: string;
  screenshot_path?: string;
}

export interface ResponsiveViewport {
  id: number;
  viewport_name: string;
  width: number;
  height: number;
  has_horizontal_overflow: boolean;
  overflow_px: number;
  visible_elements_count: number;
  hidden_nav_items: number;
  clipped_elements_count: number;
  layout_notes?: string;
  screenshot_path?: string;
}

export interface BugPrediction {
  id: number;
  potential_issue: string;
  related_element?: string;
  risk_level: string;
  explanation: string;
  suggested_test: string;
  evidence_source: string;
}

export interface AutomationScript {
  id: number;
  analysis_id: number;
  test_case_id?: number | null;
  script_name: string;
  framework: string;
  target_url: string;
  selectors_used: string[];
  script_content: string;
  is_approved: boolean;
  last_execution_status?: string;
  last_execution_output?: string;
}

export interface WebsiteChange {
  id: number;
  change_type: string;
  element_summary: string;
  previous_value?: string;
  current_value?: string;
  suggested_test_update?: string;
  healing_selector_suggestion?: string;
  healing_reason?: string;
  healing_applied: boolean;
}

export interface TestDataItem {
  id: number;
  category: string;
  field_name: string;
  sample_value: string;
  description: string;
  is_synthetic: boolean;
}

export interface ApiScenarioItem {
  id: number;
  endpoint: string;
  http_method: string;
  source_reference?: string;
  request_params: string[];
  expected_status_codes: number[];
  scenario_title: string;
  validation_notes: string;
}

export interface ChatMessage {
  id?: number;
  role: 'user' | 'assistant';
  message: string;
  created_at?: string;
}
