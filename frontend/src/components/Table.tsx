import type { ReactNode } from 'react';

export interface Column {
  label: string;
  numeric?: boolean;
  /** Keep the label for screen readers only. */
  hidden?: boolean;
}

interface TableProps {
  caption: string;
  columns: Column[];
  children: ReactNode;
}

const CELL_PADDING = 'px-1.5 first:pl-4 last:pr-4 sm:px-3 sm:first:pl-5 sm:last:pr-5';
const NUMERIC = 'text-right sm:pr-8';

/** Table shell shared by every list. It scrolls sideways when the screen is narrow. */
export function Table({ caption, columns, children }: TableProps) {
  // "relative" keeps the visually hidden text inside the scrolling area. Without
  // it, that text would stretch the whole page sideways on small screens.
  return (
    <div className="relative overflow-x-auto" tabIndex={0} role="group" aria-label={caption}>
      <table className="w-full border-collapse text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-y border-line bg-canvas/70 text-ink-muted">
            {columns.map(({ label, numeric, hidden }) => (
              <th
                key={label}
                scope="col"
                className={`py-2.5 align-bottom font-semibold sm:whitespace-nowrap ${CELL_PADDING} ${numeric ? NUMERIC : ''}`}
              >
                {hidden ? <span className="sr-only">{label}</span> : label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">{children}</tbody>
      </table>
    </div>
  );
}

interface CellProps {
  children: ReactNode;
  numeric?: boolean;
  className?: string;
}

export function Cell({ children, numeric = false, className = '' }: CellProps) {
  return (
    <td
      className={`py-3 ${CELL_PADDING} ${numeric ? `${NUMERIC} tabular-nums` : ''} ${className}`}
    >
      {children}
    </td>
  );
}
