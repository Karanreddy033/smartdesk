import { usePagination } from '../hooks/usePagination';
import type { ImportListItem } from '../types/api';
import { formatCount, formatDateTime } from '../utils/format';
import { Button } from './Button';
import { Card } from './Card';
import { Pagination } from './Pagination';
import { Cell, Table, type Column } from './Table';

const PAGE_SIZE = 10;
const COLUMNS: Column[] = [
  { label: 'File' },
  { label: 'Imported' },
  { label: 'Valid Tickets', numeric: true },
  { label: 'Open', numeric: true },
  { label: 'Closed', numeric: true },
  { label: 'Rejected Rows', numeric: true },
  { label: 'Results', hidden: true },
];

interface ImportHistoryProps {
  imports: ImportListItem[];
  currentImportId: number;
  openingImportId: number | null;
  disabled: boolean;
  onOpen: (importId: number) => void;
}

/** Previous imports, newest first, any of which can be shown again. */
export function ImportHistory({
  imports,
  currentImportId,
  openingImportId,
  disabled,
  onOpen,
}: ImportHistoryProps) {
  const pagination = usePagination(imports, PAGE_SIZE);

  return (
    <Card title="Import history" description="Open an earlier import to see its results again">
      <Table caption="Previous imports" columns={COLUMNS}>
        {pagination.pageItems.map(({ import_id, filename, imported_at, summary }) => (
          <tr
            key={import_id}
            aria-current={import_id === currentImportId || undefined}
            className="aria-[current]:bg-accent-soft/60"
          >
            <Cell className="max-w-64 truncate font-semibold">
              <span title={filename}>{filename}</span>
            </Cell>
            <Cell className="whitespace-nowrap">
              <time dateTime={imported_at}>{formatDateTime(imported_at)}</time>
            </Cell>
            <Cell numeric>{formatCount(summary.total_valid_tickets)}</Cell>
            <Cell numeric>{formatCount(summary.open_tickets)}</Cell>
            <Cell numeric>{formatCount(summary.closed_tickets)}</Cell>
            <Cell numeric>{formatCount(summary.rejected_rows)}</Cell>
            <Cell className="w-40 text-right">
              {import_id === currentImportId ? (
                <span className="inline-flex min-h-9 items-center px-3.5 font-medium text-ink-muted">
                  Shown above
                </span>
              ) : (
                <Button
                  variant="quiet"
                  loading={import_id === openingImportId}
                  disabled={disabled}
                  aria-label={`View results of ${filename}, imported ${formatDateTime(imported_at)}`}
                  onClick={() => onOpen(import_id)}
                >
                  View results
                </Button>
              )}
            </Cell>
          </tr>
        ))}
      </Table>
      <Pagination pagination={pagination} itemName="imports" />
    </Card>
  );
}
