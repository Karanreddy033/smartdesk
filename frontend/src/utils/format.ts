const countFormat = new Intl.NumberFormat('en');
// Enough digits that 47.996 is never shown as 48 beside a Medium badge.
const hoursFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 10 });
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' });

export function formatCount(value: number): string {
  return countFormat.format(value);
}

export function formatHours(value: number): string {
  return value < 1e15 ? hoursFormat.format(value) : value.toExponential(2);
}

export function formatDateTime(isoDate: string): string {
  return dateFormat.format(new Date(isoDate));
}

/** "1 ticket", "2 tickets" */
export function countOf(count: number, singular: string, plural = `${singular}s`): string {
  return `${formatCount(count)} ${count === 1 ? singular : plural}`;
}
