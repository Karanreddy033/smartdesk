import { CircleCheck, FileSpreadsheet, Inbox, type LucideIcon } from 'lucide-react';
import type { ImportSummary } from '../types/api';
import { formatCount } from '../utils/format';
import { PRIORITY_STYLES } from './priorityStyles';

const NEUTRAL_TILE = 'bg-accent-soft text-accent';

const CARDS: { key: keyof ImportSummary; label: string; icon: LucideIcon; tile: string }[] = [
  { key: 'total_valid_tickets', label: 'Total Valid Tickets', icon: FileSpreadsheet, tile: NEUTRAL_TILE },
  { key: 'open_tickets', label: 'Open Tickets', icon: Inbox, tile: NEUTRAL_TILE },
  { key: 'closed_tickets', label: 'Closed Tickets', icon: CircleCheck, tile: NEUTRAL_TILE },
  { key: 'high_priority_tickets', label: 'High Priority Tickets', ...PRIORITY_STYLES.High },
  { key: 'medium_priority_tickets', label: 'Medium Priority Tickets', ...PRIORITY_STYLES.Medium },
  { key: 'low_priority_tickets', label: 'Low Priority Tickets', ...PRIORITY_STYLES.Low },
];

export function SummaryCards({ summary }: { summary: ImportSummary }) {
  return (
    <dl className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3 xl:grid-cols-6">
      {CARDS.map(({ key, label, icon: Icon, tile }) => (
        <div
          key={key}
          className="flex flex-col justify-between gap-3 rounded-xl border border-line bg-white p-4 shadow-card"
        >
          <dt className="flex items-start justify-between gap-2 text-sm font-medium text-ink-muted">
            {label}
            <span className={`rounded-lg p-1.5 ${tile}`}>
              <Icon aria-hidden className="size-4" />
            </span>
          </dt>
          <dd className="text-3xl leading-none font-semibold tracking-tight">
            {formatCount(summary[key])}
          </dd>
        </div>
      ))}
    </dl>
  );
}
