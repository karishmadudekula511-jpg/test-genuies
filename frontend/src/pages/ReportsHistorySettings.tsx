import React, { useEffect, useState } from 'react';
import { FileBarChart, FileSpreadsheet, FileText, History, Trash2, ExternalLink, Settings, Save, Target, Accessibility, Eye, Terminal } from 'lucide-react';
import { ApiService } from '../services/api';
import { NavPage, WebsiteAnalysis } from '../types';

export const ReportsPage: React.FC<{ analysisId: number | null }> = ({ analysisId }) => {
  const [report, setReport] = useState<any>(null);

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getReportSummary(analysisId).then(setReport);
  }, [analysisId]);

  if (!analysisId || !report) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to generate Excel and PDF QA reports.</div>;
  }

  const s = report.summary || {};

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <FileBarChart className="w-5 h-5 text-blue-400" /> Advanced QA Report Center
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Target: {report.analysis?.url} · AI Mode: {report.analysis?.ai_mode?.toUpperCase()}
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <a
            href={`/api/export/excel/${analysisId}`}
            className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <FileSpreadsheet className="w-4 h-4" /> Download Excel Report (.xlsx)
          </a>
          <a
            href={`/api/export/pdf/${analysisId}`}
            className="px-4 py-2 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <FileText className="w-4 h-4" /> Download PDF Report (.pdf)
          </a>
          <a
            href={`/api/export/coverage/${analysisId}`}
            className="px-3.5 py-2 rounded-xl bg-indigo-950/60 border border-indigo-500/30 hover:bg-indigo-900/50 text-indigo-100 text-xs font-medium flex items-center gap-1.5"
          >
            <Target className="w-4 h-4 text-emerald-400" /> Coverage Report (.json)
          </a>
          <a
            href={`/api/export/accessibility/${analysisId}`}
            className="px-3.5 py-2 rounded-xl bg-indigo-950/60 border border-indigo-500/30 hover:bg-indigo-900/50 text-indigo-100 text-xs font-medium flex items-center gap-1.5"
          >
            <Accessibility className="w-4 h-4 text-cyan-400" /> Accessibility Report (.json)
          </a>
          <a
            href={`/api/export/visual/${analysisId}`}
            className="px-3.5 py-2 rounded-xl bg-indigo-950/60 border border-indigo-500/30 hover:bg-indigo-900/50 text-indigo-100 text-xs font-medium flex items-center gap-1.5"
          >
            <Eye className="w-4 h-4 text-purple-400" /> Visual Report (.json)
          </a>
          <a
            href={`/api/export/automation/${analysisId}`}
            className="px-3.5 py-2 rounded-xl bg-indigo-950/60 border border-indigo-500/30 hover:bg-indigo-900/50 text-indigo-100 text-xs font-medium flex items-center gap-1.5"
          >
            <Terminal className="w-4 h-4 text-amber-400" /> Automation Scripts (.zip)
          </a>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
        <div className="glass-card rounded-2xl p-4">
          <p className="text-slate-400">Detected Elements</p>
          <p className="text-2xl font-bold text-white mt-1">{s.detected_elements ?? 0}</p>
        </div>
        <div className="glass-card rounded-2xl p-4">
          <p className="text-slate-400">Total Test Cases</p>
          <p className="text-2xl font-bold text-white mt-1">{s.total_test_cases ?? 0}</p>
        </div>
        <div className="glass-card rounded-2xl p-4">
          <p className="text-slate-400">Element Coverage</p>
          <p className="text-2xl font-bold text-emerald-400 mt-1">{s.coverage_percentage ?? 0}%</p>
        </div>
        <div className="glass-card rounded-2xl p-4">
          <p className="text-slate-400">A11y + Visual Findings</p>
          <p className="text-2xl font-bold text-amber-300 mt-1">{(s.accessibility_issues ?? 0) + (s.visual_heuristics ?? 0)}</p>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-5 space-y-3 text-xs">
        <h3 className="text-sm font-semibold text-white">Actionable QA Recommendations</h3>
        <ul className="space-y-1.5 list-disc list-inside text-slate-300">
          {(s.recommendations || []).map((rec: string, idx: number) => (
            <li key={idx}>{rec}</li>
          ))}
        </ul>
      </div>
    </div>
  );
};

