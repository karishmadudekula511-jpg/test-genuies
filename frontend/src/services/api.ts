import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('tg_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const ApiService = {
  login: (username_or_email: string, password: string) =>
    api.post('/auth/login', { username_or_email, password }).then((r) => r.data),
  register: (username: string, email: string, password: string, full_name: string) =>
    api.post('/auth/register', { username, email, password, full_name }).then((r) => r.data),
  getMe: () => api.get('/auth/me').then((r) => r.data),
  requestPasswordReset: (username_or_email: string) =>
    api.post('/auth/request-reset', { username_or_email }).then((r) => r.data),
  resetPassword: (reset_token: string, new_password: string) =>
    api.post('/auth/reset-password', { reset_token, new_password }).then((r) => r.data),
  getDashboard: () => api.get('/dashboard').then((r) => r.data),
  analyzeWebsite: (url: string, runAgentsAutomatically = true, captureResponsive = true) =>
    api.post('/analyze', { url, run_agents_automatically: runAgentsAutomatically, capture_responsive: captureResponsive }).then((r) => r.data),
  getAnalysis: (id: number) => api.get(`/analysis/${id}`).then((r) => r.data),
  deleteAnalysis: (id: number) => api.delete(`/analysis/${id}`).then((r) => r.data),
  getElements: (id: number, elementType?: string) =>
    api.get(`/elements/${id}`, { params: elementType ? { element_type: elementType } : {} }).then((r) => r.data),

  runAgents: (id: number) => api.post(`/agents/run/${id}`).then((r) => r.data),
  getAgentsStatus: (id: number) => api.get(`/agents/status/${id}`).then((r) => r.data),

  generateTestCases: (id: number) => api.post(`/testcases/generate/${id}`).then((r) => r.data),
  generateForElement: (analysisId: number, elementId: number) =>
    api.post(`/testcases/for-element/${analysisId}`, { element_id: elementId }).then((r) => r.data),
  createTestCase: (analysisId: number, payload: any) => api.post(`/testcases/${analysisId}`, payload).then((r) => r.data),
  getTestCases: (id: number, params?: Record<string, string>) =>
    api.get(`/testcases/${id}`, { params }).then((r) => r.data),
  updateTestCase: (tcId: number, payload: any) => api.put(`/testcases/${tcId}`, payload).then((r) => r.data),
  deleteTestCase: (tcId: number) => api.delete(`/testcases/${tcId}`).then((r) => r.data),

  checkDuplicates: (id: number) => api.post(`/testcases/${id}/duplicates/check`).then((r) => r.data),
  mergeDuplicates: (id: number, keepId: number, removeIds: number[]) =>
    api.post(`/testcases/${id}/duplicates/merge`, { keep_id: keepId, remove_ids: removeIds }).then((r) => r.data),

  getCoverage: (id: number) => api.get(`/coverage/${id}`).then((r) => r.data),
  getRisk: (id: number) => api.get(`/risk/${id}`).then((r) => r.data),
  getAccessibility: (id: number) => api.get(`/accessibility/${id}`).then((r) => r.data),
  getVisual: (id: number) => api.get(`/visual/${id}`).then((r) => r.data),
  compareVisual: (id: number) => api.get(`/visual/${id}/compare`).then((r) => r.data),
  getResponsive: (id: number) => api.get(`/responsive/${id}`).then((r) => r.data),
  getBugs: (id: number) => api.get(`/bugs/${id}`).then((r) => r.data),
  getApiScenarios: (id: number) => api.get(`/api-scenarios/${id}`).then((r) => r.data),
  probeApiEndpoint: (url: string, method = 'GET') =>
    api.post('/api-scenarios/probe', { url, method }).then((r) => r.data),
  getTestData: (id: number) => api.get(`/testdata/${id}`).then((r) => r.data),
  regenerateTestData: (id: number) => api.post(`/testdata/generate/${id}`).then((r) => r.data),

  getAutomationScripts: (id: number) => api.get(`/automation/${id}`).then((r) => r.data),
  generateAutomationScripts: (id: number, testCaseIds: number[]) =>
    api.post(`/automation/generate/${id}`, { test_case_ids: testCaseIds }).then((r) => r.data),
  updateAutomationScript: (scriptId: number, scriptContent: string, isApproved?: boolean) =>
    api.put(`/automation/script/${scriptId}`, { script_content: scriptContent, is_approved: isApproved }).then((r) => r.data),
  executeAutomationScript: (analysisId: number, scriptId: number, approveExecution: boolean) =>
    api.post(`/automation/execute/${analysisId}`, { script_id: scriptId, approve_execution: approveExecution }).then((r) => r.data),
  getExecutions: (analysisId?: number) =>
    api.get('/executions', { params: analysisId ? { analysis_id: analysisId } : {} }).then((r) => r.data),

  getChanges: (id: number) => api.get(`/changes/${id}`).then((r) => r.data),
  applyHealing: (analysisId: number, changeId: number, scriptId?: number) =>
    api.post(`/changes/${analysisId}/apply-healing`, { change_id: changeId, script_id: scriptId }).then((r) => r.data),

  getChatHistory: (id: number) => api.get(`/chat/${id}`).then((r) => r.data),
  sendChat: (analysisId: number, message: string) => api.post('/chat', { analysis_id: analysisId, message }).then((r) => r.data),

  getHistory: () => api.get('/history').then((r) => r.data),
  getReportSummary: (id: number) => api.get(`/reports/${id}`).then((r) => r.data),
  getSettings: () => api.get('/settings').then((r) => r.data),
  updateSettings: (payload: any) => api.put('/settings', payload).then((r) => r.data),
  seedDemo: () => api.post('/seed-demo').then((r) => r.data),
};
