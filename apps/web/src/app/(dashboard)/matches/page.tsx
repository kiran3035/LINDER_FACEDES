'use client';

import { useEffect, useState } from 'react';
import TopBar from '@/components/layout/TopBar';
import OpportunityCard from '@/components/opportunities/OpportunityCard';
import api from '@/lib/api';
import type { Opportunity, MatchResult } from '@/types';

interface MatchRow { opportunity: Opportunity; match: MatchResult; }

export default function MatchesPage() {
  const [matches, setMatches] = useState<MatchRow[]>([]);
  const [total, setTotal] = useState(0);
  const [minScore, setMinScore] = useState(40);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getMatches({ min_score: minScore, page_size: 50 })
      .then((data) => { setMatches(data.matches || []); setTotal(data.total || 0); })
      .finally(() => setLoading(false));
  }, [minScore]);

  return (
    <div>
      <TopBar title="Matched Opportunities" subtitle={`${total} opportunities above score threshold`} />

      <div className="flex items-center gap-4 px-6 py-3 bg-gray-50 border-b border-gray-100">
        <label className="text-sm text-gray-600 font-medium">Min Score:</label>
        {[20, 40, 60, 80].map((score) => (
          <button
            key={score}
            onClick={() => setMinScore(score)}
            className={`px-3 py-1 rounded-full text-sm font-medium transition-colors ${
              minScore === score
                ? 'bg-brand-600 text-white'
                : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'
            }`}
          >
            {score}+
          </button>
        ))}
      </div>

      <div className="p-6 space-y-3">
        {loading ? (
          [...Array(5)].map((_, i) => (
            <div key={i} className="card p-5 animate-pulse h-24 bg-gray-50" />
          ))
        ) : matches.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            No matched opportunities at this score threshold.
          </div>
        ) : (
          matches.map(({ opportunity }) => (
            <OpportunityCard key={opportunity.id} opportunity={opportunity} />
          ))
        )}
      </div>
    </div>
  );
}