export const HistoryPage: React.FC<{
  onSelectAnalysis: (id: number) => void;
  onNavigate: (page: NavPage) => void;
  onDataChanged: () => void;
}> = ({ onSelectAnalysis, onNavigate, onDataChanged }) => {
  const [history, setHistory] = useState<WebsiteAnalysis[]>([]);

  const loadHistory = () => {
    ApiService.getHistory().then((res) => setHistory(res.history || []));
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleDelete = async (id: number) => {
    await ApiService.deleteAnalysis(id);
    loadHistory();
    onDataChanged();
  };

  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <h2 className="text-base font-bold text-white flex items-center gap-2">
        <History className="w-5 h-5 text-indigo-400" /> Website Analysis History
      </h2>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-indigo-500/20 text-slate-400">
              <th className="py-2.5 px-3">ID</th>
              <th className="py-2.5 px-3">Website URL</th>
              <th className="py-2.5 px-3">Status</th>
              <th className="py-2.5 px-3">Elements</th>
              <th className="py-2.5 px-3">Test Cases</th>
              <th className="py-2.5 px-3">Coverage</th>
              <th className="py-2.5 px-3">AI Mode</th>
              <th className="py-2.5 px-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-indigo-500/10">
            {history.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-6 text-center text-slate-400">No historical analyses recorded yet.</td>
              </tr>
            ) : (
              history.map((item) => (
                <tr key={item.id} className="hover:bg-indigo-500/5">
                  <td className="py-2.5 px-3 font-mono text-indigo-300">#{item.id}</td>
                  <td className="py-2.5 px-3 text-white max-w-xs truncate">{item.url}</td>
                  <td className="py-2.5 px-3 text-emerald-300">{item.status}</td>
                  <td className="py-2.5 px-3">{item.elements_count ?? 0}</td>
                  <td className="py-2.5 px-3">{item.test_cases_count ?? 0}</td>
                  <td className="py-2.5 px-3">{item.coverage_percentage ?? 0}%</td>
                  <td className="py-2.5 px-3 uppercase">{item.ai_mode}</td>
                  <td className="py-2.5 px-3 flex items-center gap-2">
                    <button
                      onClick={() => {
                        onSelectAnalysis(item.id);
                        onNavigate('generator');
                      }}
                      className="px-2.5 py-1 rounded-lg bg-indigo-500/20 text-indigo-200 hover:bg-indigo-500/35 flex items-center gap-1"
                    >
                      <ExternalLink className="w-3 h-3" /> Open
                    </button>
                    <button
                      onClick={() => handleDelete(item.id)}
                      className="p-1.5 rounded-lg bg-rose-500/15 text-rose-300 hover:bg-rose-500/30"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const SettingsPage: React.FC<{ onSettingsUpdated: () => void }> = ({ onSettingsUpdated }) => {
  const [provider, setProvider] = useState('mock');
  const [model, setModel] = useState('gpt-4o-mini');
  const [baseUrl, setBaseUrl] = useState('https://api.openai.com/v1');
  const [apiKey, setApiKey] = useState('');
  const [timeoutSec, setTimeoutSec] = useState(25);
  const [allowExec, setAllowExec] = useState(true);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    ApiService.getSettings().then((res) => {
      setProvider(res.llm?.provider || 'mock');
      setModel(res.llm?.model || 'gpt-4o-mini');
      setBaseUrl(res.llm?.base_url || 'https://api.openai.com/v1');
      setTimeoutSec(res.security?.analysis_timeout_seconds || 25);
      setAllowExec(res.security?.allow_automation_execution ?? true);
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await ApiService.updateSettings({
      llm_provider: provider,
      llm_model: model,
      llm_base_url: baseUrl,
      llm_api_key: apiKey || undefined,
      analysis_timeout_seconds: timeoutSec,
      allow_automation_execution: allowExec,
    });
    setSavedMsg(`Settings updated. Active AI mode: ${res.llm?.active_mode?.toUpperCase()}`);
    setApiKey('');
    onSettingsUpdated();
  };

  return (
    <div className="glass-card rounded-2xl p-6 max-w-2xl space-y-5">
      <div>
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <Settings className="w-5 h-5 text-indigo-400" /> AI & Security Settings
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Configure live LLM API integration (OpenAI, Gemini, or OpenAI-compatible). When no API key is configured, TestGenius AI uses its explicit Mock Fallback engine.
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-4 text-xs">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-slate-300 mb-1">LLM Provider</label>
            <select value={provider} onChange={(e) => setProvider(e.target.value)} className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
              <option value="mock">Mock Fallback (No External API)</option>
              <option value="openai">OpenAI</option>
              <option value="gemini">Google Gemini</option>
              <option value="openai_compatible">OpenAI-Compatible Endpoint</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-300 mb-1">Model Name</label>
            <input value={model} onChange={(e) => setModel(e.target.value)} className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white" />
          </div>
          <div>
            <label className="block text-slate-300 mb-1">API Base URL (OpenAI-compatible)</label>
            <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white" />
          </div>
          <div>
            <label className="block text-slate-300 mb-1">API Key (Stored in runtime env only)</label>
            <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="Enter key to update..." className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white" />
          </div>
          <div>
            <label className="block text-slate-300 mb-1">Analysis Timeout (seconds)</label>
            <input type="number" min={5} max={60} value={timeoutSec} onChange={(e) => setTimeoutSec(Number(e.target.value))} className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white" />
          </div>
          <div className="flex items-center pt-5">
            <label className="flex items-center gap-2 text-slate-200 cursor-pointer">
              <input type="checkbox" checked={allowExec} onChange={(e) => setAllowExec(e.target.checked)} />
              Allow approved Playwright script execution
            </label>
          </div>
        </div>

        {savedMsg && <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-200">{savedMsg}</div>}

        <button type="submit" className="px-5 py-2.5 rounded-xl gradient-accent text-white font-semibold flex items-center gap-2">
          <Save className="w-4 h-4" /> Save Configuration
        </button>
      </form>
    </div>
  );
};
