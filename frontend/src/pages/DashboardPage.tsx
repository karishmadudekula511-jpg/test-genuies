import React, { useEffect, useState } from 'react';
import {
  Globe,
  FileCheck2,
  CheckCircle2,
  XCircle,
  Workflow,
  Zap,
  AlertTriangle,
  Target,
  Accessibility,
  Terminal,
  Bot,
  FileBarChart,
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  AreaChart,
  Area,
} from 'recharts';
import { ApiService } from '../services/api';
import { StatCard } from '../components/StatCard';
import { NavPage } from '../types';

const PIE_COLORS = ['#10b981', '#f43f5e', '#3b82f6', '#a855f7', '#f59e0b'];
const RISK_COLORS = ['#f43f5e', '#f59e0b', '#10b981'];

interface DashboardPageProps {
  onSelectAnalysis: (id: number) => void;
  onNavigate: (page: NavPage) => void;
  refreshTrigger: number;
  userName?: string;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onSelectAnalysis,
  onNavigate,
  refreshTrigger,
  userName,
}) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    ApiService.getDashboard()
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [refreshTrigger]);

  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 animate-pulse">
        {Array.from({ length: 10 }).map((_, idx) => (
          <div key={idx} className="glass-card rounded-2xl h-24 bg-indigo-950/30" />
        ))}
      </div>
    );
  }

  const s = data?.stats || {};
  const charts = data?.charts || {};
  const recent = data?.recent_analyses || [];
  const agents = data?.agent_activity || [];
  const reports = data?.latest_reports || [];

  return (
    <div className="space-y-6">
      {userName && (
        <div className="glass-card rounded-2xl px-5 py-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white">Welcome back, {userName}</h2>
            <p className="text-xs text-slate-400">
              Your personalized TestGenius AI workspace — isolated test analyses, execution history, and reports.
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs">
            {(charts.execution_distribution || []).map((ex: any) => (
              <span
                key={ex.name}
                className="px-2.5 py-1 rounded-lg bg-navy-900/60 border border-indigo-500/20 text-slate-200"
              >
                {ex.name}: <strong className="text-white">{ex.value}</strong>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* 10 Core KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard label="Total Websites Analyzed" value={s.total_websites_analyzed ?? 0} icon={Globe} accent="blue" />
        <StatCard label="Total Test Cases" value={s.total_test_cases ?? 0} icon={FileCheck2} accent="purple" />
        <StatCard label="Positive Test Cases" value={s.positive_test_cases ?? 0} icon={CheckCircle2} accent="emerald" />
        <StatCard label="Negative Test Cases" value={s.negative_test_cases ?? 0} icon={XCircle} accent="rose" />
        <StatCard label="Functional Test Cases" value={s.functional_test_cases ?? 0} icon={Workflow} accent="cyan" />
        <StatCard label="Edge Test Cases" value={s.edge_test_cases ?? 0} icon={Zap} accent="purple" />
        <StatCard label="Potential Issues" value={s.potential_issues_detected ?? 0} icon={AlertTriangle} accent="amber" />
        <StatCard label="Element Coverage %" value={`${s.test_coverage_percentage ?? 0}%`} sublabel="Element-based coverage" icon={Target} accent="emerald" />
        <StatCard label="Accessibility Issues" value={s.accessibility_issues ?? 0} icon={Accessibility} accent="rose" />
        <StatCard label="Automation Scripts" value={s.automation_scripts_generated ?? 0} icon={Terminal} accent="blue" />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Test Case Distribution</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={(charts.test_case_distribution || []).filter((d: any) => d.value > 0)}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={45}
                  outerRadius={78}
                  paddingAngle={3}
                >
                  {(charts.test_case_distribution || []).map((_: any, i: number) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: '#0f1736', border: '1px solid #334155', borderRadius: 10 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex flex-wrap gap-2 justify-center mt-2">
            {(charts.test_case_distribution || []).map((d: any, i: number) => (
              <span key={d.name} className="text-[11px] text-slate-300 flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                {d.name}: {d.value}
              </span>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Risk Priority Distribution</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.risk_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                <Tooltip contentStyle={{ background: '#0f1736', border: '1px solid #334155', borderRadius: 10 }} />
                <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                  {(charts.risk_distribution || []).map((_: any, i: number) => (
                    <Cell key={i} fill={RISK_COLORS[i % RISK_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Element Coverage Across Analyses</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={charts.coverage_history || []}>
                <defs>
                  <linearGradient id="covGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.6} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} domain={[0, 100]} />
                <Tooltip contentStyle={{ background: '#0f1736', border: '1px solid #334155', borderRadius: 10 }} />
                <Area type="monotone" dataKey="coverage" stroke="#818cf8" fillOpacity={1} fill="url(#covGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Activity Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Recent Analysis History */}
        <div className="glass-card rounded-2xl p-5 lg:col-span-1">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white">Recent Analysis History</h3>
            <button onClick={() => onNavigate('history')} className="text-xs text-indigo-400 hover:text-indigo-300">
              View All
            </button>
          </div>
          {recent.length === 0 ? (
            <p className="text-xs text-slate-400 py-6 text-center">No websites analyzed yet. Click "+ Analyze URL" or "+ Load Sample Demo".</p>
          ) : (
            <div className="space-y-2.5">
              {recent.slice(0, 5).map((item: any) => (
                <button
                  key={item.id}
                  onClick={() => {
                    onSelectAnalysis(item.id);
                    onNavigate('elements');
                  }}
                  className="w-full text-left p-3 rounded-xl bg-navy-900/60 hover:bg-indigo-950/60 border border-indigo-500/15 transition"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-white truncate">{item.domain || item.url}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">{item.status}</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">
                    {item.elements_count} elements · {item.test_cases_count} test cases
                  </p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Agent Execution Activity */}
        <div className="glass-card rounded-2xl p-5 lg:col-span-1">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Bot className="w-4 h-4 text-purple-400" /> Agent Execution Activity
            </h3>
            <button onClick={() => onNavigate('agents')} className="text-xs text-indigo-400 hover:text-indigo-300">
              Orchestrator
            </button>
          </div>
          {agents.length === 0 ? (
            <p className="text-xs text-slate-400 py-6 text-center">No agent executions recorded yet.</p>
          ) : (
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {agents.slice(0, 8).map((ag: any) => (
                <div key={ag.id} className="p-2.5 rounded-xl bg-navy-900/50 border border-indigo-500/15 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-xs font-medium text-slate-100 truncate">{ag.agent_name}</p>
                    <p className="text-[11px] text-slate-400 truncate">{ag.summary || 'Queued'}</p>
                  </div>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 shrink-0">
                    {ag.status} {ag.duration_ms ? `(${ag.duration_ms}ms)` : ''}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Latest Website Reports */}
        <div className="glass-card rounded-2xl p-5 lg:col-span-1">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <FileBarChart className="w-4 h-4 text-blue-400" /> Latest Website Reports
            </h3>
            <button onClick={() => onNavigate('reports')} className="text-xs text-indigo-400 hover:text-indigo-300">
              Export Center
            </button>
          </div>
          {reports.length === 0 ? (
            <p className="text-xs text-slate-400 py-6 text-center">Reports appear here after analyzing a site or exporting Excel/PDF.</p>
          ) : (
            <div className="space-y-2.5">
              {reports.slice(0, 5).map((r: any) => (
                <div
                  key={r.id}
                  className="p-3 rounded-xl bg-navy-900/50 border border-indigo-500/15 flex items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-white uppercase">{r.report_type} Report</p>
                    <p className="text-[11px] text-slate-400 truncate">
                      Analysis #{r.analysis_id} {r.file_name ? `· ${r.file_name}` : ''}
                    </p>
                  </div>
                  <button
                    onClick={() => {
                      onSelectAnalysis(r.analysis_id);
                      onNavigate('reports');
                    }}
                    className="px-2.5 py-1 rounded-lg bg-indigo-500/20 text-indigo-200 text-[11px] hover:bg-indigo-500/30"
                  >
                    Open
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
