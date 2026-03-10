'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import api from '@/lib/api';
import TopBar from '@/components/layout/TopBar';
import ScoreBadge from '@/components/ui/ScoreBadge';
import StatusPill from '@/components/ui/StatusPill';
import Badge from '@/components/ui/Badge';
import ReviewPanel from '@/components/opportunities/ReviewPanel';
import { formatDate, formatCurrency, formatRelativeDate } from '@/lib/utils';
import type { Opportunity, MatchResult, AnalystReview, OpportunityBrief } from '@/types';

interface DetailData {
  opportunity: Opportunity;
  match: MatchResult | null;
  reviews: AnalystReview[];
  attachments: { url: string; filename?: string; signed_url?: string }[];
}

export default function OpportunityDetailPage() {
  const params = useParams();
  const id = params.id as string;
  const [data, setData] = useState<DetailData | null>(null);
  const [brief, setBrief] = useState<OpportunityBrief | null>(null);
  const [briefLoading, setBriefLoading] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api.getOpportunity(id)
      .then((d) => setData(d))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    setBrief(null);
    load();
  }, [id]);

  async function loadBrief() {
    setBriefLoading(true);
    try {
      const response = await api.getOpportunityBrief(id);
      setBrief(response);
    } finally {
      setBriefLoading(false);
    }
  }

  if (loading) {
    return (
      <div>
        <TopBar title="Loading..." />
        <div className="p-6 space-y-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="card p-6 animate-pulse h-32 bg-gray-50" />
          ))}
        </div>
      </div>
    );
  }

  if (!data) {
    return <div className="p-6 text-gray-500">Opportunity not found.</div>;
  }

  const { opportunity: opp, match, reviews, attachments } = data;

  return (
    <div>
      <TopBar
        title={opp.title}
        subtitle={`${opp.source_name} • Detected ${formatRelativeDate(opp.detected_at)}`}
        action={
          <Link href="/opportunities" className="btn-secondary text-sm">
            ← Back
          </Link>
        }
      />

      <div className="p-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main content */}
        <div className="lg:col-span-2 space-y-5">
          {/* Header card */}
          <div className="card p-6">
            <div className="flex items-start gap-5">
              <ScoreBadge score={match?.overall_score} size="lg" />
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <StatusPill status={opp.status} />
                  {opp.match_priority && opp.match_priority !== 'none' && (
                    <Badge label={opp.match_priority} variant="priority" />
                  )}
                  {match?.flags?.map((flag) => (
                    <Badge key={flag} label={flag} color="bg-purple-50 text-purple-700 border-purple-100" />
                  ))}
                </div>
                <h2 className="text-xl font-semibold text-gray-900">{opp.title}</h2>
                <p className="text-gray-500 mt-1">{opp.issuer}</p>
              </div>
            </div>
          </div>

          {/* Key details */}
          <div className="card p-6">
            <h3 className="font-semibold text-gray-900 mb-4">Opportunity Details</h3>
            <dl className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <dt className="text-gray-500">Bid Number</dt>
                <dd className="font-medium">{opp.bid_number || '—'}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Due Date</dt>
                <dd className="font-medium">{opp.due_date ? formatDate(opp.due_date) : '—'}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Location</dt>
                <dd className="font-medium">{opp.location_raw || opp.state || '—'}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Estimated Value</dt>
                <dd className="font-medium">{formatCurrency(opp.estimated_value)}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Project Type</dt>
                <dd className="font-medium capitalize">{opp.project_type || '—'}</dd>
              </div>
              <div>
                <dt className="text-gray-500">Issuer Type</dt>
                <dd className="font-medium capitalize">{opp.issuer_type || '—'}</dd>
              </div>
            </dl>

            <div className="mt-4 pt-4 border-t border-gray-100">
              <dt className="text-gray-500 text-sm mb-1">Source URL</dt>
              <a
                href={opp.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-brand-600 hover:text-brand-700 text-sm break-all"
              >
                {opp.source_url}
              </a>
            </div>
          </div>

          {/* Description */}
          {opp.description && (
            <div className="card p-6">
              <h3 className="font-semibold text-gray-900 mb-3">Description</h3>
              <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">
                {opp.description}
              </p>
            </div>
          )}

          {/* Scope */}
          {opp.scope_text && (
            <div className="card p-6">
              <h3 className="font-semibold text-gray-900 mb-3">Scope of Work</h3>
              <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">
                {opp.scope_text}
              </p>
            </div>
          )}

          {/* Match Evidence */}
          {match && match.hard_filter?.passed && (
            <div className="card p-6">
              <h3 className="font-semibold text-gray-900 mb-3">Match Analysis</h3>
              <div className="space-y-3">
                {match.score_reasons?.map((reason, i) => (
                  <div key={i} className="flex items-start gap-2 text-sm">
                    <span className="text-green-500 mt-0.5">✓</span>
                    <span className="text-gray-700">{reason}</span>
                  </div>
                ))}
                {match.soft_score && (
                  <div className="mt-4 pt-4 border-t border-gray-100 grid grid-cols-3 gap-3 text-sm">
                    {Object.entries({
                      Keywords: match.soft_score.keyword_score,
                      Geography: match.soft_score.geography_score,
                      'Project Type': match.soft_score.project_type_score,
                      'Value Range': match.soft_score.value_range_score,
                      Sector: match.soft_score.sector_score,
                      Semantic: match.soft_score.semantic_score,
                    }).map(([label, score]) => (
                      <div key={label} className="text-center">
                        <p className="text-gray-400 text-xs">{label}</p>
                        <p className="font-semibold text-gray-900">{score?.toFixed(0)}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          <div className="card p-6">
            <div className="flex items-center justify-between gap-3 mb-3">
              <div>
                <h3 className="font-semibold text-gray-900">Executive Brief</h3>
                <p className="text-sm text-gray-500 mt-1">
                  Grounded talking points for customer demos and internal review meetings.
                </p>
              </div>
              <button
                type="button"
                onClick={loadBrief}
                disabled={briefLoading}
                className="btn-secondary text-sm whitespace-nowrap"
              >
                {briefLoading ? 'Generating...' : brief ? 'Refresh Brief' : 'Generate Brief'}
              </button>
            </div>

            {!brief ? (
              <div className="text-sm text-gray-500">
                Use this to generate a concise, grounded summary of why the opportunity does or does not fit Lindner.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <p className="font-medium text-gray-900">{brief.headline}</p>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    brief.source === 'adk'
                      ? 'bg-blue-50 text-blue-700'
                      : 'bg-gray-100 text-gray-600'
                  }`}>
                    {brief.source === 'adk' ? 'Google ADK' : 'Grounded fallback'}
                  </span>
                </div>
                <p className="text-sm text-gray-700 leading-relaxed">{brief.executive_summary}</p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-xs font-semibold tracking-wide text-gray-400 uppercase mb-2">Why Fit</p>
                    <div className="space-y-2">
                      {brief.why_fit.map((item) => (
                        <div key={item} className="flex items-start gap-2">
                          <span className="text-green-600 mt-0.5">+</span>
                          <span className="text-gray-700">{item}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="text-xs font-semibold tracking-wide text-gray-400 uppercase mb-2">Risks</p>
                    <div className="space-y-2">
                      {brief.risks.map((item) => (
                        <div key={item} className="flex items-start gap-2">
                          <span className="text-amber-600 mt-0.5">!</span>
                          <span className="text-gray-700">{item}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <div>
                  <p className="text-xs font-semibold tracking-wide text-gray-400 uppercase mb-2">Next Steps</p>
                  <div className="space-y-2 text-sm">
                    {brief.next_steps.map((item) => (
                      <div key={item} className="flex items-start gap-2">
                        <span className="text-brand-600 mt-0.5">-</span>
                        <span className="text-gray-700">{item}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="pt-4 border-t border-gray-100">
                  <p className="text-xs font-semibold tracking-wide text-gray-400 uppercase mb-2">Grounded Facts</p>
                  <div className="space-y-2 text-sm">
                    {brief.grounded_facts.map((item) => (
                      <div key={item} className="text-gray-600">{item}</div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Attachments */}
          {attachments.length > 0 && (
            <div className="card p-6">
              <h3 className="font-semibold text-gray-900 mb-3">Attachments</h3>
              <div className="space-y-2">
                {attachments.map((att, i) => (
                  <a
                    key={i}
                    href={att.signed_url || att.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-sm text-brand-600 hover:text-brand-700"
                  >
                    <span>📎</span>
                    {att.filename || att.url.split('/').pop()}
                  </a>
                ))}
              </div>
            </div>
          )}

          {/* Review History */}
          {reviews.length > 0 && (
            <div className="card p-6">
              <h3 className="font-semibold text-gray-900 mb-3">Review History</h3>
              <div className="space-y-3">
                {reviews.map((review) => (
                  <div key={review.id} className="border-l-2 border-brand-200 pl-3 text-sm">
                    <div className="flex items-center gap-2">
                      <span className="font-medium capitalize">{review.action.replace('_', ' ')}</span>
                      <span className="text-gray-400">by {review.analyst_name}</span>
                      <span className="text-gray-400 text-xs">{formatRelativeDate(review.created_at)}</span>
                    </div>
                    {review.notes && <p className="text-gray-600 mt-1">{review.notes}</p>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-5">
          <ReviewPanel opportunityId={opp.id} onReviewSubmitted={load} />

          {/* Contact Info */}
          {opp.contact && (opp.contact.email || opp.contact.phone) && (
            <div className="card p-5">
              <h3 className="font-semibold text-gray-900 mb-3">Contact</h3>
              <div className="space-y-1 text-sm">
                {opp.contact.name && <p className="font-medium">{opp.contact.name}</p>}
                {opp.contact.email && (
                  <a href={`mailto:${opp.contact.email}`} className="text-brand-600 block">
                    {opp.contact.email}
                  </a>
                )}
                {opp.contact.phone && <p className="text-gray-600">{opp.contact.phone}</p>}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
