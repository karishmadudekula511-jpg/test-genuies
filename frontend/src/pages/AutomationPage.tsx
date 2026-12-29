import React, { useEffect, useState } from 'react';
import { Terminal, Play, Download, Save, Sparkles, ShieldAlert, CheckCircle2, Loader2 } from 'lucide-react';
import { ApiService } from '../services/api';
import { AutomationScript, TestCase } from '../types';

interface AutomationPageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const AutomationPage: React.FC<AutomationPageProps> = ({ analysisId, onDataChanged }) => {
  const [scripts, setScripts] = useState<AutomationScript[]>([]);
  const [cases, setCases] = useState<TestCase[]>([]);
  const [selectedCaseIds, setSelectedCaseIds] = useState<number[]>([]);
  const [activeScript, setActiveScript] = useState<AutomationScript | null>(null);
  const [codeDraft, setCodeDraft] = useState('');
  const [approveChecked, setApproveChecked] = useState(false);
  const [running, setRunning] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [failureShot, setFailureShot] = useState<string | null>(null);
  const [executions, setExecutions] = useState<any[]>([]);

  const loadData = () => {
    if (!analysisId) return;
    Promise.all([
      ApiService.getAutomationScripts(analysisId),
      ApiService.getTestCases(analysisId),
      ApiService.getExecutions(analysisId),
    ]).then(([scRes, tcRes, exRes]) => {
      const list = scRes.scripts || [];
      setScripts(list);
      setCases(tcRes.test_cases || []);
      setExecutions(exRes.executions || []);
      if (list.length > 0 && !activeScript) {
        setActiveScript(list[0]);
        setCodeDraft(list[0].script_content);
        setApproveChecked(list[0].is_approved);
      }
    });
  };

  useEffect(() => {
    setActiveScript(null);
    loadData();
  }, [analysisId]);

  const handleSelectScript = (sc: AutomationScript) => {
    setActiveScript(sc);
    setCodeDraft(sc.script_content);
    setApproveChecked(sc.is_approved);
    setNotice(null);
  };

  const handleGenerateScripts = async () => {
    if (!analysisId) return;
    const ids = selectedCaseIds.length > 0 ? selectedCaseIds : cases.slice(0, 5).map((c) => c.id);
    if (ids.length === 0) return;
    const res = await ApiService.generateAutomationScripts(analysisId, ids);
    const list = res.scripts || [];
    setNotice(`Generated ${res.generated_count} Playwright Python script(s).`);
    loadData();
    if (list[0]) handleSelectScript(list[0]);
    onDataChanged();
  };

  const handleSaveScript = async () => {
    if (!activeScript) return;
    const res = await ApiService.updateAutomationScript(activeScript.id, codeDraft, approveChecked);
    setActiveScript(res.script);
    setScripts((prev) => prev.map((s) => (s.id === res.script.id ? res.script : s)));
    setNotice('Script edits saved.');
  };

