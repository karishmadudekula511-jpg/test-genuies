import React, { useEffect, useState } from 'react';
import { GitCompare, Wand2, CheckCircle2 } from 'lucide-react';
import { ApiService } from '../services/api';
import { WebsiteChange } from '../types';

interface ChangesPageProps {
  analysisId: number | null;
}

export const ChangesPage: React.FC<ChangesPageProps> = ({ analysisId }) => {
  const [changes, setChanges] = useState<WebsiteChange[]>([]);
  const [prevAnalysis, setPrevAnalysis] = useState<any>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadChanges = () => {
    if (!analysisId) return;
    ApiService.getChanges(analysisId).then((res) => {
      setChanges(res.changes || []);
      setPrevAnalysis(res.previous_analysis || null);
    });
  };

  useEffect(() => {
    loadChanges();
  }, [analysisId]);

  const handleApplyHealing = async (changeId: number) => {
    if (!analysisId) return;
    const res = await ApiService.applyHealing(analysisId, changeId);
    setNotice(`Applied selector update '${res.new_selector}' across ${res.updated_scripts} automation script(s).`);
    loadChanges();
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to compare snapshots and inspect self-healing suggestions.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <GitCompare className="w-5 h-5 text-purple-400" /> Website Change Detection & Self-Healing Selector Suggestions
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          {prevAnalysis
            ? `Comparing current analysis #${analysisId} against previous snapshot #${prevAnalysis.id} (${prevAnalysis.created_at}).`
            : 'Analyze the same website domain a second time to compare DOM snapshots, attribute shifts, and self-healing suggestions.'}
        </p>
      </div>

      {notice && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-xs">{notice}</div>
      )}

      {changes.length === 0 ? (
        <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">
          {prevAnalysis
            ? 'No DOM or link changes detected compared to the previous snapshot.'
            : 'No previous snapshot exists yet for this domain. Re-analyze the same URL after changes to trigger diff & self-healing.'}
        </div>
      ) : (
        <div className="space-y-3">
          {changes.map((ch) => (
            <div key={ch.id} className="glass-card rounded-2xl p-4 text-xs space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-200 font-mono uppercase text-[11px]">
                  {ch.change_type}
                </span>
                {ch.healing_applied && (
                  <span className="text-emerald-300 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Self-Healing Applied
                  </span>
                )}
              </div>
              <p className="text-sm font-semibold text-white">{ch.element_summary}</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 font-mono text-[11px]">
                <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-200">
                  Previous: {ch.previous_value || '—'}
                </div>
                <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-200">
                  Current: {ch.current_value || '—'}
                </div>
              </div>
              {ch.suggested_test_update && <p className="text-slate-300">Suggested Test Update: {ch.suggested_test_update}</p>}

              {ch.healing_selector_suggestion && (
                <div className="p-3 rounded-xl bg-purple-950/40 border border-purple-500/30 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-purple-200 font-semibold flex items-center gap-1.5">
                      <Wand2 className="w-3.5 h-3.5" /> Suggested Self-Healing Selector: <code className="text-white">{ch.healing_selector_suggestion}</code>
                    </p>
                    <p className="text-slate-400 mt-0.5">{ch.healing_reason}</p>
                  </div>
                  {!ch.healing_applied && (
                    <button
                      onClick={() => handleApplyHealing(ch.id)}
                      className="px-3.5 py-1.5 rounded-xl gradient-accent text-white font-semibold"
                    >
                      Approve & Apply Selector Update
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
