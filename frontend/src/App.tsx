import { Suspense, lazy, useEffect, useState } from 'react';
import { SidebarLayout } from './layouts/SidebarLayout';
import { AuthGate, AuthUser } from './components/AuthGate';
import { ToastProvider, useToast } from './components/ToastProvider';
import { ApiService } from './services/api';
import { useAnalysisState } from './hooks/useAnalysisState';
import { NavPage, WebsiteAnalysis } from './types';

const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const AnalyzePage = lazy(() => import('./pages/AnalyzePage').then((m) => ({ default: m.AnalyzePage })));
const ElementsPage = lazy(() => import('./pages/ElementsPage').then((m) => ({ default: m.ElementsPage })));
const AgentsPage = lazy(() => import('./pages/AgentsPage').then((m) => ({ default: m.AgentsPage })));
const TestGeneratorPage = lazy(() => import('./pages/TestGeneratorPage').then((m) => ({ default: m.TestGeneratorPage })));
const TestManagementPage = lazy(() => import('./pages/TestManagementPage').then((m) => ({ default: m.TestManagementPage })));
const CoveragePage = lazy(() => import('./pages/CoveragePage').then((m) => ({ default: m.CoveragePage })));
const RiskPage = lazy(() => import('./pages/RiskPage').then((m) => ({ default: m.RiskPage })));
const VisualPage = lazy(() => import('./pages/VisualPage').then((m) => ({ default: m.VisualPage })));
const AccessibilityPage = lazy(() => import('./pages/AccessibilityPage').then((m) => ({ default: m.AccessibilityPage })));
const ResponsivePage = lazy(() => import('./pages/ResponsivePage').then((m) => ({ default: m.ResponsivePage })));
const BugsPage = lazy(() => import('./pages/BugsPage').then((m) => ({ default: m.BugsPage })));
const AutomationPage = lazy(() => import('./pages/AutomationPage').then((m) => ({ default: m.AutomationPage })));
const ChangesPage = lazy(() => import('./pages/ChangesPage').then((m) => ({ default: m.ChangesPage })));
const TestDataPage = lazy(() => import('./pages/TestDataPage').then((m) => ({ default: m.TestDataPage })));
const ChatbotPage = lazy(() => import('./pages/ChatbotPage').then((m) => ({ default: m.ChatbotPage })));
const ReportsPage = lazy(() => import('./pages/ReportsHistorySettings').then((m) => ({ default: m.ReportsPage })));
const HistoryPage = lazy(() => import('./pages/ReportsHistorySettings').then((m) => ({ default: m.HistoryPage })));
const SettingsPage = lazy(() => import('./pages/ReportsHistorySettings').then((m) => ({ default: m.SettingsPage })));

function AppContent() {
  const { notify } = useToast();
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [activePage, setActivePage] = useState<NavPage>('dashboard');
  const {
    analyses,
    activeAnalysisId,
    setActiveAnalysisId,
    aiMode,
    refreshTrigger,
    refreshAll,
  } = useAnalysisState();
  const [seeding, setSeeding] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('tg_token');
    if (!token) {
      setAuthChecking(false);
      return;
    }
    ApiService.getMe()
      .then((res) => setAuthUser(res.user || null))
      .catch(() => {
        localStorage.removeItem('tg_token');
        setAuthUser(null);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  const handleAuthenticated = (user: AuthUser) => {
    setAuthUser(user);
    refreshAll();
    notify(`Signed in as ${user.full_name || user.username}`, 'success');
  };

  const handleLogout = () => {
    localStorage.removeItem('tg_token');
    setAuthUser(null);
    notify('Signed out successfully.', 'info');
  };

  if (authChecking) {
    return (
      <div className="min-h-screen bg-[#050816] flex items-center justify-center text-xs text-slate-400">
        Verifying session...
      </div>
    );
  }

  if (!authUser) {
    return <AuthGate onAuthenticated={handleAuthenticated} />;
  }

  const handleAnalysisCompleted = (analysis: WebsiteAnalysis) => {
    setActiveAnalysisId(analysis.id);
    refreshAll();
  };

  const handleSeedDemo = async () => {
    setSeeding(true);
    try {
      const res = await ApiService.seedDemo();
      if (res.analysis?.id) {
        setActiveAnalysisId(res.analysis.id);
      }
      refreshAll();
      notify('Sample website analysis seeded successfully.', 'success');
    } catch {
      notify('Failed to seed sample analysis.', 'error');
    } finally {
      setSeeding(false);
    }
  };

  return (
    <SidebarLayout
      activePage={activePage}
      onNavigate={setActivePage}
      analyses={analyses}
      activeAnalysisId={activeAnalysisId}
      onSelectAnalysis={setActiveAnalysisId}
      aiMode={aiMode}
      onSeedDemo={handleSeedDemo}
      seeding={seeding}
      authUser={authUser}
      onLogout={handleLogout}
    >
      <Suspense
        fallback={
          <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400 animate-pulse">
            Loading module...
          </div>
        }
      >
        {activePage === 'dashboard' && (
          <DashboardPage
            onSelectAnalysis={setActiveAnalysisId}
            onNavigate={setActivePage}
            refreshTrigger={refreshTrigger}
            userName={authUser.full_name || authUser.username}
          />
        )}
        {activePage === 'analyze' && (
          <AnalyzePage onAnalysisCompleted={handleAnalysisCompleted} onNavigate={setActivePage} />
        )}
        {activePage === 'elements' && (
          <ElementsPage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'agents' && (
          <AgentsPage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'generator' && (
          <TestGeneratorPage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'management' && (
          <TestManagementPage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'coverage' && (
          <CoveragePage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'risk' && (
          <RiskPage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'visual' && <VisualPage analysisId={activeAnalysisId} />}
        {activePage === 'accessibility' && <AccessibilityPage analysisId={activeAnalysisId} />}
        {activePage === 'responsive' && <ResponsivePage analysisId={activeAnalysisId} />}
        {activePage === 'bugs' && <BugsPage analysisId={activeAnalysisId} />}
        {activePage === 'automation' && (
          <AutomationPage analysisId={activeAnalysisId} onDataChanged={refreshAll} />
        )}
        {activePage === 'changes' && <ChangesPage analysisId={activeAnalysisId} />}
        {activePage === 'testdata' && <TestDataPage analysisId={activeAnalysisId} />}
        {activePage === 'chatbot' && <ChatbotPage analysisId={activeAnalysisId} />}
        {activePage === 'reports' && <ReportsPage analysisId={activeAnalysisId} />}
        {activePage === 'history' && (
          <HistoryPage
            onSelectAnalysis={setActiveAnalysisId}
            onNavigate={setActivePage}
            onDataChanged={refreshAll}
          />
        )}
        {activePage === 'settings' && <SettingsPage onSettingsUpdated={refreshAll} />}
      </Suspense>
    </SidebarLayout>
  );
}

export function App() {
  return (
    <ToastProvider>
      <AppContent />
    </ToastProvider>
  );
}

export default App;