  const handleExecuteScript = async () => {
    if (!analysisId || !activeScript) return;
    if (!approveChecked) {
      setNotice('Please check the approval box confirming you reviewed the script for an authorized target website.');
      return;
    }
    setRunning(true);
    setNotice(null);
    setFailureShot(null);
    try {
      await ApiService.updateAutomationScript(activeScript.id, codeDraft, true);
      const res = await ApiService.executeAutomationScript(analysisId, activeScript.id, true);
      setActiveScript(res.script);
      setScripts((prev) => prev.map((s) => (s.id === res.script.id ? res.script : s)));
      if (res.execution?.screenshot_path) {
        setFailureShot(res.execution.screenshot_path);
      }
      setNotice(`Execution finished with status: ${res.execution?.status} (${res.execution?.duration_ms} ms).`);
      loadData();
      onDataChanged();
    } catch (err: any) {
      setNotice(err?.response?.data?.detail || 'Script execution failed.');
    } finally {
      setRunning(false);
    }
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to generate Playwright automation scripts.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Terminal className="w-5 h-5 text-blue-400" /> Playwright Automation Script Generator & Safe Runner
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Preview, edit, download, and explicitly approve scripts before isolated execution on authorized websites.
          </p>
        </div>
        <button
          onClick={handleGenerateScripts}
          className="px-4 py-2 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-1.5"
        >
          <Sparkles className="w-4 h-4" /> Generate From Selected Cases ({selectedCaseIds.length || 'Top 5'})
        </button>
      </div>

      {/* Case picker */}
      {cases.length > 0 && (
        <div className="glass-card rounded-2xl p-4">
          <p className="text-xs font-semibold text-slate-300 mb-2">Select Test Cases to Convert:</p>
          <div className="flex flex-wrap gap-2 max-h-24 overflow-y-auto">
            {cases.map((tc) => {
              const checked = selectedCaseIds.includes(tc.id);
              return (
                <button
                  key={tc.id}
                  onClick={() =>
                    setSelectedCaseIds((prev) =>
                      checked ? prev.filter((x) => x !== tc.id) : [...prev, tc.id]
                    )
                  }
                  className={`px-2.5 py-1 rounded-lg text-[11px] border ${
                    checked
                      ? 'bg-indigo-500/30 border-indigo-400 text-white'
                      : 'bg-navy-900/60 border-indigo-500/20 text-slate-300'
                  }`}
                >
                  {tc.case_code}: {tc.scenario.slice(0, 36)}...
                </button>
              );
            })}
          </div>
        </div>
      )}

      {notice && (
        <div className="p-3 rounded-xl bg-indigo-500/15 border border-indigo-500/30 text-indigo-200 text-xs">{notice}</div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Script List */}
        <div className="glass-card rounded-2xl p-4 space-y-2 lg:col-span-1 max-h-[540px] overflow-y-auto">
          <h3 className="text-sm font-semibold text-white mb-2">Generated Scripts ({scripts.length})</h3>
          {scripts.length === 0 ? (
            <p className="text-xs text-slate-400 py-4">No scripts generated yet.</p>
          ) : (
            scripts.map((sc) => (
              <button
                key={sc.id}
                onClick={() => handleSelectScript(sc)}
                className={`w-full text-left p-3 rounded-xl border text-xs transition ${
                  activeScript?.id === sc.id
                    ? 'bg-indigo-600/25 border-indigo-400/60 text-white'
                    : 'bg-navy-900/60 border-indigo-500/15 text-slate-300 hover:border-indigo-400/40'
                }`}
              >
                <p className="font-mono font-semibold truncate">{sc.script_name}</p>
                <div className="flex items-center justify-between mt-1 text-[11px] text-slate-400">
                  <span>{sc.framework}</span>
                  <span>{sc.last_execution_status || (sc.is_approved ? 'Approved' : 'Draft')}</span>
                </div>
              </button>
            ))
          )}
        </div>

        {/* Script Editor & Execution */}
        <div className="glass-card rounded-2xl p-5 lg:col-span-2 space-y-4">
          {!activeScript ? (
            <p className="text-xs text-slate-400 py-10 text-center">Select a script from the left panel to preview, edit, download, or execute.</p>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-mono font-bold text-white">{activeScript.script_name}</h3>
                  <p className="text-[11px] text-slate-400">
                    Selectors: {(activeScript.selectors_used || []).join(', ') || 'Page-level'}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={handleSaveScript}
                    className="px-3 py-1.5 rounded-xl bg-indigo-500/20 hover:bg-indigo-500/30 text-indigo-200 text-xs flex items-center gap-1.5"
                  >
                    <Save className="w-3.5 h-3.5" /> Save Edits
                  </button>
                  <a
                    href={`/api/automation/download/${activeScript.id}`}
                    className="px-3 py-1.5 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-200 text-xs flex items-center gap-1.5"
                  >
                    <Download className="w-3.5 h-3.5" /> Download .py
                  </a>
                </div>
              </div>

              <textarea
                rows={15}
                value={codeDraft}
                onChange={(e) => setCodeDraft(e.target.value)}
                className="w-full bg-[#030612] border border-indigo-500/30 rounded-xl p-3.5 font-mono text-xs text-emerald-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />

              <div className="p-3.5 rounded-xl bg-navy-900/70 border border-amber-500/30 flex flex-wrap items-center justify-between gap-3 text-xs">
                <label className="flex items-center gap-2 text-amber-200 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={approveChecked}
                    onChange={(e) => setApproveChecked(e.target.checked)}
                    className="rounded"
                  />
                  <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
                  I have reviewed this script and authorize isolated Playwright execution on {activeScript.target_url}
                </label>
                <button
                  onClick={handleExecuteScript}
                  disabled={running || !approveChecked}
                  className="px-4 py-2 rounded-xl gradient-accent text-white font-semibold flex items-center gap-1.5 disabled:opacity-50"
                >
                  {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                  {running ? 'Running Playwright...' : 'Run Approved Script'}
                </button>
              </div>

              {activeScript.last_execution_output && (
                <div className="p-3.5 rounded-xl bg-black/50 border border-indigo-500/20 text-xs font-mono space-y-2">
                  <div className="flex items-center gap-2 text-white font-semibold">
                    <CheckCircle2 className="w-4 h-4 text-indigo-400" />
                    Last Execution ({activeScript.last_execution_status}):
                  </div>
                  <pre className="text-slate-300 whitespace-pre-wrap max-h-40 overflow-y-auto">
                    {activeScript.last_execution_output}
                  </pre>
                  {failureShot && (
                    <div className="pt-2 border-t border-indigo-500/20 space-y-1">
                      <p className="text-rose-300 font-sans font-semibold">Automatic Failure Screenshot:</p>
                      <img src={failureShot} alt="Failed test screenshot" className="rounded-xl border border-rose-500/30 max-h-64" />
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Per-User Test Execution History */}
      <div className="glass-card rounded-2xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-white">Test Execution History ({executions.length})</h3>
        {executions.length === 0 ? (
          <p className="text-xs text-slate-400">No Playwright execution runs recorded yet for this analysis.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-indigo-500/20 text-slate-400">
                  <th className="py-2 px-3">Case</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 px-3">Mode</th>
                  <th className="py-2 px-3">Duration</th>
                  <th className="py-2 px-3">Failure Screenshot</th>
                  <th className="py-2 px-3">Executed At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-indigo-500/10">
                {executions.map((ex) => (
                  <tr key={ex.id}>
                    <td className="py-2 px-3 text-white font-medium">
                      {ex.case_code || `#${ex.test_case_id}`} {ex.scenario ? `— ${ex.scenario.slice(0, 45)}` : ''}
                    </td>
                    <td className="py-2 px-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                          ex.execution_status === 'Pass'
                            ? 'bg-emerald-500/20 text-emerald-300'
                            : 'bg-rose-500/20 text-rose-300'
                        }`}
                      >
                        {ex.execution_status}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-slate-300">{ex.execution_mode}</td>
                    <td className="py-2 px-3 text-slate-300">{ex.duration_ms ?? 0} ms</td>
                    <td className="py-2 px-3">
                      {ex.screenshot_path ? (
                        <a
                          href={ex.screenshot_path}
                          target="_blank"
                          rel="noreferrer"
                          className="text-rose-300 underline hover:text-rose-200"
                        >
                          View Screenshot
                        </a>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                    <td className="py-2 px-3 text-slate-400">
                      {ex.executed_at ? new Date(ex.executed_at).toLocaleString() : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
