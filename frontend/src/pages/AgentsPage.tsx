import React, { useEffect, useState } from 'react';
import { Bot, Play, CheckCircle2, Clock, Loader2, XCircle, ChevronDown, ChevronUp } from 'lucide-react';
import { ApiService } from '../services/api';
import { AgentExecutionItem } from '../types';

interface AgentsPageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const AgentsPage: React.FC<AgentsPageProps> = ({ analysisId, onDataChanged }) => {
  const [agents, setAgents] = useState<AgentExecutionItem[]>([]);
  const [aiMode, setAiMode] = useState('mock');
  const [running, setRunning] = useState(false);
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const loadAgents = () => {
    if (!analysisId) return;
    ApiService.getAgentsStatus(analysisId).then((res) => {
      setAgents(res.agents || []);
      setAiMode(res.ai_mode || 'mock');
    });
  };

  useEffect(() => {
    loadAgents();
  }, [analysisId]);

  const handleRunOrchestrator = async () => {
    if (!analysisId) return;
    setRunning(true);
    const es = new EventSource(`/api/agents/stream/${analysisId}`);
    es.onmessage = (ev) => {
      try {
        const parsed = JSON.parse(ev.data);
        if (parsed.agents) {
          setAgents(parsed.agents);
        }
      } catch {
        // ignore malformed tick
      }
    };
    es.onerror = () => es.close();
    try {
      const res = await ApiService.runAgents(analysisId);
      setAgents(res.agents || []);
      onDataChanged();
    } finally {
      es.close();
      setRunning(false);
    }
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to view Master AI Orchestrator status.</div>;
  }

  const statusBadge = (status: string) => {
    if (status === 'Completed')
      return <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 text-xs flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" /> Completed</span>;
    if (status === 'Running')
      return <span className="px-2.5 py-0.5 rounded-full bg-blue-500/15 text-blue-300 border border-blue-500/30 text-xs flex items-center gap-1"><Loader2 className="w-3.5 h-3.5 animate-spin" /> Running</span>;
    if (status === 'Failed')
      return <span className="px-2.5 py-0.5 rounded-full bg-rose-500/15 text-rose-300 border border-rose-500/30 text-xs flex items-center gap-1"><XCircle className="w-3.5 h-3.5" /> Failed</span>;
    return <span className="px-2.5 py-0.5 rounded-full bg-slate-500/15 text-slate-300 border border-slate-500/30 text-xs flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> Waiting</span>;
  };

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Bot className="w-5 h-5 text-purple-400" /> Master AI Orchestrator (10 Specialized Agents)
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Each specialized agent executes dedicated analysis services and logs structured outputs. Active mode:{' '}
            <span className="text-indigo-300 font-semibold uppercase">{aiMode}</span>
          </p>
        </div>
        <button
          onClick={handleRunOrchestrator}
          disabled={running}
          className="px-4 py-2.5 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-2 shadow-lg shadow-indigo-500/25 disabled:opacity-60"
        >
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          {running ? 'Running Orchestrator...' : 'Re-Run All 10 Agents'}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {agents.map((ag) => {
          const isOpen = expandedId === ag.id;
          return (
            <div key={ag.id} className="glass-card rounded-2xl p-4 space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-300 text-xs font-bold flex items-center justify-center">
                      {ag.agent_order}
                    </span>
                    <h3 className="text-sm font-semibold text-white">{ag.agent_name}</h3>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">{ag.agent_role}</p>
                </div>
                {statusBadge(ag.status)}
              </div>

              {ag.summary && (
                <div className="p-2.5 rounded-xl bg-navy-900/60 border border-indigo-500/15 text-xs text-slate-200">
                  {ag.summary}
                </div>
              )}

              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>Duration: {ag.duration_ms != null ? `${ag.duration_ms} ms` : 'Pending'}</span>
                <button
                  onClick={() => setExpandedId(isOpen ? null : ag.id)}
                  className="text-indigo-300 hover:text-indigo-200 flex items-center gap-1"
                >
                  {isOpen ? 'Hide Logs' : 'View Execution Logs'}
                  {isOpen ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                </button>
              </div>

              {isOpen && (
                <div className="p-3 rounded-xl bg-black/40 border border-indigo-500/20 space-y-2 text-[11px] font-mono">
                  {(ag.logs || []).map((line, i) => (
                    <div key={i} className="text-slate-300">
                      &gt; {line}
                    </div>
                  ))}
                  {ag.output_json && (
                    <pre className="mt-2 pt-2 border-t border-slate-800 text-indigo-300 overflow-x-auto max-h-40">
                      {JSON.stringify(ag.output_json, null, 2)}
                    </pre>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
