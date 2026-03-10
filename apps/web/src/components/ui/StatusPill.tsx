import { cn, getStatusColor } from '@/lib/utils';

interface StatusPillProps {
  status?: string;
  className?: string;
}

export default function StatusPill({ status, className }: StatusPillProps) {
  if (!status) return null;
  return (
    <span className={cn(
      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize',
      getStatusColor(status),
      className
    )}>
      {status.replace('_', ' ')}
    </span>
  );
}
