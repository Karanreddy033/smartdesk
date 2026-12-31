import { Download } from 'lucide-react';
import type { Ref } from 'react';
import type { ImportResult } from '../types/api';
import { formatDateTime } from '../utils/format';
import { Button } from './Button';
import { Card } from './Card';
import { PriorityDistribution } from './PriorityDistribution';
import { PriorityRules } from './PriorityRules';
import { SummaryCards } from './SummaryCards';
import { TicketTable } from './TicketTable';
import { ValidationReport } from './ValidationReport';

interface ImportResultsProps {
  result: ImportResult;
  headingRef: Ref<HTMLHeadingElement>;
  isExporting: boolean;
  disabled: boolean;
  onExport: () => void;
}

/** Everything known about the import that is currently open. */
export function ImportResults({
  result,
  headingRef,
  isExporting,
  disabled,
  onExport,
}: ImportResultsProps) {
  const hasOpenTickets = result.summary.open_tickets > 0;

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <h2
            ref={headingRef}
            tabIndex={-1}
            className="scroll-mt-6 text-xl font-semibold tracking-tight wrap-anywhere outline-none"
          >
            {result.filename}
          </h2>
          <p className="mt-0.5 text-sm text-ink-muted">
            Imported <time dateTime={result.imported_at}>{formatDateTime(result.imported_at)}</time>
          </p>
        </div>
        {hasOpenTickets && (
          <Button icon={Download} loading={isExporting} disabled={disabled} onClick={onExport}>
            Export prioritized CSV
          </Button>
        )}
      </div>

      <SummaryCards summary={result.summary} />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <TicketTable tickets={result.tickets} />
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-1">
          <PriorityDistribution summary={result.summary} />
          <Card title="How priority is assigned">
            <div className="px-5 pb-5">
              <PriorityRules />
              <p className="mt-4 border-t border-line pt-3 text-sm text-ink-muted">
                Closed tickets are counted but never prioritized.
              </p>
            </div>
          </Card>
        </div>
      </div>

      <ValidationReport rejectedRows={result.validation_errors} />
    </>
  );
}
