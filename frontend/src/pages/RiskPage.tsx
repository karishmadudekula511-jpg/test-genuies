import React, { useEffect, useState } from 'react';
import { ShieldAlert } from 'lucide-react';
import { ApiService } from '../services/api';
import { TestCase } from '../types';
import { CategoryBadge, PriorityBadge } from '../components/StatCard';

interface RiskPageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const RiskPage: React.FC<RiskPageProps> = ({ analysisId, onDataChanged }) => {
  const [distribution, setDistribution] = useState<Record<string, number>>({ High: 0, Medium: 0, Low: 0 });
  const [cases, setCases] = useState<TestCase[]>([]);

  const loadRisk = () => {
    if (!analysisId) return;
    ApiService.getRisk(analysisId).then((res) => {
      setDistribution(res.distribution || { High: 0, Medium: 0, Low: 0 });
      setCases(res.test_cases || []);
    });
  };

  useEffect(() => {
    loadRisk();
  }, [analysisId]);

  const handlePriorityChange = async (tcId: number, priority: string) => {
    await ApiService.updateTestCase(tcId, {
      priority,
      risk_reason: `Manually overridden to ${priority} priority by QA tester.`,
    });
    loadRisk();
    onDataChanged();
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to inspect AI risk prioritization.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {(['High', 'Medium', 'Low'] as const).map((lvl) => (
          <div key={lvl} className="glass-card rounded-2xl p-5 flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400">{lvl} Priority Scenarios</p>
              <p className="text-2xl font-bold text-white mt-1">{distribution[lvl] ?? 0}</p>
            </div>
            <PriorityBadge priority={lvl} />
          </div>
        ))}
      </div>

      <div className="glass-card rounded-2xl p-5 space-y-3">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <ShieldAlert className="w-5 h-5 text-amber-400" /> AI Risk-Based Prioritization & Rationale
        </h2>
        <div className="space-y-2.5">
          {cases.map((tc) => (
            <div key={tc.id} className="p-4 rounded-xl bg-navy-900/60 border border-indigo-500/20 flex flex-wrap items-center justify-between gap-4 text-xs">
              <div className="space-y-1 max-w-3xl">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-mono text-indigo-300 font-bold">{tc.case_code}</span>
                  <CategoryBadge category={tc.category} />
                  <span className="text-white font-semibold">{tc.scenario}</span>
                </div>
                <p className="text-slate-400">
                  <span className="text-indigo-300 font-medium">Risk Rationale:</span> {tc.risk_reason || 'Standard interactive verification.'}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-slate-400">Override:</span>
                <select
                  value={tc.priority}
                  onChange={(e) => handlePriorityChange(tc.id, e.target.value)}
                  className="bg-navy-950 border border-indigo-500/30 rounded-xl px-3 py-1.5 text-white"
                >
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
