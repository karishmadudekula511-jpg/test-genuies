import React, { useEffect, useState } from 'react';
import {
  LayoutDashboard,
  Globe,
  Code2,
  Bot,
  Sparkles,
  ClipboardCheck,
  Target,
  ShieldAlert,
  Eye,
  Accessibility,
  Smartphone,
  Bug,
  Terminal,
  GitCompare,
  Database,
  MessageSquare,
  FileBarChart,
  History,
  Settings,
  Menu,
  X,
  Zap,
  UserCheck,
  LogOut,
  Sun,
  Moon,
} from 'lucide-react';
import { AuthUser } from '../components/AuthGate';
import { NavPage, WebsiteAnalysis } from '../types';

export const NAV_ITEMS: Array<{ id: NavPage; label: string; icon: React.ComponentType<any> }> = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'analyze', label: 'Analyze Website', icon: Globe },
  { id: 'elements', label: 'Detected Elements', icon: Code2 },
  { id: 'agents', label: 'AI Agents', icon: Bot },
  { id: 'generator', label: 'Test Case Generator', icon: Sparkles },
  { id: 'management', label: 'Test Case Management', icon: ClipboardCheck },
  { id: 'coverage', label: 'Coverage Analyzer', icon: Target },
  { id: 'risk', label: 'Risk Analysis', icon: ShieldAlert },
  { id: 'visual', label: 'Visual Testing', icon: Eye },
  { id: 'accessibility', label: 'Accessibility Testing', icon: Accessibility },
  { id: 'responsive', label: 'Responsive Testing', icon: Smartphone },
  { id: 'bugs', label: 'Bug Prediction', icon: Bug },
  { id: 'automation', label: 'Automation Scripts', icon: Terminal },
  { id: 'changes', label: 'Website Changes', icon: GitCompare },
  { id: 'testdata', label: 'Test Data Generator', icon: Database },
  { id: 'chatbot', label: 'AI Chatbot', icon: MessageSquare },
  { id: 'reports', label: 'Reports', icon: FileBarChart },
  { id: 'history', label: 'History', icon: History },
  { id: 'settings', label: 'Settings', icon: Settings },
];

interface SidebarLayoutProps {
  activePage: NavPage;
  onNavigate: (page: NavPage) => void;
  analyses: WebsiteAnalysis[];
  activeAnalysisId: number | null;
  onSelectAnalysis: (id: number) => void;
  aiMode: string;
  onSeedDemo: () => void;
  seeding: boolean;
  authUser: AuthUser;
  onLogout: () => void;
  children: React.ReactNode;
}

export const SidebarLayout: React.FC<SidebarLayoutProps> = ({
  activePage,
  onNavigate,
  analyses,
  activeAnalysisId,
  onSelectAnalysis,
  aiMode,
  onSeedDemo,
  seeding,
  authUser,
  onLogout,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [theme, setTheme] = useState<'dark' | 'light'>(() =>
    localStorage.getItem('tg_theme') === 'light' ? 'light' : 'dark'
  );

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'light') {
      root.classList.add('light');
    } else {
      root.classList.remove('light');
    }
    localStorage.setItem('tg_theme', theme);
  }, [theme]);

  const activeAnalysis = analyses.find((a) => a.id === activeAnalysisId) || null;

  return (
    <div className="min-h-screen flex bg-[#050816] text-slate-100">
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-50 h-screen w-64 shrink-0 bg-[#080d20]/95 border-r border-indigo-500/20 flex flex-col transition-transform duration-200 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="px-4 py-4 border-b border-indigo-500/20 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl gradient-accent flex items-center justify-center shadow-lg shadow-indigo-500/30">
              <Zap className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-wide text-white">TestGenius AI</h1>
              <p className="text-[10px] text-indigo-300/80 uppercase tracking-wider">Multi-Agent QA</p>
            </div>
          </div>
          <button
            onClick={() => setMobileOpen(false)}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id);
                  setMobileOpen(false);
                }}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium transition-all ${
                  active
                    ? 'gradient-accent text-white shadow-md shadow-indigo-600/30'
                    : 'text-slate-300/85 hover:text-white hover:bg-indigo-500/10'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-3 border-t border-indigo-500/20">
          <div className="rounded-xl bg-indigo-950/50 border border-indigo-500/20 p-2.5 text-[11px]">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">AI Engine</span>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                  aiMode === 'live'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'bg-amber-500/20 text-amber-300'
                }`}
              >
                {aiMode === 'live' ? 'LIVE LLM' : 'MOCK FALLBACK'}
              </span>
            </div>
            <p className="text-slate-400 mt-1 leading-relaxed">
              {aiMode === 'live'
                ? 'Connected to configured LLM API.'
                : 'Using deterministic heuristic AI mode. Configure key in Settings.'}
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 bg-[#080d20]/80 backdrop-blur-md border-b border-indigo-500/20 px-4 lg:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-indigo-500/10 text-slate-200"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <h2 className="text-sm font-semibold text-white">
                {NAV_ITEMS.find((n) => n.id === activePage)?.label}
              </h2>
              <p className="text-xs text-slate-400">
                {activeAnalysis
                  ? `Active Target: ${activeAnalysis.domain || activeAnalysis.url} (#${activeAnalysis.id})`
                  : 'No website selected — analyze a URL or load sample demo'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 flex-wrap">
            {analyses.length > 0 && (
              <select
                value={activeAnalysisId ?? ''}
                onChange={(e) => onSelectAnalysis(Number(e.target.value))}
                className="bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500 max-w-xs"
              >
                {analyses.map((a) => (
                  <option key={a.id} value={a.id}>
                    #{a.id} — {a.domain || a.url} ({a.status})
                  </option>
                ))}
              </select>
            )}
            <button
              onClick={onSeedDemo}
              disabled={seeding}
              className="px-3 py-1.5 rounded-xl text-xs font-medium bg-indigo-500/15 hover:bg-indigo-500/25 border border-indigo-400/30 text-indigo-200 transition disabled:opacity-50"
            >
              {seeding ? 'Seeding Demo...' : '+ Load Sample Demo'}
            </button>
            <button
              onClick={() => onNavigate('analyze')}
              className="px-3 py-1.5 rounded-xl text-xs font-semibold gradient-accent text-white shadow-md shadow-indigo-500/25 hover:opacity-95 transition"
            >
              + Analyze URL
            </button>
            <button
              onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
              title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} theme`}
              className="p-2 rounded-xl bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/25 text-indigo-200 transition"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-indigo-500" />}
            </button>
            <div className="flex items-center gap-1.5 pl-2 border-l border-indigo-500/20">
              <span className="text-xs text-emerald-300 flex items-center gap-1">
                <UserCheck className="w-3.5 h-3.5" /> {authUser.username}
              </span>
              <button
                onClick={onLogout}
                title="Sign out"
                className="p-1.5 rounded-lg bg-slate-800/70 hover:bg-rose-500/20 text-slate-300 hover:text-rose-300"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
