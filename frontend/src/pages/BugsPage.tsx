import React, { useEffect, useState } from 'react';
import { Bug, AlertCircle } from 'lucide-react';
import { ApiService } from '../services/api';
import { BugPrediction } from '../types';
import { PriorityBadge } from '../components/StatCard';

interface BugsPageProps {
  analysisId: number | null;
}

export const BugsPage: React.FC<BugsPageProps> = ({ analysisId }) => {
  const [predictions, setPredictions] = useState<BugPrediction[]>([]);
  const [disclaimer, setDisclaimer] = useState('');

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getBugs(analysisId).then((res) => {
      setPredictions(res.predictions || []);
      setDisclaimer(res.disclaimer || '');
    });
  }, [analysisId]);

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to view AI bug predictions.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <Bug className="w-5 h-5 text-rose-400" /> AI Potential Bug Prediction
        </h2>
        <p className="text-xs text-amber-300/90 mt-1 flex items-center gap-1.5">
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          {disclaimer || 'Predictive indicators highlight potential risk areas; they are not fabricated or confirmed defect reports.'}
        </p>
      </div>

      <div className="space-y-3">
        {predictions.length === 0 ? (
          <div className="glass-card rounded-2xl p-8 text-center text-xs text-emerald-300">
            No potential defect patterns predicted from current DOM indicators or test execution logs.
          </div>
        ) : (
          predictions.map((bp) => (
            <div key={bp.id} className="glass-card rounded-2xl p-4 text-xs space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold text-white">{bp.potential_issue}</h3>
                  <span className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-200 text-[10px]">
                    Source: {bp.evidence_source}
                  </span>
                </div>
                <PriorityBadge priority={bp.risk_level} />
              </div>
              {bp.related_element && <p className="font-mono text-indigo-300 text-[11px]">Element: {bp.related_element}</p>}
              <p className="text-slate-300">{bp.explanation}</p>
              <p className="text-emerald-300">
                <span className="font-semibold">Suggested Verification Test:</span> {bp.suggested_test}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
