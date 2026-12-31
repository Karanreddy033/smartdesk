import { PriorityBadge } from './PriorityBadge';
import { PRIORITIES, PRIORITY_STYLES } from './priorityStyles';

/** Explains the rules behind the badges. */
export function PriorityRules() {
  return (
    <dl className="grid gap-3 text-sm">
      {PRIORITIES.map((priority) => (
        <div key={priority} className="grid grid-cols-[5.75rem_1fr] items-baseline">
          <dt>
            <PriorityBadge priority={priority} />
          </dt>
          <dd>{PRIORITY_STYLES[priority].rule}</dd>
        </div>
      ))}
    </dl>
  );
}
