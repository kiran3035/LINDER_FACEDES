'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import api from '@/lib/api';
import ScoreBadge from '@/components/ui/ScoreBadge';
import Badge from '@/components/ui/Badge';
import { formatDate, formatCurrency } from '@/lib/utils';
import type { Opportunity, MatchResult } from '@/types';

interface MatchRow {
  opportunity: Opportunity;
  match: MatchResult;
}

export default function RecentMatches() {
  const [matches, setMatches] = useState<MatchRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getMatches({ min_score: 50, page_size: 8 })
      .then((data) => setMatches(data.matches || []))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="card p-6 animate-pulse h-64 bg-gray-50" />;
  }

  return (
    <div className="card">
      <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
        <h2 className="font-semibold text-gray-900">Top Matched Opportunities</h2>
        <Link href="/matches" className="text-sm text-brand-600 hover:text-brand-700 font-medium">
          View all →
        </Link>
      </div>

      {matches.length === 0 ? (
        <div className="px-6 py-12 text-center text-gray-400 text-sm">
          No matched opportunities yet. Configure sources and trigger a crawl to get started.
        </div>
      ) : (
        <div className="divide-y divide-gray-50">
          {matches.map(({ opportunity: opp, match }) => (
            <Link
              key={opp.id}
              href={`/opportunities/${opp.id}`}
              className="flex items-start gap-4 px-6 py-4 hover:bg-gray-50 transition-colors"
            >
              <ScoreBadge score={match?.overall_score} size="sm" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 truncate">{opp.title}</p>
                <p className="text-xs text-gray-500 mt-0.5 truncate">
                  {opp.issuer || opp.source_name} • {opp.state || opp.location_raw || 'Location TBD'}
                </p>
                <div className="flex items-center gap-2 mt-1.5">
                  {opp.match_priority && (
                    <Badge label={opp.match_priority} variant="priority" />
                  )}
                  {opp.due_date && (
                    <span className="text-xs text-gray-400">Due {formatDate(opp.due_date)}</span>
                  )}
                  {opp.estimated_value && (
                    <span className="text-xs text-gray-400">{formatCurrency(opp.estimated_value)}</span>
                  )}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
