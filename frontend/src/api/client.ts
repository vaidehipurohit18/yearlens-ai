import type { ApiErrorEnvelope, UploadedFile } from './types';

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;
  requestId?: string;

  constructor(status: number, code: string, message: string, details?: unknown, requestId?: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

// Strict security rule: CSRF token lives ONLY in memory (never localStorage or sessionStorage).
let inMemoryCsrfToken: string | null = null;
let onUnauthorizedHandler: (() => void) | null = null;

export function setCsrfToken(token: string | null) {
  inMemoryCsrfToken = token;
}

export function getCsrfToken(): string | null {
  return inMemoryCsrfToken;
}

export function setUnauthorizedHandler(handler: (() => void) | null) {
  onUnauthorizedHandler = handler;
}

const STATE_CHANGING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

function parseApiError(status: number, bodyText: string): ApiError {
  try {
    const parsed = JSON.parse(bodyText) as ApiErrorEnvelope;
    if (parsed?.error?.message) {
      return new ApiError(
        status,
        parsed.error.code || `HTTP_${status}`,
        parsed.error.message,
        parsed.error.details,
        parsed.error.request_id,
      );
    }
  } catch {
    // Non-JSON body fallback
  }
  return new ApiError(status, `HTTP_${status}`, `Request failed with status ${status}.`);
}

export async function apiRequest<T>(
  path: string,
  options: {
    method?: string;
    body?: unknown;
    headers?: Record<string, string>;
    skipUnauthorizedCallback?: boolean;
  } = {},
): Promise<T> {
  const method = (options.method || 'GET').toUpperCase();
  const headers: Record<string, string> = { ...(options.headers || {}) };

  let serializedBody: BodyInit | undefined;
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
    serializedBody = JSON.stringify(options.body);
  }

  if (STATE_CHANGING.has(method) && inMemoryCsrfToken) {
    headers['X-CSRF-Token'] = inMemoryCsrfToken;
  }

  let response: Response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: serializedBody,
      credentials: 'include', // Send HttpOnly session cookie on same-origin requests
    });
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Unable to reach the server. Please check your connection and try again.');
  }

  const text = await response.text();
  if (!response.ok) {
    const err = parseApiError(response.status, text);
    if (response.status === 401 && !options.skipUnauthorizedCallback && onUnauthorizedHandler) {
      onUnauthorizedHandler();
    }
    throw err;
  }

  if (!text) {
    return undefined as T;
  }
  return JSON.parse(text) as T;
}

export function uploadFileWithProgress(
  formData: FormData,
  onProgress: (percent: number) => void,
): Promise<UploadedFile> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/v1/uploads', true);
    xhr.withCredentials = true;
    if (inMemoryCsrfToken) {
      xhr.setRequestHeader('X-CSRF-Token', inMemoryCsrfToken);
    }

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && event.total > 0) {
        onProgress(Math.min(100, Math.round((event.loaded / event.total) * 100)));
      }
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText) as UploadedFile);
        } catch {
          reject(new ApiError(xhr.status, 'PARSE_ERROR', 'Unexpected server response format.'));
        }
      } else {
        const err = parseApiError(xhr.status, xhr.responseText || '');
        if (xhr.status === 401 && onUnauthorizedHandler) {
          onUnauthorizedHandler();
        }
        reject(err);
      }
    };

    xhr.onerror = () => {
      reject(new ApiError(0, 'NETWORK_ERROR', 'Upload failed due to a network interruption.'));
    };

    xhr.send(formData);
  });
}

export const MONTH_NAMES = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
] as const;

export const FULL_MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
] as const;

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatShortDate(iso: string | null | undefined): string {
  if (!iso) return 'Undated';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
}
