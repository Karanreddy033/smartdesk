import { Info } from 'lucide-react';

/** Shown on the public website, which has no accounts and shares one history. */
export function DemoNotice() {
  return (
    <p
      role="note"
      className="flex items-center justify-center gap-2 bg-accent-strong px-4 py-2 text-sm text-white"
    >
      <Info aria-hidden className="size-4 shrink-0" />
      Public demo: upload made-up ticket data only. Every visitor can see what is imported here.
    </p>
  );
}
