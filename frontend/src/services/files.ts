// The project's sample file is bundled into the page, so the download always
// matches the documented sample and works even while the backend is offline.
import sampleCsv from '../../../sample_data/sample_tickets.csv?raw';

const MAX_UPLOAD_SIZE_MB = Number(import.meta.env.VITE_MAX_UPLOAD_SIZE_MB) || 5;

export const UPLOAD_HINT = `CSV file, up to ${MAX_UPLOAD_SIZE_MB} MB`;
export const SAMPLE_FILENAME = 'sample_tickets.csv';

/**
 * Catch obvious mistakes before uploading. The backend repeats these checks and
 * has the final say; this only saves the user a round trip.
 */
export function findFileProblem(file: File): string | null {
  if (!file.name.toLowerCase().endsWith('.csv')) {
    return `"${file.name}" is not a CSV file. Choose a file ending in .csv.`;
  }
  if (file.size > MAX_UPLOAD_SIZE_MB * 1024 * 1024) {
    return `"${file.name}" is larger than the ${MAX_UPLOAD_SIZE_MB} MB upload limit.`;
  }
  return null;
}

/** Save data to the user's computer under the given name. */
export function saveFile(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  // Give the browser time to start reading the file before releasing it.
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function saveSampleCsv(): void {
  saveFile(new Blob([sampleCsv], { type: 'text/csv' }), SAMPLE_FILENAME);
}
