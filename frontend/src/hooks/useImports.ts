import { useCallback, useEffect, useState } from 'react';
import { ApiError } from '../services/apiClient';
import { findFileProblem, saveFile } from '../services/files';
import * as api from '../services/importsApi';
import type { ImportListItem, ImportResult } from '../types/api';
import { countOf } from '../utils/format';
import type { Notify } from './useNotifications';

/** The request in progress. Only one runs at a time, so results cannot overlap. */
export type Activity =
  | { kind: 'uploading'; filename: string }
  | { kind: 'opening'; importId: number }
  | { kind: 'exporting' };

type LoadState = { status: 'loading' | 'ready' } | { status: 'failed'; message: string };

/** Loads, creates, reopens and exports imports. */
export function useImports(notify: Notify) {
  const [loadState, setLoadState] = useState<LoadState>({ status: 'loading' });
  const [history, setHistory] = useState<ImportListItem[]>([]);
  const [current, setCurrent] = useState<ImportResult | null>(null);
  const [activity, setActivity] = useState<Activity | null>(null);
  const [loadAttempt, setLoadAttempt] = useState(0);

  // On arrival, load the history and show the latest import.
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;

    async function load() {
      setLoadState({ status: 'loading' });
      try {
        const imports = await api.listImports(signal);
        const latest = imports[0];
        const result = latest ? await api.getImport(latest.import_id, signal) : null;
        if (signal.aborted) return;
        setHistory(imports);
        setCurrent(result);
        setLoadState({ status: 'ready' });
      } catch (error) {
        if (!signal.aborted) setLoadState({ status: 'failed', message: messageOf(error) });
      }
    }

    void load();
    return () => controller.abort();
  }, [loadAttempt]);

  /** Run one action, reporting failure as a notification. Resolves to whether it worked. */
  const run = useCallback(
    async (nextActivity: Activity, action: () => Promise<void>): Promise<boolean> => {
      setActivity(nextActivity);
      try {
        await action();
        return true;
      } catch (error) {
        notify('error', messageOf(error));
        return false;
      } finally {
        setActivity(null);
      }
    },
    [notify],
  );

  const upload = useCallback(
    async (file: File): Promise<boolean> => {
      const problem = findFileProblem(file);
      if (problem) {
        notify('error', problem);
        return false;
      }
      return run({ kind: 'uploading', filename: file.name }, async () => {
        const result = await api.uploadCsv(file);
        const { tickets: _, validation_errors: __, ...listItem } = result;
        setCurrent(result);
        setHistory((items) => [listItem, ...items]);
        notify('success', describeUpload(result));
      });
    },
    [notify, run],
  );

  const open = useCallback(
    (importId: number) =>
      run({ kind: 'opening', importId }, async () => setCurrent(await api.getImport(importId))),
    [run],
  );

  const exportCsv = useCallback(
    (importId: number) =>
      run({ kind: 'exporting' }, async () => {
        const { blob, filename } = await api.exportImport(importId);
        saveFile(blob, filename);
        notify('success', `Downloaded ${filename}.`);
      }),
    [notify, run],
  );

  const reload = useCallback(() => setLoadAttempt((attempt) => attempt + 1), []);

  return { loadState, history, current, activity, upload, open, exportCsv, reload };
}

function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Please try again.';
}

function describeUpload({ filename, summary }: ImportResult): string {
  const accepted = `Imported ${countOf(summary.total_valid_tickets, 'valid ticket')} from ${filename}.`;
  if (summary.rejected_rows === 0) return accepted;
  return `${accepted} ${countOf(summary.rejected_rows, 'row was', 'rows were')} rejected.`;
}
