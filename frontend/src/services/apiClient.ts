const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');

// Developers can start the backend; visitors to the website can only wait for it.
export const SERVER_UNAVAILABLE_MESSAGE = import.meta.env.DEV
  ? 'The SmartDesk server is not responding. Check that the backend is running, then try again.'
  : 'SmartDesk cannot reach its server right now. It may be starting up, so wait a minute and try again.';

/** A failed request, with a message that can be shown to the user. */
export class ApiError extends Error {
  readonly code: string;

  constructor(message: string, code: string) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
  }
}

/** Send a request to the API and throw an `ApiError` unless it succeeds. */
export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new ApiError(SERVER_UNAVAILABLE_MESSAGE, 'server_unavailable');
  }
  if (!response.ok) throw await readError(response);
  return response;
}

export async function apiJson<Body>(path: string, init?: RequestInit): Promise<Body> {
  const response = await apiFetch(path, init);
  try {
    return (await response.json()) as Body;
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new ApiError(SERVER_UNAVAILABLE_MESSAGE, 'server_unavailable');
  }
}

async function readError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null);
  const error = (body as { error?: { code?: unknown; message?: unknown } } | null)?.error;
  if (typeof error?.message === 'string' && typeof error.code === 'string') {
    return new ApiError(error.message, error.code);
  }
  // The API always explains its errors as JSON. Anything else came from the proxy
  // in front of it, which means that the API itself could not be reached.
  return new ApiError(SERVER_UNAVAILABLE_MESSAGE, 'server_unavailable');
}
