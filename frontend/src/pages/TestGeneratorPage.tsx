import React, { useEffect, useState } from 'react';
import { Sparkles, CopyCheck, Loader2, Trash2, Info, Globe2 } from 'lucide-react';
import { ApiService } from '../services/api';
import { ApiScenarioItem, TestCase } from '../types';
import { CategoryBadge, PriorityBadge } from '../components/StatCard';

interface TestGeneratorPageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const TestGeneratorPage: React.FC<TestGeneratorPageProps> = ({ analysisId, onDataChanged }) => {
  const [cases, setCases] = useState<TestCase[]>([]);
  const [apiScenarios, setApiScenarios] = useState<ApiScenarioItem[]>([]);
  const [probeUrl, setProbeUrl] = useState('');
  const [probeMethod, setProbeMethod] = useState<'GET' | 'HEAD' | 'OPTIONS'>('GET');
  const [probeLoading, setProbeLoading] = useState(false);
  const [probeResult, setProbeResult] = useState<any>(null);
  const [probeError, setProbeError] = useState('');
  const [duplicates, setDuplicates] = useState<any[]>([]);
  const [catFilter, setCatFilter] = useState('all');
  const [activeTab, setActiveTab] = useState<'cases' | 'duplicates' | 'api'>('cases');
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = () => {
    if (!analysisId) return;
    setLoading(true);
    Promise.all([
      ApiService.getTestCases(analysisId),
      ApiService.getApiScenarios(analysisId),
    ])
      .then(([tcRes, apiRes]) => {
        setCases(tcRes.test_cases || []);
        setApiScenarios(apiRes.scenarios || []);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, [analysisId]);

  const handleRegenerate = async () => {
    if (!analysisId) return;
    setGenerating(true);
    setNotice(null);
    try {
      const res = await ApiService.generateTestCases(analysisId);
      setCases(res.test_cases || []);
      setNotice(`Generated ${res.generated_count} test cases (${res.ai_mode} mode). Coverage: ${res.coverage?.coverage_percentage}%.`);
      onDataChanged();
    } finally {
      setGenerating(false);
    }
  };

  const handleCheckDuplicates = async () => {
    if (!analysisId) return;
    const res = await ApiService.checkDuplicates(analysisId);
    setDuplicates(res.duplicates || []);
    setActiveTab('duplicates');
  };

  const handleMergeDuplicate = async (keepId: number, dupId: number) => {
    if (!analysisId) return;
    await ApiService.mergeDuplicates(analysisId, keepId, [dupId]);
    setDuplicates((prev) => prev.filter((d) => d.duplicate_id !== dupId));
    loadAll();
    onDataChanged();
  };

  const handleRunProbe = async (targetUrl: string, method: 'GET' | 'HEAD' | 'OPTIONS' = probeMethod) => {
    setProbeError('');
    setProbeResult(null);
    setProbeLoading(true);
    try {
      const res = await ApiService.probeApiEndpoint(targetUrl, method);
      setProbeResult(res);
    } catch (err: any) {
      setProbeError(err?.response?.data?.detail || 'API probe failed.');
    } finally {
      setProbeLoading(false);
    }
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to generate AI test cases.</div>;
  }

  const filtered = catFilter === 'all' ? cases : cases.filter((c) => c.category === catFilter);

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-indigo-400" /> AI Test Case Generator & API Scenario Discovery
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Inferred expected results are explicitly marked. Generated scenarios remain "Not Executed" until verified.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleCheckDuplicates}
            className="px-3.5 py-2 rounded-xl bg-indigo-500/15 hover:bg-indigo-500/25 border border-indigo-400/30 text-indigo-200 text-xs font-medium flex items-center gap-1.5"
          >
            <CopyCheck className="w-4 h-4" /> Detect Duplicates
          </button>
          <button
            onClick={handleRegenerate}
            disabled={generating}
            className="px-4 py-2 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-2 shadow-md shadow-indigo-500/25 disabled:opacity-60"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {generating ? 'Generating...' : 'Regenerate Test Suite'}
          </button>
        </div>
      </div>

      {notice && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-xs">{notice}</div>
      )}

