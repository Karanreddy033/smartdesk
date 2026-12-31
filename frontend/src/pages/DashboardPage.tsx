import { RefreshCw, ServerCrash } from 'lucide-react';
import { useEffect, useRef } from 'react';
import { Button } from '../components/Button';
import { DashboardHeader } from '../components/DashboardHeader';
import { DemoNotice } from '../components/DemoNotice';
import { EmptyState } from '../components/EmptyState';
import { ImportHistory } from '../components/ImportHistory';
import { ImportResults } from '../components/ImportResults';
import { LoadingImports } from '../components/LoadingImports';
import { Notifications } from '../components/Notifications';
import { Welcome } from '../components/Welcome';
import { useImports } from '../hooks/useImports';
import { useNotifications } from '../hooks/useNotifications';
import { SAMPLE_FILENAME, saveSampleCsv } from '../services/files';

export function DashboardPage() {
  const { notifications, notify, dismiss } = useNotifications();
  const { loadState, history, current, activity, upload, open, exportCsv, reload } =
    useImports(notify);

  const resultsHeading = useRef<HTMLHeadingElement>(null);
  const shouldShowResults = useRef(false);
  const currentImportId = current?.import_id ?? null;

  // After an upload or a history click, bring the new results into view. The first
  // page load is left alone so that it does not move the user's focus.
  useEffect(() => {
    if (!shouldShowResults.current) return;
    shouldShowResults.current = false;
    resultsHeading.current?.focus({ preventScroll: true });
    resultsHeading.current?.scrollIntoView();
  }, [currentImportId]);

  async function showResultsOf(action: Promise<boolean>) {
    shouldShowResults.current = true;
    if (!(await action)) shouldShowResults.current = false;
  }

  function downloadSample() {
    saveSampleCsv();
    notify('success', `Downloaded ${SAMPLE_FILENAME}.`);
  }

  // Uploading waits for the history, so that the list on screen is never partial.
  const isBusy = activity !== null || loadState.status !== 'ready';

  return (
    <>
      {import.meta.env.PROD && <DemoNotice />}
      <DashboardHeader
        uploadingFilename={activity?.kind === 'uploading' ? activity.filename : null}
        disabled={isBusy}
        onUpload={(file) => void showResultsOf(upload(file))}
        onDownloadSample={downloadSample}
        onError={(message) => notify('error', message)}
      />

      <main className="mx-auto grid max-w-7xl gap-6 px-4 py-8 sm:px-6 lg:px-8">
        {loadState.status === 'loading' && <LoadingImports />}

        {loadState.status === 'failed' && (
          <div role="alert" className="rounded-xl border border-line bg-white shadow-card">
            <EmptyState
              icon={ServerCrash}
              title="Your imports could not be loaded"
              action={
                <Button icon={RefreshCw} onClick={reload}>
                  Try again
                </Button>
              }
            >
              {loadState.message}
            </EmptyState>
          </div>
        )}

        {loadState.status === 'ready' && !current && <Welcome />}

        {loadState.status === 'ready' && current && (
          <>
            <ImportResults
              key={current.import_id} // starts each import with cleared filters
              result={current}
              headingRef={resultsHeading}
              isExporting={activity?.kind === 'exporting'}
              disabled={isBusy}
              onExport={() => void exportCsv(current.import_id)}
            />
            <ImportHistory
              imports={history}
              currentImportId={current.import_id}
              openingImportId={activity?.kind === 'opening' ? activity.importId : null}
              disabled={isBusy}
              onOpen={(importId) => void showResultsOf(open(importId))}
            />
          </>
        )}
      </main>

      <Notifications notifications={notifications} onDismiss={dismiss} />
    </>
  );
}
