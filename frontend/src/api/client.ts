/** HTTP-клієнт API: додає токен, оновлює його після 401 і повертає помилки в єдиному форматі. */
const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

type Tokens = { access_token: string; refresh_token: string };
const KEY = "learnhub.tokens";

export function getTokens(): Tokens | null {
  const raw = localStorage.getItem(KEY);
  return raw ? (JSON.parse(raw) as Tokens) : null;
}
export function setTokens(t: Tokens | null) {
  if (t) localStorage.setItem(KEY, JSON.stringify(t));
  else localStorage.removeItem(KEY);
}

async function refresh(): Promise<boolean> {
  const t = getTokens();
  if (!t) return false;
  const r = await fetch(`${BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: t.refresh_token }),
  });
  if (!r.ok) {
    setTokens(null);
    return false;
  }
  setTokens(await r.json());
  return true;
}

export async function api<T = unknown>(
  path: string,
  options: { method?: string; body?: unknown; headers?: Record<string, string>; raw?: boolean } = {},
  retried = false,
): Promise<T> {
  const t = getTokens();
  const headers: Record<string, string> = { ...(options.headers || {}) };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (t) headers["Authorization"] = `Bearer ${t.access_token}`;
  const r = await fetch(`${BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  if (r.status === 401 && !retried && t && (await refresh())) return api<T>(path, options, true);
  if (!r.ok) {
    let code = "ERROR";
    let message = `Помилка ${r.status}`;
    try {
      const data = await r.json();
      code = data.error || code;
      message = data.message || message;
    } catch {
      /* відповідь без тіла */
    }
    if (r.status === 401) setTokens(null);
    throw new ApiError(r.status, code, message);
  }
  if (options.raw) return r as unknown as T;
  if (r.status === 204) return undefined as T;
  return (await r.json()) as T;
}

/** Завантаження файлу напряму в сховище за підписаним посиланням. */
export async function uploadFile(url: string, file: File) {
  const r = await fetch(url, { method: "PUT", body: file, headers: { "Content-Type": file.type || "application/octet-stream" } });
  if (!r.ok) throw new ApiError(r.status, "UPLOAD_FAILED", "Не вдалося завантажити файл");
}

export function newIdempotencyKey(): string {
  return (crypto as Crypto & { randomUUID?: () => string }).randomUUID?.() ?? `${Date.now()}-${Math.random()}`;
}
