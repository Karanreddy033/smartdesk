import { Download, LoaderCircle, Upload } from 'lucide-react';
import { useRef, useState, type ChangeEvent, type DragEvent } from 'react';
import { UPLOAD_HINT } from '../services/files';
import { Button } from './Button';

interface UploadPanelProps {
  uploadingFilename: string | null;
  disabled: boolean;
  onUpload: (file: File) => void;
  onDownloadSample: () => void;
  onError: (message: string) => void;
}

/** Choose or drop a CSV file, or download the sample. */
export function UploadPanel({
  uploadingFilename,
  disabled,
  onUpload,
  onDownloadSample,
  onError,
}: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (file) onUpload(file);
    event.target.value = ''; // lets the same file be chosen again after fixing it
  }

  function handleDragOver(event: DragEvent) {
    event.preventDefault(); // without this the browser would open the file
    setIsDragging(!disabled);
  }

  function handleDragLeave(event: DragEvent<HTMLElement>) {
    // Moving onto a child element also fires "leave", so check where it went.
    if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setIsDragging(false);
  }

  function handleDrop(event: DragEvent) {
    event.preventDefault();
    setIsDragging(false);
    if (disabled) return;
    const { files } = event.dataTransfer;
    if (files.length > 1) onError('Upload one CSV file at a time.');
    else if (files[0]) onUpload(files[0]);
  }

  return (
    <section
      aria-label="Upload tickets"
      aria-busy={uploadingFilename !== null}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      className={`rounded-xl border-2 border-dashed px-5 py-6 text-center transition-colors ${
        isDragging ? 'border-accent bg-accent-soft' : 'border-line bg-canvas'
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".csv,text/csv"
        aria-label="CSV file"
        className="hidden"
        onChange={handleChange}
      />
      {uploadingFilename === null ? (
        <>
          <p className="font-semibold">Drop a CSV file here, or choose one</p>
          <p className="mt-0.5 text-sm text-ink-muted">{UPLOAD_HINT}</p>
        </>
      ) : (
        <div role="status">
          <p className="flex items-center justify-center gap-2 font-semibold">
            <LoaderCircle aria-hidden className="size-4 shrink-0 animate-spin text-accent" />
            <span className="truncate">Processing {uploadingFilename}</span>
          </p>
          <p className="mt-0.5 text-sm text-ink-muted">Checking rows and assigning priorities</p>
        </div>
      )}
      <div className="mt-4 flex flex-wrap justify-center gap-2">
        <Button
          variant="primary"
          icon={Upload}
          disabled={disabled}
          onClick={() => inputRef.current?.click()}
        >
          Upload CSV
        </Button>
        <Button icon={Download} onClick={onDownloadSample}>
          Download sample CSV
        </Button>
      </div>
    </section>
  );
}
