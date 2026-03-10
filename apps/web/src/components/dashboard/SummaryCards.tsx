'use client';

import { useEffect, useState } from 'react';
import api from '@/lib/api';
import type { SystemStats } from '@/types';

interface StatCardProps {
  label: string;
  value: number | string;
  sub?: string;
  accent?: string;
}

function StatCard({ label, value, sub, accent = 'border-brand-500' }: StatCardProps) {
  return (
    <div className={`card p-6 border-l-4 ${accent}`}>
      <p className="text-sm text-gray-500 font-medium">{label}</p>
      <p className="text-3xl font-bold text-gray-900 mt-1">{value}</p>
      {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
    </div>
  );
}

export default function SummaryCards() {
  const [stats, setStats] = useState<SystemStats | null>(null);
  const [matchSummary, setMatchSummary] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getStats(), api.getMatchSummary()])
      .then(([s, m]) => {
        setStats(s);
        setMatchSummary(m);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="card p-6 animate-pulse h-28 bg-gray-50" />
        ))}
      </div>
    );
  }

  const byPriority = (matchSummary?.by_priority as Record<string, number>) || {};

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      <StatCard
        label="Active Sources"
        value={stats?.sources.active ?? 0}
        sub={`${stats?.sources.total ?? 0} total`}
        accent="border-blue-500"
      />
      <StatCard
        label="New Opportunities"
        value={stats?.opportunities.new ?? 0}
        sub={`${stats?.opportunities.total ?? 0} total tracked`}
        accent="border-green-500"
      />
      <StatCard
        label="High Priority Matches"
        value={stats?.opportunities.high_priority ?? 0}
        sub={`${byPriority.critical ?? 0} critical`}
        accent="border-red-500"
      />
      <StatCard
        label="Crawl Runs"
        value={stats?.crawl_runs.total ?? 0}
        sub="all time"
        accent="border-purple-500"
      />
    </div>
  );
}
