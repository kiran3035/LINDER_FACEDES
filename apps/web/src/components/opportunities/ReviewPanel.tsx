'use client';

import { useState } from 'react';
import api from '@/lib/api';

interface ReviewPanelProps {
  opportunityId: string;
  onReviewSubmitted?: () => void;
}

const ACTIONS = [
  { value: 'approve', label: 'Approve', color: 'bg-green-600 text-white hover:bg-green-700' },
  { value: 'reject', label: 'Reject', color: 'bg-red-600 text-white hover:bg-red-700' },
  { value: 'snooze', label: 'Snooze', color: 'bg-yellow-500 text-white hover:bg-yellow-600' },
  { value: 'mark_false_positive', label: 'False Positive', color: 'bg-gray-600 text-white hover:bg-gray-700' },
  { value: 'note', label: 'Add Note', color: 'bg-blue-600 text-white hover:bg-blue-700' },
];

export default function ReviewPanel({ opportunityId, onReviewSubmitted }: ReviewPanelProps) {
  const [action, setAction] = useState('');
  const [notes, setNotes] = useState('');
  const [priority, setPriority] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);

  async function handleSubmit() {
    if (!action) return;
    setSubmitting(true);
    try {
      await api.submitReview(opportunityId, { action, notes, priority: priority || undefined });
      setSuccess(true);
      setAction('');
      setNotes('');
      setPriority('');
      onReviewSubmitted?.();
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card p-5">
      <h3 className="font-semibold text-gray-900 mb-4">Analyst Review</h3>

      {success && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm text-green-700 mb-4">
          Review submitted successfully.
        </div>
      )}

      <div className="flex flex-wrap gap-2 mb-4">
        {ACTIONS.map((a) => (
          <button
            key={a.value}
            onClick={() => setAction(a.value)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors
              ${action === a.value ? a.color : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
          >
            {a.label}
          </button>
        ))}
      </div>

      {action === 'assign_priority' && (
        <select
          className="input-field mb-3"
          value={priority}
          onChange={(e) => setPriority(e.target.value)}
        >
          <option value="">Select priority</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      )}

      <textarea
        className="input-field mb-3"
        rows={3}
        placeholder="Add notes (optional)"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
      />

      <button
        onClick={handleSubmit}
        disabled={!action || submitting}
        className="btn-primary"
      >
        {submitting ? 'Submitting...' : 'Submit Review'}
      </button>
    </div>
  );
}
