import Link from 'next/link';
import ScoreBadge from '@/components/ui/ScoreBadge';
import StatusPill from '@/components/ui/StatusPill';
import Badge from '@/components/ui/Badge';
import { formatDate, formatCurrency, formatRelativeDate } from '@/lib/utils';
import type { Opportunity } from '@/types';

interface OpportunityCardProps {
  opportunity: Opportunity;
}

export default function OpportunityCard({ opportunity: opp }: OpportunityCardProps) {
  return (
    <Link href={`/opportunities/${opp.id}`} className="block">
      <div className="card p-5 hover:shadow-md transition-shadow cursor-pointer">
        <div className="flex items-start gap-4">
          <ScoreBadge score={opp.match_score} size="md" />

          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <h3 className="font-medium text-gray-900 leading-snug line-clamp-2">{opp.title}</h3>
              <StatusPill status={opp.status} className="shrink-0" />
            </div>

            <p className="text-sm text-gray-500 mt-1 truncate">
              {opp.issuer || opp.source_name}
              {opp.state && ` • ${opp.state}`}
              {opp.bid_number && ` • ${opp.bid_number}`}
            </p>

            <div className="flex flex-wrap items-center gap-2 mt-2.5">
              {opp.match_priority && opp.match_priority !== 'none' && (
                <Badge label={opp.match_priority} variant="priority" />
              )}
              {opp.project_type && (
                <Badge label={opp.project_type} color="bg-indigo-50 text-indigo-700 border-indigo-100" />
              )}
              {opp.due_date && (
                <span className="text-xs text-gray-500 bg-gray-50 px-2 py-0.5 rounded-md border border-gray-100">
                  Due {formatDate(opp.due_date)}
                </span>
              )}
              {opp.estimated_value && (
                <span className="text-xs text-gray-500">
                  {formatCurrency(opp.estimated_value)}
                </span>
              )}
              <span className="text-xs text-gray-400 ml-auto">
                Detected {formatRelativeDate(opp.detected_at)}
              </span>
            </div>
          </div>
        </div>
      </div>
    </Link>
  );
}
