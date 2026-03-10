import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { format, parseISO, formatDistanceToNow } from 'date-fns';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateStr?: string | null): string {
  if (!dateStr) return '—';
  try {
    return format(parseISO(dateStr), 'MMM d, yyyy');
  } catch {
    return dateStr;
  }
}

export function formatRelativeDate(dateStr?: string | null): string {
  if (!dateStr) return '—';
  try {
    return formatDistanceToNow(parseISO(dateStr), { addSuffix: true });
  } catch {
    return dateStr;
  }
}

export function formatCurrency(value?: number | null): string {
  if (value == null) return '—';
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`;
  return `$${value.toLocaleString()}`;
}

export function getPriorityColor(priority?: string): string {
  switch (priority) {
    case 'critical': return 'bg-red-100 text-red-800 border-red-200';
    case 'high': return 'bg-orange-100 text-orange-800 border-orange-200';
    case 'medium': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
    case 'low': return 'bg-blue-100 text-blue-800 border-blue-200';
    default: return 'bg-gray-100 text-gray-600 border-gray-200';
  }
}

export function getScoreColor(score?: number): string {
  if (score == null) return 'text-gray-400';
  if (score >= 80) return 'text-red-600 font-bold';
  if (score >= 60) return 'text-orange-600 font-semibold';
  if (score >= 40) return 'text-yellow-600';
  if (score >= 20) return 'text-blue-600';
  return 'text-gray-400';
}

export function getStatusColor(status?: string): string {
  switch (status) {
    case 'new': return 'bg-green-100 text-green-800';
    case 'updated': return 'bg-blue-100 text-blue-800';
    case 'active': return 'bg-indigo-100 text-indigo-800';
    case 'under_review': return 'bg-purple-100 text-purple-800';
    case 'closed': return 'bg-gray-100 text-gray-600';
    case 'expired': return 'bg-red-100 text-red-600';
    default: return 'bg-gray-100 text-gray-500';
  }
}
