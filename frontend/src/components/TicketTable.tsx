import { Inbox, Search, SearchX, X } from 'lucide-react';
import { usePagination } from '../hooks/usePagination';
import { useTicketFilters } from '../hooks/useTicketFilters';
import type { Ticket } from '../types/api';
import { countOf, formatCount, formatHours } from '../utils/format';
import { Button } from './Button';
import { Card } from './Card';
import { EmptyState } from './EmptyState';
import { Pagination } from './Pagination';
import { PriorityBadge } from './PriorityBadge';
import { PRIORITIES, PRIORITY_STYLES } from './priorityStyles';
import { Cell, Table, type Column } from './Table';

const PAGE_SIZE = 25;
const COLUMNS: Column[] = [
  { label: 'Ticket ID' },
  { label: 'Severity' },
  { label: 'Pending Hours', numeric: true },
  { label: 'Status' },
  { label: 'Assigned Priority' },
];

/** Open tickets in the order they should be handled, with search and filters. */
export function TicketTable({ tickets }: { tickets: Ticket[] }) {
  const filters = useTicketFilters(tickets);
  const pagination = usePagination(filters.filteredTickets, PAGE_SIZE, filters.filterKey);

  if (tickets.length === 0) {
    return (
      <Card title="Prioritized tickets">
        <EmptyState icon={Inbox} title="No open tickets">
          Only open tickets are prioritized, and this import does not contain any.
        </EmptyState>
      </Card>
    );
  }

  return (
    <Card title="Prioritized tickets" description="Highest priority first, then longest pending">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3 px-5 pb-4">
        <label className="relative w-full sm:w-56">
          <span className="sr-only">Search by Ticket ID</span>
          <Search
            aria-hidden
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-muted"
          />
          <input
            type="text"
            value={filters.search}
            onChange={(event) => filters.setSearch(event.target.value)}
            placeholder="Search by Ticket ID"
            className="h-9 w-full rounded-lg border border-line bg-white pr-3 pl-9 text-sm placeholder:text-ink-muted"
          />
        </label>
        <div role="group" aria-label="Filter by priority" className="flex flex-wrap gap-2">
          {PRIORITIES.map((priority) => {
            const { icon: Icon } = PRIORITY_STYLES[priority];
            const isSelected = filters.priorities.includes(priority);
            return (
              <button
                key={priority}
                type="button"
                aria-pressed={isSelected}
                onClick={() => filters.togglePriority(priority)}
                className={`inline-flex h-9 items-center gap-1.5 rounded-lg border px-3 text-sm font-medium transition-colors ${
                  isSelected
                    ? 'border-accent bg-accent text-white'
                    : 'border-line bg-white hover:bg-canvas'
                }`}
              >
                <Icon aria-hidden className="size-3.5" strokeWidth={2.5} />
                {priority}
              </button>
            );
          })}
        </div>
        {filters.hasFilters && (
          <Button variant="quiet" icon={X} onClick={filters.clear}>
            Clear filters
          </Button>
        )}
        <p className="text-sm text-ink-muted sm:ml-auto" role="status">
          {filters.hasFilters
            ? `${formatCount(filters.filteredTickets.length)} of ${countOf(tickets.length, 'ticket')}`
            : countOf(tickets.length, 'ticket')}
        </p>
      </div>

      {filters.filteredTickets.length === 0 ? (
        <div className="border-t border-line">
          <EmptyState icon={SearchX} title="No tickets match your filters">
            Try a different Ticket ID or priority, or clear the filters to see every open ticket.
          </EmptyState>
        </div>
      ) : (
        <>
          <Table caption="Open tickets in priority order" columns={COLUMNS}>
            {pagination.pageItems.map((ticket) => (
              <tr key={ticket.ticket_id}>
                <Cell className="max-w-64 truncate font-semibold">
                  <span title={ticket.ticket_id}>{ticket.ticket_id}</span>
                </Cell>
                <Cell>{ticket.severity}</Cell>
                <Cell numeric>{formatHours(ticket.pending_hours)}</Cell>
                <Cell>{ticket.status}</Cell>
                <Cell>
                  <PriorityBadge priority={ticket.priority} />
                </Cell>
              </tr>
            ))}
          </Table>
          <Pagination pagination={pagination} itemName="tickets" />
        </>
      )}
    </Card>
  );
}
