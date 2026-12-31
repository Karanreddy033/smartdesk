import { Inbox } from 'lucide-react';
import type { ImportSummary, Priority } from '../types/api';
import { formatCount } from '../utils/format';
import { Card } from './Card';
import { EmptyState } from './EmptyState';
import { PRIORITIES, PRIORITY_STYLES } from './priorityStyles';

/** One bar per priority. A full track represents every Open ticket. */
export function PriorityDistribution({ summary }: { summary: ImportSummary }) {
  const counts: Record<Priority, number> = {
    High: summary.high_priority_tickets,
    Medium: summary.medium_priority_tickets,
    Low: summary.low_priority_tickets,
  };

  return (
    <Card title="Priority distribution" description="Share of open tickets">
      {summary.open_tickets === 0 ? (
        <EmptyState icon={Inbox} title="Nothing to chart">
          This import has no open tickets.
        </EmptyState>
      ) : (
        <ul className="grid gap-4 px-5 pb-5">
          {PRIORITIES.map((priority) => {
            const share = (counts[priority] / summary.open_tickets) * 100;
            return (
              <li key={priority}>
                <div className="flex items-baseline justify-between text-sm">
                  <span className="font-medium">
                    {priority}{' '}
                    <span className="font-normal text-ink-muted">{Math.round(share)}%</span>
                  </span>
                  <span className="font-semibold tabular-nums">
                    {formatCount(counts[priority])}
                  </span>
                </div>
                <div aria-hidden className="mt-1.5 h-2.5 rounded-r bg-canvas">
                  <div
                    className={`h-full rounded-r transition-[width] duration-500 motion-reduce:transition-none ${PRIORITY_STYLES[priority].bar}`}
                    style={{ width: `${share}%`, minWidth: counts[priority] > 0 ? 4 : 0 }}
                  />
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
