import { CircleCheck } from 'lucide-react';
import { usePagination } from '../hooks/usePagination';
import type { RejectedRow } from '../types/api';
import { countOf, formatCount } from '../utils/format';
import { Card } from './Card';
import { EmptyState } from './EmptyState';
import { Pagination } from './Pagination';
import { Cell, Table, type Column } from './Table';

const PAGE_SIZE = 10;
const COLUMNS: Column[] = [
  { label: 'CSV Row', numeric: true },
  { label: 'Ticket ID' },
  { label: 'Reason for rejection' },
];

/** Lists the rows that were not imported and why. */
export function ValidationReport({ rejectedRows }: { rejectedRows: RejectedRow[] }) {
  const pagination = usePagination(rejectedRows, PAGE_SIZE);

  if (rejectedRows.length === 0) {
    return (
      <Card title="Validation report">
        <EmptyState icon={CircleCheck} title="0 rejected rows">
          Every row in this file passed validation.
        </EmptyState>
      </Card>
    );
  }

  return (
    <Card
      title="Validation report"
      description={`${countOf(rejectedRows.length, 'rejected row')}. Rejected rows are not counted in the totals. Row numbers match your spreadsheet, with the header as row 1.`}
    >
      <Table caption="Rejected rows" columns={COLUMNS}>
        {pagination.pageItems.map((row) => (
          <tr key={row.row_number}>
            <Cell numeric className="sm:w-24">
              {formatCount(row.row_number)}
            </Cell>
            <Cell className="max-w-48 truncate font-semibold whitespace-nowrap">
              {row.ticket_id === null ? (
                <span className="font-normal text-ink-muted">Not provided</span>
              ) : (
                <span title={row.ticket_id}>{row.ticket_id}</span>
              )}
            </Cell>
            <Cell className="min-w-44">{row.message}</Cell>
          </tr>
        ))}
      </Table>
      <Pagination pagination={pagination} itemName="rejected rows" />
    </Card>
  );
}
