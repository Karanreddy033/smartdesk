import { vi } from 'vitest';
import type { ImportListItem, ImportResult } from '../types/api';

type Handler = (init?: RequestInit) => Response | Promise<Response>;

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

export function errorResponse(status: number, code: string, message: string): Response {
  return jsonResponse({ error: { code, message } }, status);
}

export function toListItem(result: ImportResult): ImportListItem {
  const { import_id, filename, imported_at, summary } = result;
  return { import_id, filename, imported_at, summary };
}

/** Replace `fetch` with handlers keyed by "METHOD /path". */
export function stubApi(routes: Record<string, Handler>) {
  const fetchMock = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${String(input)}`;
    const handler = routes[key];
    if (!handler) throw new Error(`Unexpected request: ${key}`);
    return handler(init);
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}
