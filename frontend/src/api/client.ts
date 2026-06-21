const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = sessionStorage.getItem("mehmets_token");
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_URL}${path}`, { ...init, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) sessionStorage.removeItem("mehmets_token");
    throw new ApiError(response.status, payload.message || payload.detail || "İstek başarısız");
  }
  return payload as T;
}

export function setToken(token: string): void {
  sessionStorage.setItem("mehmets_token", token);
}

export function clearToken(): void {
  sessionStorage.removeItem("mehmets_token");
}

export function hasToken(): boolean {
  return Boolean(sessionStorage.getItem("mehmets_token"));
}

