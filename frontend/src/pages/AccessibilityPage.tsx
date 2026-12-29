import React, { useEffect, useState } from 'react';
import { Accessibility, Info } from 'lucide-react';
import { ApiService } from '../services/api';
import { AccessibilityIssue } from '../types';
import { PriorityBadge } from '../components/StatCard';

interface AccessibilityPageProps {
  analysisId: number | null;
}

export const AccessibilityPage: React.FC<AccessibilityPageProps> = ({ analysisId }) => {
  const [issues, setIssues] = useState<AccessibilityIssue[]>([]);
  const [sevCounts, setSevCounts] = useState<Record<string, number>>({});
  const [disclaimer, setDisclaimer] = useState('');

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getAccessibility(analysisId).then((res) => {
      setIssues(res.issues || []);
      setSevCounts(res.severity_counts || {});
      setDisclaimer(res.disclaimer || '');
    });
  }, [analysisId]);

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to inspect accessibility indicators.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Accessibility className="w-5 h-5 text-purple-400" /> Accessibility Indicator Audit
            </h2>
            <p className="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
              <Info className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
              {disclaimer || 'Automated indicator checks only; not a complete WCAG compliance certification.'}
            </p>
          </div>
          <div className="flex gap-2">
            {Object.entries(sevCounts).map(([sev, cnt]) => (
              <div key={sev} className="px-3 py-1 rounded-xl bg-navy-900/80 border border-indigo-500/20 text-xs">
                <span className="text-slate-400">{sev}: </span>
                <span className="font-bold text-white">{cnt}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="space-y-3">
        {issues.length === 0 ? (
          <div className="glass-card rounded-2xl p-8 text-center text-xs text-emerald-300">
            No accessibility indicator issues were detected in the inspected DOM elements.
          </div>
        ) : (
          issues.map((issue) => (
            <div key={issue.id} className="glass-card rounded-2xl p-4 text-xs space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-purple-500/20 text-purple-200">{issue.rule_code || 'A11Y'}</span>
                  <h3 className="text-sm font-semibold text-white">{issue.issue_title}</h3>
                </div>
                <PriorityBadge priority={issue.severity} />
              </div>
              <p className="text-indigo-300 font-mono text-[11px]">Affected Element: {issue.affected_element}</p>
              <p className="text-slate-300">{issue.explanation}</p>
              <p className="text-emerald-300">
                <span className="font-semibold">Suggested Fix:</span> {issue.suggested_fix}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
