import React, { useEffect, useState } from 'react';
import { Target, PlusCircle, CheckCircle2 } from 'lucide-react';
import { ApiService } from '../services/api';
import { CoverageData } from '../types';

interface CoveragePageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const CoveragePage: React.FC<CoveragePageProps> = ({ analysisId, onDataChanged }) => {
  const [coverage, setCoverage] = useState<CoverageData | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const loadCoverage = () => {
    if (!analysisId) return;
    ApiService.getCoverage(analysisId).then(setCoverage);
  };

  useEffect(() => {
    loadCoverage();
  }, [analysisId]);

  const handleCoverElement = async (elementId: number) => {
    if (!analysisId) return;
    setBusyId(elementId);
    try {
      await ApiService.generateForElement(analysisId, elementId);
      loadCoverage();
      onDataChanged();
    } finally {
      setBusyId(null);
    }
  };

  if (!analysisId || !coverage) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to inspect Detected Element Coverage.</div>;
  }

  const heatmapEntries = Object.entries(coverage.breakdown_by_type || {});

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Target className="w-5 h-5 text-emerald-400" /> Smart Detected Element Coverage Analyzer
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Measures interactive UI element test coverage (explicitly distinct from backend source code coverage).
            </p>
          </div>
          <div className="text-right">
            <p className="text-3xl font-bold text-emerald-400">{coverage.coverage_percentage}%</p>
            <p className="text-[11px] text-slate-400">
              ({coverage.covered_elements} covered / {coverage.total_eligible_elements} eligible elements)
            </p>
          </div>
        </div>

        <div className="p-3 rounded-xl bg-navy-900/70 border border-indigo-500/20 text-xs text-slate-300">
          Formula: <span className="font-mono text-indigo-300">Detected Element Coverage = (Covered Elements / Total Eligible Elements) × 100</span>
        </div>

        {/* Coverage Heatmap by Element Type */}
        <div>
          <h3 className="text-sm font-semibold text-white mb-3">Element Type Coverage Heatmap</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {heatmapEntries.map(([type, stats]) => {
              const pct = stats.percentage;
              const bgClass =
                pct >= 80
                  ? 'border-emerald-500/40 bg-emerald-500/10'
                  : pct >= 40
                  ? 'border-amber-500/40 bg-amber-500/10'
                  : 'border-rose-500/40 bg-rose-500/10';
              return (
                <div key={type} className={`p-3.5 rounded-xl border ${bgClass}`}>
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-semibold text-white">{type}</span>
                    <span className="font-bold text-slate-100">{pct}%</span>
                  </div>
                  <div className="w-full h-1.5 rounded-full bg-slate-800 mt-2 overflow-hidden">
                    <div className="h-full gradient-accent" style={{ width: `${pct}%` }} />
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1.5">
                    {stats.covered} of {stats.total} covered
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Uncovered Elements & Click-to-Cover */}
      <div className="glass-card rounded-2xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-white">
          Uncovered Elements & Missing Scenarios ({coverage.uncovered_elements})
        </h3>
        {coverage.missing_scenarios.length === 0 ? (
          <p className="text-xs text-emerald-300 flex items-center gap-2 py-4">
            <CheckCircle2 className="w-4 h-4" /> All eligible detected elements have at least one mapped test case!
          </p>
        ) : (
          <div className="space-y-2.5">
            {coverage.missing_scenarios.map((m) => (
              <div key={m.element_id} className="p-3.5 rounded-xl bg-navy-900/60 border border-indigo-500/20 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-rose-500/15 text-rose-300 font-mono text-[11px]">{m.element_type}</span>
                    <span className="font-semibold text-white">{m.element_name}</span>
                    <span className="font-mono text-indigo-300 text-[11px]">{m.selector}</span>
                  </div>
                  <p className="text-slate-400 mt-1">{m.suggested_scenario}</p>
                </div>
                <button
                  onClick={() => handleCoverElement(m.element_id)}
                  disabled={busyId === m.element_id}
                  className="px-3.5 py-1.5 rounded-xl gradient-accent text-white font-semibold flex items-center gap-1.5 disabled:opacity-50"
                >
                  <PlusCircle className="w-3.5 h-3.5" />
                  {busyId === m.element_id ? 'Generating...' : 'Generate Test Case'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
