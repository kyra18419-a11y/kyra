import { cn } from '@/lib/utils';

interface StatusBadgeProps {
  status: string;
  className?: string;
}

const statusStyles: Record<string, string> = {
  // Agent statuses
  idle: 'status-idle',
  busy: 'status-busy',
  offline: 'status-offline',
  // Task statuses
  pending: 'status-pending',
  decomposing: 'bg-purple-500/10 text-purple-500 border border-purple-500/20',
  ready: 'bg-cyan-500/10 text-cyan-500 border border-cyan-500/20',
  running: 'status-running',
  in_review: 'bg-amber-500/10 text-amber-500 border border-amber-500/20',
  completed: 'status-completed',
  failed: 'status-failed',
  cancelled: 'status-cancelled',
  // Subtask statuses
  assigned: 'bg-blue-500/10 text-blue-500 border border-blue-500/20',
  blocked: 'bg-amber-500/10 text-amber-500 border border-amber-500/20',
  needs_review: 'bg-purple-500/10 text-purple-500 border border-purple-500/20',
  approved: 'bg-green-500/10 text-green-500 border border-green-500/20',
  rejected: 'bg-red-500/10 text-red-500 border border-red-500/20',
};

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const statusClass = statusStyles[status.toLowerCase()] || 'bg-muted text-muted-foreground';
  
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize',
        statusClass,
        className
      )}
    >
      {status}
    </span>
  );
}


