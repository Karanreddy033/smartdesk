import type { ImportListItem, ImportResult } from '../types/api';
import { ApiError, SERVER_UNAVAILABLE_MESSAGE, apiFetch, apiJson } from './apiClient';

export function listImports(signal?: AbortSignal): Promise<ImportListItem[]> {
  return apiJson('/api/imports', { signal });
}

export function getImport(importId: number, signal?: AbortSignal): Promise<ImportResult> {
  return apiJson(`/api/imports/${importId}`, { signal });
}

export function uploadCsv(file: File): Promise<ImportResult> {
  const body = new FormData();
  body.append('file', file);
  return apiJson('/api/imports', { method: 'POST', body });
}

export async function exportImport(importId: number): Promise<{ blob: Blob; filename: string }> {
  const response = await apiFetch(`/api/imports/${importId}/export`);
  if (response.headers.get('Content-Type')?.split(';')[0]?.trim().toLowerCase() !== 'text/csv') {
    throw new ApiError(SERVER_UNAVAILABLE_MESSAGE, 'server_unavailable');
  }
  const disposition = response.headers.get('Content-Disposition') ?? '';
  return {
    blob: await response.blob(),
    filename: /filename="([^"]+)"/.exec(disposition)?.[1] ?? 'prioritized-tickets.csv',
  };
}
