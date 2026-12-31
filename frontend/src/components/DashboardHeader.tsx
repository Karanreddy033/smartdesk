import { UploadPanel } from './UploadPanel';

interface DashboardHeaderProps {
  uploadingFilename: string | null;
  disabled: boolean;
  onUpload: (file: File) => void;
  onDownloadSample: () => void;
  onError: (message: string) => void;
}

export function DashboardHeader(props: DashboardHeaderProps) {
  return (
    <header className="border-b border-line bg-white">
      <div className="mx-auto grid max-w-7xl items-center gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[1fr_minmax(26rem,34rem)] lg:gap-12 lg:px-8">
        <div>
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="" className="size-11" />
            <div>
              <h1 className="text-2xl leading-tight font-bold tracking-tight">SmartDesk</h1>
              <p className="text-sm font-medium text-ink-muted">
                Customer Support Ticket Prioritization
              </p>
            </div>
          </div>
          <p className="mt-4 max-w-xl leading-relaxed text-ink-muted">
            Upload a CSV of support tickets to see which ones need attention first. SmartDesk checks
            every row, gives each open ticket a priority, and lists the longest waits at the top.
          </p>
        </div>
        <UploadPanel {...props} />
      </div>
    </header>
  );
}
