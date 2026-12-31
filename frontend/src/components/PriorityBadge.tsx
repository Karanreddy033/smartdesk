import type { Priority } from '../types/api';
import { PRIORITY_STYLES } from './priorityStyles';

export function PriorityBadge({ priority }: { priority: Priority }) {
  const { icon: Icon, badge } = PRIORITY_STYLES[priority];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md py-0.5 pr-2 pl-1.5 text-[0.8125rem] font-semibold ${badge}`}
    >
      <Icon aria-hidden className="size-3.5" strokeWidth={2.5} />
      {priority}
    </span>
  );
}
