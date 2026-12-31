import { ChevronsDown, ChevronsUp, Equal, type LucideIcon } from 'lucide-react';
import type { Priority } from '../types/api';

interface PriorityStyle {
  icon: LucideIcon;
  /** Solid for High so that it stands out; tinted for the others. */
  badge: string;
  /** Icon on a tinted tile. */
  tile: string;
  bar: string;
  rule: string;
}

export const PRIORITIES: Priority[] = ['High', 'Medium', 'Low'];

/** How each priority looks and what it means, defined once for the whole app. */
export const PRIORITY_STYLES: Record<Priority, PriorityStyle> = {
  High: {
    icon: ChevronsUp,
    badge: 'bg-high text-white',
    tile: 'bg-high-soft text-high-ink',
    bar: 'bg-high',
    rule: 'High severity, or pending for 48 hours or more',
  },
  Medium: {
    icon: Equal,
    badge: 'bg-medium-soft text-medium-ink',
    tile: 'bg-medium-soft text-medium-ink',
    bar: 'bg-medium',
    rule: 'Pending for 24 hours or more, but less than 48',
  },
  Low: {
    icon: ChevronsDown,
    badge: 'bg-low-soft text-low-ink',
    tile: 'bg-low-soft text-low-ink',
    bar: 'bg-low',
    rule: 'Pending for less than 24 hours',
  },
};
