'use client';

import { useEffect, useState, useCallback } from 'react';
import TopBar from '@/components/layout/TopBar';
import FilterBar from '@/components/opportunities/FilterBar';
import OpportunityCard from '@/components/opportunities/OpportunityCard';
import api from '@/lib/api';
import type { Opportunity } from '@/types';

const defaultFilters = { status: '', priority: '', min_score: '', state: '' };

export default function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState(defaultFilters);

  const loadOpportunities = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, unknown> = { page, page_size: 20 };
      if (filters.status) params.status = filters.status;
      if (filters.priority) params.priority = filters.priority;
      if (filters.min_score) params.min_score = Number(filters.min_score);
      if (filters.state) params.state = filters.state;

      const data = await api.getOpportunities(params);
      setOpportunities(data.opportunities || []);
      setTotal(data.total || 0);
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => { loadOpportunities(); }, [loadOpportunities]);

  function handleFilterChange(key: string, value: string) {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  }

  return (
    <div>
      <TopBar
        title="Opportunities"
        subtitle={`${total} total opportunities tracked`}
      />
      <FilterBar
        filters={filters}
        onChange={handleFilterChange}
        onReset={() => { setFilters(defaultFilters); setPage(1); }}
      />

      <div className="p-6">
        {loading ? (
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="card p-5 animate-pulse h-24 bg-gray-50" />
            ))}
          </div>
        ) : opportunities.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <p className="text-lg">No opportunities found</p>
            <p className="text-sm mt-1">Try adjusting your filters or trigger a crawl from the Sources page.</p>
          </div>
        ) : (
          <>
            <div className="space-y-3">
              {opportunities.map((opp) => (
                <OpportunityCard key={opp.id} opportunity={opp} />
              ))}
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between mt-6">
              <p className="text-sm text-gray-500">
                Showing {(page - 1) * 20 + 1}–{Math.min(page * 20, total)} of {total}
              </p>
              <div className="flex gap-2">
                <button
                  className="btn-secondary text-sm px-3 py-1.5"
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page === 1}
                >
                  Previous
                </button>
                <button
                  className="btn-secondary text-sm px-3 py-1.5"
                  onClick={() => setPage((p) => p + 1)}
                  disabled={page * 20 >= total}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
