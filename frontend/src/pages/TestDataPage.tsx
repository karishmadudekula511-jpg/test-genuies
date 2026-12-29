import React, { useEffect, useState } from 'react';
import { Database, RefreshCw, Copy, Check } from 'lucide-react';
import { ApiService } from '../services/api';
import { TestDataItem } from '../types';

interface TestDataPageProps {
  analysisId: number | null;
}

export const TestDataPage: React.FC<TestDataPageProps> = ({ analysisId }) => {
  const [items, setItems] = useState<TestDataItem[]>([]);
  const [copiedId, setCopiedId] = useState<number | null>(null);

  useEffect(() => {
    if (!analysisId) return;
    ApiService.getTestData(analysisId).then((res) => setItems(res.items || []));
  }, [analysisId]);

  const handleRegenerate = async () => {
    if (!analysisId) return;
    const res = await ApiService.regenerateTestData(analysisId);
    setItems(res.items || []);
  };

  const handleCopy = (item: TestDataItem) => {
    navigator.clipboard.writeText(item.sample_value);
    setCopiedId(item.id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to generate synthetic test data.</div>;
  }

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Database className="w-5 h-5 text-cyan-400" /> AI Synthetic Test Data Generator
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Strictly synthetic test payloads (example.org, boundary strings, special characters). Zero real credentials or PII.
          </p>
        </div>
        <button
          onClick={handleRegenerate}
          className="px-4 py-2 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-1.5"
        >
          <RefreshCw className="w-4 h-4" /> Regenerate Synthetic Data
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((item) => (
          <div key={item.id} className="glass-card rounded-2xl p-4 text-xs space-y-2">
            <div className="flex items-center justify-between">
              <span className="px-2.5 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 font-semibold">{item.category}</span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300">SYNTHETIC ONLY</span>
            </div>
            <p className="text-slate-400">Target Field: <span className="text-white font-mono">{item.field_name}</span></p>
            <div className="p-2.5 rounded-xl bg-black/40 border border-indigo-500/20 flex items-center justify-between gap-2">
              <code className="text-indigo-200 break-all">{item.sample_value || '(empty string)'}</code>
              <button
                onClick={() => handleCopy(item)}
                className="p-1.5 rounded-lg bg-indigo-500/20 text-indigo-200 hover:bg-indigo-500/35 shrink-0"
              >
                {copiedId === item.id ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
            <p className="text-slate-400">{item.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
};
