import { useCallback, useEffect, useState } from 'react';
import { ApiService } from '../services/api';
import { WebsiteAnalysis } from '../types';

/**
 * Manages the active analysis selection, analysis history list, and AI mode state.
 */
export function useAnalysisState() {
  const [analyses, setAnalyses] = useState<WebsiteAnalysis[]>([]);
  const [activeAnalysisId, setActiveAnalysisId] = useState<number | null>(null);
  const [aiMode, setAiMode] = useState('mock');
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const refreshAll = useCallback(() => {
    setRefreshTrigger((n) => n + 1);
    ApiService.getHistory()
      .then((res) => {
        const list: WebsiteAnalysis[] = res.history || [];
        setAnalyses(list);
        setActiveAnalysisId((prev) => (prev && list.some((a) => a.id === prev) ? prev : list[0]?.id ?? null));
      })
      .catch(() => {});
    ApiService.getSettings()
      .then((res) => setAiMode(res.llm?.active_mode || 'mock'))
      .catch(() => {});
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  return {
    analyses,
    activeAnalysisId,
    setActiveAnalysisId,
    aiMode,
    refreshTrigger,
    refreshAll,
  };
}
