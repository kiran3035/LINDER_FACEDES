import { cn } from '@/lib/utils';

interface ScoreBadgeProps {
  score?: number | null;
  size?: 'sm' | 'md' | 'lg';
}

export default function ScoreBadge({ score, size = 'md' }: ScoreBadgeProps) {
  if (score == null) {
    return (
      <div className={cn(
        'inline-flex items-center justify-center rounded-full bg-gray-100 text-gray-400 font-medium',
        size === 'sm' ? 'w-8 h-8 text-xs' : size === 'lg' ? 'w-16 h-16 text-2xl' : 'w-12 h-12 text-base'
      )}>
        —
      </div>
    );
  }

  const getColors = () => {
    if (score >= 80) return 'bg-red-100 text-red-700 ring-2 ring-red-300';
    if (score >= 60) return 'bg-orange-100 text-orange-700 ring-2 ring-orange-200';
    if (score >= 40) return 'bg-yellow-100 text-yellow-700 ring-1 ring-yellow-200';
    if (score >= 20) return 'bg-blue-100 text-blue-700';
    return 'bg-gray-100 text-gray-500';
  };

  return (
    <div className={cn(
      'inline-flex items-center justify-center rounded-full font-bold',
      getColors(),
      size === 'sm' ? 'w-8 h-8 text-xs' : size === 'lg' ? 'w-16 h-16 text-2xl' : 'w-12 h-12 text-base'
    )}>
      {Math.round(score)}
    </div>
  );
}
