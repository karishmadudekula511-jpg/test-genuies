import React, { useState } from 'react';
import { Globe, ShieldCheck, Loader2, CheckCircle2, AlertCircle, Bot, Code2, Sparkles } from 'lucide-react';
import { ApiService } from '../services/api';
import { NavPage, WebsiteAnalysis } from '../types';

interface AnalyzePageProps {
  onAnalysisCompleted: (analysis: WebsiteAnalysis) => void;
  onNavigate: (page: NavPage) => void;
}

export const AnalyzePage: React.FC<AnalyzePageProps> = ({ onAnalysisCompleted, onNavigate }) => {
  const [url, setUrl] = useState('https://example.com');
  const [runAgents, setRunAgents] = useState(true);
  const [captureResponsive, setCaptureResponsive] = useState(true);
  const [loading, setLoading] = useState(false);
  const [stepIdx, setStepIdx] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);

  const steps = [
    'Validating HTTP/HTTPS URL & public network DNS (SSRF guard)',
    'Launching isolated Playwright Chromium context & checking redirects',
    'Extracting visible DOM elements & capturing Desktop/Tablet/Mobile screenshots',
    'Running 10 Specialized AI Agents via Master Orchestrator',
    'Saving test cases, coverage, accessibility & visual insights to SQLite',
  ];

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setResult(null);

    if (!url.trim()) {
      setError('Please enter a valid public HTTP/HTTPS URL.');
      return;
    }

    setLoading(true);
    setStepIdx(0);
    const timer = setInterval(() => {
      setStepIdx((prev) => (prev < steps.length - 1 ? prev + 1 : prev));
    }, 1400);

    try {
      const res = await ApiService.analyzeWebsite(url.trim(), runAgents, captureResponsive);
      setResult(res);
      if (res.analysis) {
        onAnalysisCompleted(res.analysis);
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Website analysis failed.');
    } finally {
      clearInterval(timer);
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-5">
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <Globe className="w-5 h-5 text-blue-400" /> Website URL Analyzer
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Enter any publicly accessible HTTP/HTTPS website to extract DOM controls, capture viewports, and orchestrate multi-agent QA generation.
            </p>
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs">
            <ShieldCheck className="w-4 h-4 shrink-0" />
            <span>SSRF Guard Active (Localhost & Private IPs Blocked)</span>
          </div>
        </div>

        <form onSubmit={handleAnalyze} className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com"
              className="flex-1 bg-navy-900/90 border border-indigo-500/30 rounded-xl px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-3 rounded-xl gradient-accent text-white text-sm font-semibold shadow-lg shadow-indigo-500/30 hover:opacity-95 transition flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {loading ? 'Analyzing Website...' : 'Analyze Website'}
            </button>
          </div>

          <div className="flex flex-wrap gap-5 text-xs text-slate-300">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={runAgents}
                onChange={(e) => setRunAgents(e.target.checked)}
                className="rounded border-indigo-500/40 bg-navy-900"
              />
              Automatically run all 10 AI Agents after DOM scan
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={captureResponsive}
                onChange={(e) => setCaptureResponsive(e.target.checked)}
                className="rounded border-indigo-500/40 bg-navy-900"
              />
              Capture Desktop, Tablet & Mobile responsive viewports
            </label>
          </div>
        </form>

        {loading && (
          <div className="mt-6 p-4 rounded-xl bg-navy-900/70 border border-indigo-500/25 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="text-indigo-300 font-medium">{steps[stepIdx]}</span>
              <span className="text-slate-400">{Math.round(((stepIdx + 1) / steps.length) * 100)}%</span>
            </div>
            <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
              <div
                className="h-full gradient-accent transition-all duration-500"
                style={{ width: `${((stepIdx + 1) / steps.length) * 100}%` }}
              />
            </div>
          </div>
        )}

        {error && (
          <div className="mt-5 p-4 rounded-xl bg-rose-500/15 border border-rose-500/35 text-rose-200 text-xs flex items-start gap-2.5">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Analysis Blocked / Failed</p>
              <p className="mt-0.5 text-rose-300">{error}</p>
            </div>
          </div>
        )}
      </div>

      {result?.analysis && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-card rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" /> Analysis Completed (#{result.analysis.id})
              </h3>
              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300">
                AI Mode: {result.analysis.ai_mode?.toUpperCase()}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                <p className="text-slate-400">Page Title</p>
                <p className="text-white font-medium mt-0.5 truncate">{result.analysis.page_title}</p>
              </div>
              <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                <p className="text-slate-400">HTTP Status & Speed</p>
                <p className="text-white font-medium mt-0.5">
                  HTTP {result.analysis.http_status || 'N/A'} · {result.analysis.load_time_ms} ms
                </p>
              </div>
              <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                <p className="text-slate-400">Detected Elements</p>
                <p className="text-white font-medium mt-0.5">{result.elements_count} interactive & structural nodes</p>
              </div>
              <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                <p className="text-slate-400">Total DOM Nodes</p>
                <p className="text-white font-medium mt-0.5">{result.analysis.dom_nodes_count}</p>
              </div>
            </div>

            {result.analysis.page_purpose && (
              <div className="p-3 rounded-xl bg-indigo-950/40 border border-indigo-500/20 text-xs text-slate-200">
                <span className="font-semibold text-indigo-300">Inferred Page Purpose: </span>
                {result.analysis.page_purpose}
              </div>
            )}

            <div className="flex flex-wrap gap-2 pt-2">
              <button
                onClick={() => onNavigate('elements')}
                className="px-3.5 py-2 rounded-xl bg-indigo-500/20 hover:bg-indigo-500/30 text-indigo-200 text-xs font-medium flex items-center gap-1.5"
              >
                <Code2 className="w-3.5 h-3.5" /> View Detected Elements
              </button>
              <button
                onClick={() => onNavigate('agents')}
                className="px-3.5 py-2 rounded-xl bg-purple-500/20 hover:bg-purple-500/30 text-purple-200 text-xs font-medium flex items-center gap-1.5"
              >
                <Bot className="w-3.5 h-3.5" /> Inspect AI Agents
              </button>
              <button
                onClick={() => onNavigate('generator')}
                className="px-3.5 py-2 rounded-xl gradient-accent text-white text-xs font-medium flex items-center gap-1.5"
              >
                <Sparkles className="w-3.5 h-3.5" /> View Generated Test Cases
              </button>
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Website Desktop Preview</h3>
            {result.analysis.screenshot_path ? (
              <img
                src={result.analysis.screenshot_path}
                alt="Analyzed website preview"
                className="w-full rounded-xl border border-indigo-500/25 object-cover max-h-80"
              />
            ) : (
              <div className="h-64 rounded-xl bg-navy-900/60 border border-dashed border-indigo-500/30 flex items-center justify-center text-xs text-slate-400">
                Screenshot unavailable (HTTP fallback mode used)
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
