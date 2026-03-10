import { cn, getPriorityColor } from '@/lib/utils';

interface BadgeProps {
  label: string;
  variant?: 'priority' | 'default' | 'outline';
  color?: string;
  className?: string;
}

export default function Badge({ label, variant = 'default', color, className }: BadgeProps) {
  const colorClass = variant === 'priority' ? getPriorityColor(label) : (color || 'bg-gray-100 text-gray-700');
  return (
    <span className={cn(
      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border capitalize',
      colorClass,
      className
    )}>
      {label.replace('_', ' ')}
    </span>
  );
}
