'use client';

import { useEffect, useState } from 'react';
import TopBar from '@/components/layout/TopBar';
import api from '@/lib/api';
import { formatRelativeDate } from '@/lib/utils';
import type { Source } from '@/types';

export default function SourcesPage() {
  const [sources, setSources] = useState<Source[]>([]);
  const [loading, setLoading] = useState(true);
  const [crawling, setCrawling] = useState<string | null>(null);

  useEffect(() => {
    api.getSources()
      .then((data) => setSources(data.sources || []))
      .finally(() => setLoading(false));
  }, []);

  async function triggerCrawl(sourceId?: string) {
    setCrawling(sourceId || 'all');
    try {
      await api.triggerCrawl(sourceId);
      alert('Crawl job queued successfully.');
    } catch {
      alert('Failed to trigger crawl.');
    } finally {
      setCrawling(null);
    }
  }

  async function toggleSource(id: string, enabled: boolean) {
    await api.updateSource(id, { enabled: !enabled });
    setSources((prev) => prev.map((s) => s.id === id ? { ...s, enabled: !enabled } : s));
  }

  return (
    <div>
      <TopBar
        title="Sources"
        subtitle={`${sources.filter((s) => s.enabled).length} of ${sources.length} sources active`}
        action={
          <button
            onClick={() => triggerCrawl()}
            disabled={crawling === 'all'}
            className="btn-primary"
          >
            {crawling === 'all' ? 'Queuing...' : 'Crawl All Sources'}
          </button>
        }
      />

      <div className="p-6">
        {loading ? (
          <div className="space-y-3">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="card p-5 animate-pulse h-20 bg-gray-50" />
            ))}
          </div>
        ) : sources.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <p className="text-lg">No sources configured</p>
            <p className="text-sm mt-1">Run seed_demo_data.py to add demo sources, or create sources via the API.</p>
          </div>
        ) : (
          <div className="card overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-100">
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Source</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Type</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Last Run</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Status</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {sources.map((source) => (
                  <tr key={source.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-900">{source.name}</p>
                      <p className="text-xs text-gray-400 truncate max-w-xs">{source.base_url}</p>
                    </td>
                    <td className="px-4 py-3">
                      <span className="capitalize text-gray-600 text-xs bg-gray-100 px-2 py-0.5 rounded">
                        {source.source_type.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-gray-500">
                      {source.last_run?.last_run_at
                        ? formatRelativeDate(source.last_run.last_run_at)
                        : 'Never'}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-0.5 rounded-full ${
                        source.enabled
                          ? 'bg-green-100 text-green-700'
                          : 'bg-gray-100 text-gray-500'
                      }`}>
                        {source.enabled ? 'Active' : 'Paused'}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => triggerCrawl(source.id)}
                          disabled={crawling === source.id}
                          className="text-xs text-brand-600 hover:text-brand-700 font-medium"
                        >
                          {crawling === source.id ? 'Queuing...' : 'Crawl'}
                        </button>
                        <button
                          onClick={() => toggleSource(source.id, source.enabled)}
                          className="text-xs text-gray-500 hover:text-gray-700"
                        >
                          {source.enabled ? 'Pause' : 'Enable'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
