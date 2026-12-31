import { describe, expect, it, vi } from 'vitest';
import { errorResponse, jsonResponse, stubApi } from '../test/fakeApi';
import { SERVER_UNAVAILABLE_MESSAGE, apiJson } from './apiClient';
import { exportImport } from './importsApi';

it('does not download an HTML fallback as a successful CSV export', async () => {
  stubApi({ 'GET /api/imports/1/export': () => new Response('<!doctype html>') });
  await expect(exportImport(1)).rejects.toThrow(SERVER_UNAVAILABLE_MESSAGE);
});

describe('apiJson', () => {
  it('returns the response body', async () => {
    stubApi({ 'GET /api/imports': () => jsonResponse([1, 2]) });

    await expect(apiJson('/api/imports')).resolves.toEqual([1, 2]);
  });

  it('uses the message and code sent by the API', async () => {
    stubApi({
      'GET /api/imports': () => errorResponse(422, 'missing_columns', 'Missing required column: Status.'),
    });

    await expect(apiJson('/api/imports')).rejects.toMatchObject({
      message: 'Missing required column: Status.',
      code: 'missing_columns',
    });
  });

  it.each([
    ['the network fails', () => Promise.reject(new TypeError('Failed to fetch'))],
    ['the proxy cannot reach the backend', () => new Response('', { status: 500 })],
    ['something else answers with a page', () => new Response('<!doctype html>')],
  ])('explains that the server is unavailable when %s', async (_, handler) => {
    stubApi({ 'GET /api/imports': handler });

    await expect(apiJson('/api/imports')).rejects.toThrow(SERVER_UNAVAILABLE_MESSAGE);
  });

  it('sends requests to VITE_API_BASE_URL when it is set', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.com/');
    vi.resetModules();
    const { apiJson: remoteApiJson } = await import('./apiClient');
    const fetchMock = stubApi({
      'GET https://api.example.com/api/imports': () => jsonResponse([]),
    });

    await remoteApiJson('/api/imports');

    expect(fetchMock).toHaveBeenCalledOnce();
  });

  it('does not report a cancelled request as an outage', async () => {
    const controller = new AbortController();
    controller.abort();
    vi.stubGlobal('fetch', () => Promise.reject(controller.signal.reason));

    await expect(apiJson('/api/imports', { signal: controller.signal })).rejects.toMatchObject({
      name: 'AbortError',
    });
  });
});
