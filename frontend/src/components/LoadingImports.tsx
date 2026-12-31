import { LoaderCircle } from 'lucide-react';
import { useIsSlow } from '../hooks/useIsSlow';

export function LoadingImports() {
  const isSlow = useIsSlow(true);
  return (
    <div role="status" className="py-20 text-center text-ink-muted">
      <p className="flex items-center justify-center gap-2">
        <LoaderCircle aria-hidden className="size-5 animate-spin" />
        Loading your imports
      </p>
      {isSlow && (
        <p className="mx-auto mt-3 max-w-md text-sm">
          The server is waking up. It pauses when nobody is using the demo, so the first visit can
          take about a minute.
        </p>
      )}
    </div>
  );
}
