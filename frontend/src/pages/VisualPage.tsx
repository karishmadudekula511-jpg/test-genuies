import React, { useEffect, useState } from 'react';
import { Eye, GitCompare, AlertTriangle, Crosshair } from 'lucide-react';
import { ApiService } from '../services/api';
import { DetectedElement, VisualIssue } from '../types';
import { PriorityBadge } from '../components/StatCard';

interface VisualPageProps {
  analysisId: number | null;
}

export const VisualPage: React.FC<VisualPageProps> = ({ analysisId }) => {
  const [issues, setIssues] = useState<VisualIssue[]>([]);
  const [screenshot, setScreenshot] = useState<string | null>(null);
  const [disclaimer, setDisclaimer] = useState('');
  const [comparison, setComparison] = useState<any>(null);
  const [elements, setElements] = useState<DetectedElement[]>([]);
  const [showOverlay, setShowOverlay] = useState(true);
  const [selectedEl, setSelectedEl] = useState<DetectedElement | null>(null);
  const [imgSize, setImgSize] = useState<{ w: number; h: number }>({ w: 1440, h: 900 });

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getVisual(analysisId).then((res) => {
      setIssues(res.issues || []);
      setScreenshot(res.screenshot_path || null);
      setDisclaimer(res.disclaimer || '');
    });
    ApiService.getElements(analysisId)
      .then((res) => setElements((res.elements || []).filter((e: DetectedElement) => e.bounding_box && e.bounding_box.width > 0 && e.bounding_box.height > 0)))
      .catch(() => setElements([]));
    setComparison(null);
    setSelectedEl(null);
  }, [analysisId]);

  const handleCompare = async () => {
    if (!analysisId) return;
    const res = await ApiService.compareVisual(analysisId);
    setComparison(res);
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to inspect visual AI findings.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Eye className="w-5 h-5 text-cyan-400" /> Visual AI Testing & Screenshot Comparison
          </h2>
          <p className="text-xs text-amber-300/90 mt-1 flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
            {disclaimer || 'Visual heuristics require human verification and are distinct from confirmed defects.'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => setShowOverlay((v) => !v)}
            className={`px-3.5 py-2 rounded-xl border text-xs font-semibold flex items-center gap-1.5 ${
              showOverlay
                ? 'bg-cyan-500/20 border-cyan-400/40 text-cyan-200'
                : 'bg-navy-900/60 border-indigo-500/30 text-slate-300'
            }`}
          >
            <Crosshair className="w-4 h-4" />
            {showOverlay ? `Overlay On (${elements.length})` : 'Overlay Off'}
          </button>
          <button
            onClick={handleCompare}
            className="px-4 py-2 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <GitCompare className="w-4 h-4" /> Compare With Previous Session
          </button>
        </div>
      </div>

      {comparison && (
        <div className="glass-card rounded-2xl p-5 space-y-3 text-xs">
          <h3 className="text-sm font-semibold text-white">Visual Session Comparison</h3>
          {!comparison.compared ? (
            <p className="text-slate-400">{comparison.reason}</p>
          ) : (
            <div className="space-y-3">
              <p className="text-indigo-300 font-medium">{comparison.summary}</p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <p className="text-slate-400 mb-1">Previous (#{comparison.previous_analysis_id})</p>
                  <img src={comparison.previous_screenshot} alt="Previous" className="rounded-xl border border-indigo-500/20" />
                </div>
                <div>
                  <p className="text-slate-400 mb-1">Current (#{comparison.current_analysis_id})</p>
                  <img src={comparison.current_screenshot} alt="Current" className="rounded-xl border border-indigo-500/20" />
                </div>
                <div>
                  <p className="text-slate-400 mb-1">Pixel Delta ({comparison.changed_pixel_percentage}%)</p>
                  <img src={comparison.diff_screenshot} alt="Pixel Diff" className="rounded-xl border border-rose-500/30" />
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Captured Page Screenshot & Element Inspector</h3>
            {elements.length > 0 && (
              <span className="text-[11px] text-slate-400">Click a box to inspect</span>
            )}
          </div>
          {screenshot ? (
            <div className="relative overflow-hidden rounded-xl border border-indigo-500/25">
              <img
                src={screenshot}
                alt="Desktop screenshot"
                className="w-full block"
                onLoad={(e) => {
                  const target = e.currentTarget;
                  if (target.naturalWidth && target.naturalHeight) {
                    setImgSize({ w: target.naturalWidth, h: target.naturalHeight });
                  }
                }}
              />
              {showOverlay &&
                elements.slice(0, 60).map((el) => {
                  const box = el.bounding_box;
                  if (!box) return null;
                  const isSel = selectedEl?.id === el.id;
                  return (
                    <button
                      key={el.id}
                      type="button"
                      title={`${el.element_type}: ${el.element_name || el.selector}`}
                      onClick={() => setSelectedEl(el)}
                      style={{
                        left: `${Math.max(0, (box.x / imgSize.w) * 100)}%`,
                        top: `${Math.max(0, (box.y / imgSize.h) * 100)}%`,
                        width: `${Math.min(100, (box.width / imgSize.w) * 100)}%`,
                        height: `${Math.min(100, (box.height / imgSize.h) * 100)}%`,
                      }}
                      className={`absolute border transition-colors ${
                        isSel
                          ? 'border-amber-400 bg-amber-400/20 z-10'
                          : 'border-cyan-400/70 bg-cyan-400/5 hover:bg-cyan-400/20'
                      }`}
                    />
                  );
                })}
            </div>
          ) : (
            <div className="h-56 rounded-xl bg-navy-900/60 border border-dashed border-indigo-500/30 flex items-center justify-center text-xs text-slate-400">
              No screenshot recorded for this analysis.
            </div>
          )}

          {selectedEl && (
            <div className="p-3 rounded-xl bg-navy-900/80 border border-amber-400/30 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-amber-300">{selectedEl.element_type}</span>
                <span className="text-[11px] text-slate-400">
                  {Math.round(selectedEl.bounding_box?.width || 0)}×{Math.round(selectedEl.bounding_box?.height || 0)}px
                </span>
              </div>
              <p className="font-mono text-indigo-200 truncate">Selector: {selectedEl.selector}</p>
              {selectedEl.accessible_name && <p className="text-slate-300">Label: {selectedEl.accessible_name}</p>}
            </div>
          )}
        </div>

        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Detected Visual Heuristics ({issues.length})</h3>
          {issues.length === 0 ? (
            <p className="text-xs text-emerald-300 py-6">No layout clipping, overlap, or broken image heuristics flagged.</p>
          ) : (
            <div className="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
              {issues.map((v) => (
                <div key={v.id} className="p-3.5 rounded-xl bg-navy-900/60 border border-indigo-500/20 text-xs space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-cyan-300">{v.heuristic_type}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                        {v.is_verified_defect ? 'Verified Defect' : 'Visual Heuristic'}
                      </span>
                      <PriorityBadge priority={v.severity} />
                    </div>
                  </div>
                  <p className="text-white font-medium">{v.issue_description}</p>
                  <p className="text-slate-400">Location: <span className="font-mono text-indigo-300">{v.location}</span></p>
                  <p className="text-emerald-300/90">Suggestion: {v.suggested_improvement}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