      {/* Sub-tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            onClick={() => setActiveTab('cases')}
            className={`px-4 py-1.5 rounded-xl text-xs font-medium ${activeTab === 'cases' ? 'gradient-accent text-white' : 'glass-card text-slate-300'}`}
          >
            Generated Scenarios ({cases.length})
          </button>
          <button
            onClick={() => {
              handleCheckDuplicates();
            }}
            className={`px-4 py-1.5 rounded-xl text-xs font-medium ${activeTab === 'duplicates' ? 'gradient-accent text-white' : 'glass-card text-slate-300'}`}
          >
            Duplicate Detection ({duplicates.length})
          </button>
          <button
            onClick={() => setActiveTab('api')}
            className={`px-4 py-1.5 rounded-xl text-xs font-medium ${activeTab === 'api' ? 'gradient-accent text-white' : 'glass-card text-slate-300'}`}
          >
            API Scenarios ({apiScenarios.length})
          </button>
        </div>

        {activeTab === 'cases' && (
          <div className="flex flex-wrap gap-1.5">
            {['all', 'Positive', 'Negative', 'Functional', 'Edge', 'Security'].map((cat) => (
              <button
                key={cat}
                onClick={() => setCatFilter(cat)}
                className={`px-3 py-1 rounded-full text-xs border ${
                  catFilter === cat
                    ? 'bg-indigo-500 text-white border-transparent'
                    : 'bg-navy-900/70 text-slate-300 border-indigo-500/20'
                }`}
              >
                {cat === 'all' ? 'All' : cat}
              </button>
            ))}
          </div>
        )}
      </div>

      {activeTab === 'cases' && (
        <div className="space-y-3">
          {loading ? (
            <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">Loading test cases...</div>
          ) : filtered.length === 0 ? (
            <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">No test cases in this category.</div>
          ) : (
            filtered.map((tc) => (
              <div key={tc.id} className="glass-card rounded-2xl p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-xs font-bold text-indigo-300 bg-indigo-500/15 px-2.5 py-0.5 rounded-lg">
                      {tc.case_code}
                    </span>
                    <CategoryBadge category={tc.category} />
                    <PriorityBadge priority={tc.priority} />
                    {tc.is_inferred && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        Inferred Result
                      </span>
                    )}
                    <span className="text-[11px] text-slate-400">Confidence: {tc.confidence_level}</span>
                  </div>
                  <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-slate-700/60 text-slate-200">
                    Status: {tc.status}
                  </span>
                </div>

                <div>
                  <h3 className="text-sm font-semibold text-white">{tc.scenario}</h3>
                  <p className="text-xs text-slate-300 mt-1">{tc.description}</p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                    <p className="text-slate-400 font-medium mb-1">Preconditions & Related Element</p>
                    <p className="text-slate-200">{tc.preconditions}</p>
                    <p className="text-indigo-300 mt-1 font-mono text-[11px]">Element: {tc.related_element_label || 'Page-level'}</p>
                  </div>
                  <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                    <p className="text-slate-400 font-medium mb-1">Test Steps & Data</p>
                    <ol className="list-decimal list-inside space-y-0.5 text-slate-200">
                      {(tc.test_steps || []).map((s, idx) => (
                        <li key={idx}>{s}</li>
                      ))}
                    </ol>
                    {tc.test_data && <p className="mt-1.5 text-cyan-300 font-mono text-[11px]">Data: {tc.test_data}</p>}
                  </div>
                  <div className="p-3 rounded-xl bg-navy-900/60 border border-indigo-500/15">
                    <p className="text-slate-400 font-medium mb-1">Expected Result & Rationale</p>
                    <p className="text-emerald-200">{tc.expected_result}</p>
                    {tc.generation_reason && (
                      <p className="text-[11px] text-slate-400 mt-1.5 flex items-start gap-1">
                        <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-indigo-400" />
                        <span>{tc.generation_reason}</span>
                      </p>
                    )}
                    {tc.assumptions && <p className="text-[11px] text-amber-300/80 mt-1">Assumptions: {tc.assumptions}</p>}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'duplicates' && (
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Duplicate Test Case Candidates</h3>
          {duplicates.length === 0 ? (
            <p className="text-xs text-emerald-300 py-4">No duplicate or highly overlapping scenarios detected (similarity threshold ≥ 72%).</p>
          ) : (
            duplicates.map((d, idx) => (
              <div key={idx} className="p-4 rounded-xl bg-navy-900/70 border border-amber-500/30 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="space-y-1">
                  <p className="text-amber-300 font-semibold">Similarity: {d.similarity_score}%</p>
                  <p className="text-white">Original ({d.original_code}): {d.original_scenario}</p>
                  <p className="text-slate-300">Candidate ({d.duplicate_code}): {d.duplicate_scenario}</p>
                  <p className="text-slate-400">Suggested: {d.suggested_action}</p>
                </div>
                <button
                  onClick={() => handleMergeDuplicate(d.original_id, d.duplicate_id)}
                  className="px-3 py-1.5 rounded-xl bg-rose-500/20 hover:bg-rose-500/35 text-rose-200 border border-rose-500/30 flex items-center gap-1.5"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Confirm Merge & Remove {d.duplicate_code}
                </button>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'api' && (
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Globe2 className="w-4 h-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-white">Publicly Observed API Test Scenario Discovery</h3>
          </div>
          <p className="text-xs text-slate-400">
            Generated strictly from publicly linked API documentation and observed HTML form endpoints (never scans undisclosed endpoints).
          </p>
          <div className="flex flex-wrap gap-2 pt-1">
            <select
              value={probeMethod}
              onChange={(e) => setProbeMethod(e.target.value as 'GET' | 'HEAD' | 'OPTIONS')}
              className="bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="GET">GET</option>
              <option value="HEAD">HEAD</option>
              <option value="OPTIONS">OPTIONS</option>
            </select>
            <input
              value={probeUrl}
              onChange={(e) => setProbeUrl(e.target.value)}
              placeholder="https://httpbin.org/get (safe read-only public endpoint)"
              className="flex-1 min-w-[220px] bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-2 text-xs text-white"
            />
            <button
              type="button"
              disabled={probeLoading || !probeUrl.trim()}
              onClick={() => handleRunProbe(probeUrl, probeMethod)}
              className="px-4 py-2 rounded-xl gradient-accent text-white text-xs font-semibold disabled:opacity-50"
            >
              {probeLoading ? 'Probing...' : 'Run Safe Probe'}
            </button>
          </div>
          {probeError && <p className="text-xs text-rose-400">{probeError}</p>}
          {probeResult && (
            <div className="p-3.5 rounded-xl bg-black/40 border border-cyan-500/30 text-xs space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-cyan-300">
                  {probeResult.method} {probeResult.url}
                </span>
                <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-semibold">
                  HTTP {probeResult.status_code} · {probeResult.duration_ms} ms
                </span>
              </div>
              {probeResult.body_preview && (
                <pre className="text-[11px] text-slate-300 whitespace-pre-wrap max-h-36 overflow-y-auto">
                  {probeResult.body_preview}
                </pre>
              )}
            </div>
          )}
          {apiScenarios.length === 0 ? (
            <p className="text-xs text-slate-400 py-4">No documented API links or form endpoints observed.</p>
          ) : (
            <div className="space-y-2.5">
              {apiScenarios.map((sc) => (
                <div key={sc.id} className="p-4 rounded-xl bg-navy-900/60 border border-indigo-500/20 text-xs space-y-1.5">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 font-mono font-bold">{sc.http_method}</span>
                      <span className="font-mono text-white">{sc.endpoint}</span>
                    </div>
                    <span className="text-slate-400">Status Codes: {(sc.expected_status_codes || []).join(', ')}</span>
                  </div>
                  <p className="font-semibold text-indigo-200">{sc.scenario_title}</p>
                  <p className="text-slate-300">{sc.validation_notes}</p>
                  <p className="text-[11px] text-slate-400">Source: {sc.source_reference}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
