import { ChevronLeft, ChevronRight } from 'lucide-react';
import type { PaginationState } from '../hooks/usePagination';
import { formatCount } from '../utils/format';
import { Button } from './Button';

interface PaginationProps {
  pagination: PaginationState;
  /** What is being paged through, for example "tickets". */
  itemName: string;
}

/** Page controls. Renders nothing while everything fits on one page. */
export function Pagination({ pagination, itemName }: PaginationProps) {
  const { page, pageCount, firstItem, lastItem, totalItems, setPage } = pagination;
  if (pageCount === 1) return null;

  return (
    <nav
      aria-label={`Pages of ${itemName}`}
      className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-3 text-sm"
    >
      <p className="text-ink-muted" aria-live="polite">
        {formatCount(firstItem)}–{formatCount(lastItem)} of {formatCount(totalItems)} {itemName}
      </p>
      <div className="flex items-center gap-2">
        <Button icon={ChevronLeft} disabled={page === 1} onClick={() => setPage(page - 1)}>
          Previous
        </Button>
        <span className="px-1 text-ink-muted tabular-nums">
          Page {formatCount(page)} of {formatCount(pageCount)}
        </span>
        <Button icon={ChevronRight} disabled={page === pageCount} onClick={() => setPage(page + 1)}>
          Next
        </Button>
      </div>
    </nav>
  );
}
