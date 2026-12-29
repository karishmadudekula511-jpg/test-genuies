import React from 'react';
import { LucideIcon } from 'lucide-react';

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  icon: LucideIcon;
  accent?: 'blue' | 'purple' | 'emerald' | 'amber' | 'rose' | 'cyan';
}

const accentMap = {
  blue: 'from-blue-500/20 to-indigo-500/10 text-blue-400 border-blue-500/30',
  purple: 'from-purple-500/20 to-fuchsia-500/10 text-purple-400 border-purple-500/30',
  emerald: 'from-emerald-500/20 to-teal-500/10 text-emerald-400 border-emerald-500/30',
  amber: 'from-amber-500/20 to-orange-500/10 text-amber-400 border-amber-500/30',
  rose: 'from-rose-500/20 to-pink-500/10 text-rose-400 border-rose-500/30',
  cyan: 'from-cyan-500/20 to-sky-500/10 text-cyan-400 border-cyan-500/30',
};

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  sublabel,
  icon: Icon,
  accent = 'blue',
}) => {
  return (
    <div className="glass-card glass-card-hover rounded-2xl p-4 flex items-start justify-between gap-3">
      <div className="min-w-0">
        <p className="text-xs font-medium text-slate-400 truncate">{label}</p>
        <p className="text-2xl font-bold text-white mt-1 tracking-tight">{value}</p>
        {sublabel && <p className="text-[11px] text-slate-400 mt-1 truncate">{sublabel}</p>}
      </div>
      <div className={`p-2.5 rounded-xl bg-gradient-to-br border shrink-0 ${accentMap[accent]}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
};

export const PriorityBadge: React.FC<{ priority: string }> = ({ priority }) => {
  const styles: Record<string, string> = {
    High: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    Critical: 'bg-rose-600/20 text-rose-200 border-rose-500/40',
    Medium: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    Low: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  };
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded-full border ${styles[priority] || styles.Medium}`}>
      {priority}
    </span>
  );
};

export const CategoryBadge: React.FC<{ category: string }> = ({ category }) => {
  const styles: Record<string, string> = {
    Positive: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    Negative: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    Functional: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
    Edge: 'bg-purple-500/15 text-purple-300 border-purple-500/30',
    Security: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  };
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded-full border ${styles[category] || styles.Functional}`}>
      {category}
    </span>
  );
};
