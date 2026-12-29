import React, { useEffect, useState } from 'react';
import { Code2, PlusCircle, Search } from 'lucide-react';
import { ApiService } from '../services/api';
import { DetectedElement } from '../types';

interface ElementsPageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const ElementsPage: React.FC<ElementsPageProps> = ({ analysisId, onDataChanged }) => {
  const [elements, setElements] = useState<DetectedElement[]>([]);
  const [typeCounts, setTypeCounts] = useState<Record<string, number>>({});
  const [selectedType, setSelectedType] = useState('all');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!analysisId) return;
    setLoading(true);
    ApiService.getElements(analysisId, selectedType === 'all' ? undefined : selectedType)
      .then((res) => {
        setElements(res.elements || []);
        setTypeCounts(res.type_counts || {});
      })
      .finally(() => setLoading(false));
  }, [analysisId, selectedType]);

  const handleGenerateForElement = async (elId: number) => {
    if (!analysisId) return;
    setNotice(null);
    const res = await ApiService.generateForElement(analysisId, elId);
    setNotice(`Generated ${res.created?.length || 0} targeted test case(s). Element coverage is now ${res.coverage?.coverage_percentage}%.`);
    onDataChanged();
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to inspect detected DOM elements.</div>;
  }

  const filtered = elements.filter((el) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      (el.element_name || '').toLowerCase().includes(q) ||
      (el.selector || '').toLowerCase().includes(q) ||
      (el.accessible_name || '').toLowerCase().includes(q) ||
      el.element_type.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Code2 className="w-5 h-5 text-blue-400" /> Intelligent Webpage Element Detection
            </h2>
            <p className="text-xs text-slate-400">Inspect detected interactive controls, accessible names, selectors, and attributes.</p>
          </div>
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by name or selector..."
              className="pl-9 pr-3 py-1.5 rounded-xl bg-navy-900/90 border border-indigo-500/30 text-xs text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        {/* Type filter pills */}
        <div className="flex flex-wrap gap-1.5">
          <button
            onClick={() => setSelectedType('all')}
            className={`px-3 py-1 rounded-full text-xs font-medium border transition ${
              selectedType === 'all'
                ? 'gradient-accent text-white border-transparent'
                : 'bg-navy-900/70 text-slate-300 border-indigo-500/20 hover:border-indigo-400/50'
            }`}
          >
            All ({Object.values(typeCounts).reduce((a, b) => a + b, 0)})
          </button>
          {Object.entries(typeCounts).map(([type, count]) => (
            <button
              key={type}
              onClick={() => setSelectedType(type)}
              className={`px-3 py-1 rounded-full text-xs font-medium border transition ${
                selectedType === type
                  ? 'gradient-accent text-white border-transparent'
                  : 'bg-navy-900/70 text-slate-300 border-indigo-500/20 hover:border-indigo-400/50'
              }`}
            >
              {type} ({count})
            </button>
          ))}
        </div>

        {notice && (
          <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-xs">{notice}</div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-indigo-500/20 text-slate-400">
                <th className="py-2.5 px-3">Type</th>
                <th className="py-2.5 px-3">Name</th>
                <th className="py-2.5 px-3">Tag / ID</th>
                <th className="py-2.5 px-3">Placeholder</th>
                <th className="py-2.5 px-3">Required</th>
                <th className="py-2.5 px-3">Accessible Name</th>
                <th className="py-2.5 px-3">CSS Selector</th>
                <th className="py-2.5 px-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-indigo-500/10">
              {loading ? (
                <tr>
                  <td colSpan={8} className="py-6 text-center text-slate-400">Loading detected elements...</td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-6 text-center text-slate-400">No elements match the current filter.</td>
                </tr>
              ) : (
                filtered.map((el) => (
                  <tr key={el.id} className="hover:bg-indigo-500/5">
                    <td className="py-2.5 px-3">
                      <span className="px-2 py-0.5 rounded-md bg-blue-500/15 text-blue-300 border border-blue-500/25 font-mono text-[11px]">
                        {el.element_type}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-white font-medium max-w-[160px] truncate">{el.element_name || '—'}</td>
                    <td className="py-2.5 px-3 font-mono text-slate-300">
                      &lt;{el.html_tag}&gt; {el.element_id ? `#${el.element_id}` : ''}
                    </td>
                    <td className="py-2.5 px-3 text-slate-400 max-w-[140px] truncate">{el.placeholder || '—'}</td>
                    <td className="py-2.5 px-3">
                      {el.required ? (
                        <span className="text-amber-300 font-semibold">Yes</span>
                      ) : (
                        <span className="text-slate-500">No</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-slate-300 max-w-[180px] truncate">{el.accessible_name || <span className="text-rose-400">None</span>}</td>
                    <td className="py-2.5 px-3 font-mono text-indigo-300 max-w-[200px] truncate" title={el.selector}>
                      {el.selector}
                    </td>
                    <td className="py-2.5 px-3">
                      {el.is_eligible_for_coverage && (
                        <button
                          onClick={() => handleGenerateForElement(el.id)}
                          className="px-2.5 py-1 rounded-lg bg-indigo-500/20 hover:bg-indigo-500/35 text-indigo-200 text-[11px] flex items-center gap-1 whitespace-nowrap"
                        >
                          <PlusCircle className="w-3 h-3" /> Add Tests
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
