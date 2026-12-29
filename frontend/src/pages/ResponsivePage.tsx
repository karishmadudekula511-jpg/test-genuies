import React, { useEffect, useState } from 'react';
import { Smartphone, Monitor, Tablet, CheckCircle2, AlertTriangle } from 'lucide-react';
import { ApiService } from '../services/api';
import { ResponsiveViewport } from '../types';

interface ResponsivePageProps {
  analysisId: number | null;
}

export const ResponsivePage: React.FC<ResponsivePageProps> = ({ analysisId }) => {
  const [viewports, setViewports] = useState<ResponsiveViewport[]>([]);

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getResponsive(analysisId).then((res) => setViewports(res.viewports || []));
  }, [analysisId]);

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to inspect Desktop, Tablet, and Mobile responsive results.</div>;
  }

  const iconFor = (name: string) => {
    if (name === 'Desktop') return Monitor;
    if (name === 'Tablet') return Tablet;
    return Smartphone;
  };

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <Smartphone className="w-5 h-5 text-blue-400" /> Responsive Viewport Comparison
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Compares horizontal overflow, element visibility, clipped nodes, and navigation behavior across Desktop (1440px), Tablet (768px), and Mobile (390px).
        </p>
      </div>

      {viewports.length === 0 ? (
        <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">
          No responsive viewport captures stored for this analysis.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {viewports.map((vp) => {
            const Icon = iconFor(vp.viewport_name);
            return (
              <div key={vp.id} className="glass-card rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Icon className="w-5 h-5 text-indigo-400" />
                    <div>
                      <h3 className="text-sm font-bold text-white">{vp.viewport_name}</h3>
                      <p className="text-[11px] text-slate-400">{vp.width} × {vp.height} px</p>
                    </div>
                  </div>
                  {vp.has_horizontal_overflow ? (
                    <span className="px-2.5 py-0.5 rounded-full bg-rose-500/15 text-rose-300 border border-rose-500/30 text-xs flex items-center gap-1">
                      <AlertTriangle className="w-3.5 h-3.5" /> Overflow {vp.overflow_px}px
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 text-xs flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Clean Fit
                    </span>
                  )}
                </div>

                {vp.screenshot_path ? (
                  <img src={vp.screenshot_path} alt={`${vp.viewport_name} capture`} className="w-full h-48 object-cover object-top rounded-xl border border-indigo-500/20" />
                ) : (
                  <div className="h-40 rounded-xl bg-navy-900/60 border border-dashed border-indigo-500/25 flex items-center justify-center text-xs text-slate-500">
                    No viewport image
                  </div>
                )}

                <div className="grid grid-cols-3 gap-2 text-center text-xs">
                  <div className="p-2 rounded-xl bg-navy-900/70">
                    <p className="text-slate-400 text-[10px]">Visible Nodes</p>
                    <p className="font-bold text-white mt-0.5">{vp.visible_elements_count}</p>
                  </div>
                  <div className="p-2 rounded-xl bg-navy-900/70">
                    <p className="text-slate-400 text-[10px]">Hidden Nav</p>
                    <p className="font-bold text-white mt-0.5">{vp.hidden_nav_items}</p>
                  </div>
                  <div className="p-2 rounded-xl bg-navy-900/70">
                    <p className="text-slate-400 text-[10px]">Clipped</p>
                    <p className="font-bold text-white mt-0.5">{vp.clipped_elements_count}</p>
                  </div>
                </div>

                {vp.layout_notes && <p className="text-xs text-slate-300">{vp.layout_notes}</p>}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
