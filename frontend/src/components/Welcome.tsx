import { PriorityRules } from './PriorityRules';

/** Shown until the first file has been imported. */
export function Welcome() {
  return (
    <section
      aria-labelledby="welcome-title"
      className="grid gap-10 rounded-xl border border-line bg-white p-6 shadow-card sm:p-8 lg:grid-cols-2 lg:gap-16"
    >
      <div>
        <h2 id="welcome-title" className="text-xl font-semibold tracking-tight">
          No tickets imported yet
        </h2>
        <p className="mt-2 leading-relaxed text-ink-muted">
          Upload a CSV file to get started. To see how it works first, download the sample file and
          upload it.
        </p>
        <h3 className="mt-6 text-sm font-semibold">Columns your file needs</h3>
        <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-6 gap-y-2 text-sm">
          <dt className="font-medium">Ticket ID</dt>
          <dd className="text-ink-muted">Unique within the file</dd>
          <dt className="font-medium">Severity</dt>
          <dd className="text-ink-muted">Low, Medium or High</dd>
          <dt className="font-medium">Pending hours</dt>
          <dd className="text-ink-muted">Zero or more; decimals are fine</dd>
          <dt className="font-medium">Status</dt>
          <dd className="text-ink-muted">Open or Closed</dd>
        </dl>
      </div>
      <div>
        <h3 className="font-semibold">How priority is assigned</h3>
        <p className="mt-1 mb-5 text-sm text-ink-muted">
          Open tickets get the first priority that fits. Closed tickets are counted but not
          prioritized.
        </p>
        <PriorityRules />
      </div>
    </section>
  );
}
