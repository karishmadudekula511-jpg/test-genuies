import React, { useEffect, useState } from 'react';
import { ClipboardCheck, Plus, Search, Trash2, Edit3, Save, X } from 'lucide-react';
import { ApiService } from '../services/api';
import { TestCase } from '../types';
import { CategoryBadge, PriorityBadge } from '../components/StatCard';

interface TestManagementPageProps {
  analysisId: number | null;
  onDataChanged: () => void;
}

export const TestManagementPage: React.FC<TestManagementPageProps> = ({ analysisId, onDataChanged }) => {
  const [cases, setCases] = useState<TestCase[]>([]);
  const [executions, setExecutions] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('all');
  const [prioFilter, setPrioFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [sortBy, setSortBy] = useState<'code' | 'priority'>('code');
  const [editing, setEditing] = useState<TestCase | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [newCase, setNewCase] = useState({
    scenario: '',
    description: '',
    expected_result: '',
    category: 'Functional',
    priority: 'Medium',
    test_data: '',
  });

  const loadCases = () => {
    if (!analysisId) return;
    ApiService.getTestCases(analysisId, {
      category: catFilter,
      priority: prioFilter,
      status: statusFilter,
      search,
    }).then((res) => {
      setCases(res.test_cases || []);
      setExecutions(res.execution_results || []);
    });
  };

  useEffect(() => {
    loadCases();
  }, [analysisId, catFilter, prioFilter, statusFilter]);

  const handleStatusChange = async (tc: TestCase, newStatus: string) => {
    await ApiService.updateTestCase(tc.id, { status: newStatus });
    loadCases();
    onDataChanged();
  };

  const handleSaveEdit = async () => {
    if (!editing) return;
    await ApiService.updateTestCase(editing.id, {
      scenario: editing.scenario,
      description: editing.description,
      expected_result: editing.expected_result,
      priority: editing.priority,
      category: editing.category,
      status: editing.status,
      tester_notes: editing.tester_notes,
    });
    setEditing(null);
    loadCases();
    onDataChanged();
  };

  const handleDelete = async (id: number) => {
    await ApiService.deleteTestCase(id);
    loadCases();
    onDataChanged();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!analysisId || !newCase.scenario.trim()) return;
    await ApiService.createTestCase(analysisId, {
      ...newCase,
      description: newCase.description || newCase.scenario,
      expected_result: newCase.expected_result || 'Expected UI behavior verified by tester.',
      test_steps: ['Open target page', 'Execute manual test scenario', 'Verify expected result'],
      is_inferred: false,
    });
    setShowAdd(false);
    setNewCase({ scenario: '', description: '', expected_result: '', category: 'Functional', priority: 'Medium', test_data: '' });
    loadCases();
    onDataChanged();
  };

  if (!analysisId) {
    return <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">Select or analyze a website to manage test cases.</div>;
  }

  const sorted = [...cases].sort((a, b) => {
    if (sortBy === 'priority') {
      const order = { High: 0, Medium: 1, Low: 2 };
      return (order[a.priority] ?? 3) - (order[b.priority] ?? 3);
    }
    return a.case_code.localeCompare(b.case_code);
  });

  return (
    <div className="space-y-5">
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <ClipboardCheck className="w-5 h-5 text-emerald-400" /> Test Case Management & Execution Log
            </h2>
            <p className="text-xs text-slate-400">Search, filter, edit, assign priority, record tester notes, and track separate execution results.</p>
          </div>
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="px-3.5 py-2 rounded-xl gradient-accent text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" /> Add Test Case
          </button>
        </div>

        {/* Filters */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 text-xs">
          <div className="relative flex">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadCases()}
              placeholder="Search scenario or ID..."
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-navy-900/90 border border-indigo-500/30 text-white"
            />
          </div>
          <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)} className="bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
            <option value="all">All Categories</option>
            <option value="Positive">Positive</option>
            <option value="Negative">Negative</option>
            <option value="Functional">Functional</option>
            <option value="Edge">Edge</option>
            <option value="Security">Security</option>
          </select>
          <select value={prioFilter} onChange={(e) => setPrioFilter(e.target.value)} className="bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
            <option value="all">All Priorities</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
            <option value="all">All Statuses</option>
            <option value="Not Executed">Not Executed</option>
            <option value="Pass">Pass</option>
            <option value="Fail">Fail</option>
            <option value="Blocked">Blocked</option>
          </select>
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value as any)} className="bg-navy-900/90 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
            <option value="code">Sort by ID</option>
            <option value="priority">Sort by Priority</option>
          </select>
        </div>

        {showAdd && (
          <form onSubmit={handleCreate} className="p-4 rounded-xl bg-navy-900/80 border border-indigo-500/30 space-y-3 text-xs">
            <p className="font-semibold text-white">Create Custom Test Case</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input
                required
                placeholder="Scenario title"
                value={newCase.scenario}
                onChange={(e) => setNewCase({ ...newCase, scenario: e.target.value })}
                className="bg-navy-950 border border-indigo-500/30 rounded-lg px-3 py-2 text-white"
              />
              <input
                placeholder="Test data"
                value={newCase.test_data}
                onChange={(e) => setNewCase({ ...newCase, test_data: e.target.value })}
                className="bg-navy-950 border border-indigo-500/30 rounded-lg px-3 py-2 text-white"
              />
              <input
                placeholder="Description"
                value={newCase.description}
                onChange={(e) => setNewCase({ ...newCase, description: e.target.value })}
                className="bg-navy-950 border border-indigo-500/30 rounded-lg px-3 py-2 text-white"
              />
              <input
                placeholder="Expected result"
                value={newCase.expected_result}
                onChange={(e) => setNewCase({ ...newCase, expected_result: e.target.value })}
                className="bg-navy-950 border border-indigo-500/30 rounded-lg px-3 py-2 text-white"
              />
            </div>
            <div className="flex gap-2">
              <select value={newCase.category} onChange={(e) => setNewCase({ ...newCase, category: e.target.value })} className="bg-navy-950 border border-indigo-500/30 rounded-lg px-3 py-1.5 text-white">
                <option>Positive</option><option>Negative</option><option>Functional</option><option>Edge</option><option>Security</option>
              </select>
              <select value={newCase.priority} onChange={(e) => setNewCase({ ...newCase, priority: e.target.value })} className="bg-navy-950 border border-indigo-500/30 rounded-lg px-3 py-1.5 text-white">
                <option>High</option><option>Medium</option><option>Low</option>
              </select>
              <button type="submit" className="px-4 py-1.5 rounded-lg gradient-accent text-white font-semibold">Save</button>
            </div>
          </form>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-indigo-500/20 text-slate-400">
                <th className="py-2.5 px-3">ID</th>
                <th className="py-2.5 px-3">Scenario</th>
                <th className="py-2.5 px-3">Category</th>
                <th className="py-2.5 px-3">Priority</th>
                <th className="py-2.5 px-3">Execution Status</th>
                <th className="py-2.5 px-3">Tester Notes</th>
                <th className="py-2.5 px-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-indigo-500/10">
              {sorted.map((tc) => (
                <tr key={tc.id} className="hover:bg-indigo-500/5">
                  <td className="py-2.5 px-3 font-mono text-indigo-300 font-semibold">{tc.case_code}</td>
                  <td className="py-2.5 px-3 text-white max-w-xs">{tc.scenario}</td>
                  <td className="py-2.5 px-3"><CategoryBadge category={tc.category} /></td>
                  <td className="py-2.5 px-3"><PriorityBadge priority={tc.priority} /></td>
                  <td className="py-2.5 px-3">
                    <select
                      value={tc.status}
                      onChange={(e) => handleStatusChange(tc, e.target.value)}
                      className="bg-navy-900 border border-indigo-500/30 rounded-lg px-2 py-1 text-xs text-white"
                    >
                      <option value="Not Executed">Not Executed</option>
                      <option value="Pass">Pass</option>
                      <option value="Fail">Fail</option>
                      <option value="Blocked">Blocked</option>
                    </select>
                  </td>
                  <td className="py-2.5 px-3 text-slate-400 max-w-[160px] truncate">{tc.tester_notes || '—'}</td>
                  <td className="py-2.5 px-3">
                    <div className="flex items-center gap-1.5">
                      <button onClick={() => setEditing(tc)} className="p-1.5 rounded-lg bg-indigo-500/15 text-indigo-300 hover:bg-indigo-500/30">
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => handleDelete(tc.id)} className="p-1.5 rounded-lg bg-rose-500/15 text-rose-300 hover:bg-rose-500/30">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Modal */}
      {editing && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card rounded-2xl p-6 max-w-lg w-full space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white">Edit {editing.case_code}</h3>
              <button onClick={() => setEditing(null)} className="text-slate-400 hover:text-white"><X className="w-4 h-4" /></button>
            </div>
            <input
              value={editing.scenario}
              onChange={(e) => setEditing({ ...editing, scenario: e.target.value })}
              className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white"
            />
            <textarea
              rows={2}
              value={editing.expected_result}
              onChange={(e) => setEditing({ ...editing, expected_result: e.target.value })}
              className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white"
            />
            <textarea
              rows={2}
              placeholder="Tester notes..."
              value={editing.tester_notes || ''}
              onChange={(e) => setEditing({ ...editing, tester_notes: e.target.value })}
              className="w-full bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white"
            />
            <div className="flex gap-2">
              <select value={editing.priority} onChange={(e) => setEditing({ ...editing, priority: e.target.value as any })} className="bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
                <option>High</option><option>Medium</option><option>Low</option>
              </select>
              <select value={editing.status} onChange={(e) => setEditing({ ...editing, status: e.target.value as any })} className="bg-navy-900 border border-indigo-500/30 rounded-xl px-3 py-2 text-white">
                <option>Not Executed</option><option>Pass</option><option>Fail</option><option>Blocked</option>
              </select>
              <button onClick={handleSaveEdit} className="ml-auto px-4 py-2 rounded-xl gradient-accent text-white font-semibold flex items-center gap-1.5">
                <Save className="w-3.5 h-3.5" /> Save Changes
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Separate Execution Results History */}
      {executions.length > 0 && (
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Recorded Test Execution Results (Separate from Scenario Definitions)</h3>
          <div className="space-y-2 text-xs">
            {executions.slice(0, 10).map((ex) => (
              <div key={ex.id} className="p-2.5 rounded-xl bg-navy-900/60 border border-indigo-500/15 flex items-center justify-between gap-2">
                <span className="text-slate-200">
                  Case #{ex.test_case_id} ({ex.execution_mode}): {ex.actual_result || 'Status recorded'}
                </span>
                <span className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-200 font-semibold">{ex.execution_status}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
