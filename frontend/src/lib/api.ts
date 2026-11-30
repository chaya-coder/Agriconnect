export const API = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000/api";
export const WS = (process.env.NEXT_PUBLIC_API ?? "http://localhost:8000/api").replace(/^http/, "ws");

export function token(): string {
  return typeof window === "undefined" ? "" : localStorage.getItem("ac_token") ?? "";
}

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string, public data?: any) { super(message); }
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const t = token();
  if (t) headers.Authorization = `Bearer ${t}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  let res: Response;
  try {
    res = await fetch(API + path, { method: opts.method ?? (opts.body !== undefined ? "POST" : "GET"), headers, body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check your connection and try again.");
  }
  const text = await res.text();
  let data: any = null;
  try { data = text ? JSON.parse(text) : null; } catch { /* non-JSON */ }
  if (!res.ok) {
    let msg = data?.detail ?? res.statusText;
    let code: string | undefined, extra: any;
    if (Array.isArray(msg)) msg = msg.map((m: any) => `${(m.msg ?? "").replace(/^Value error, /, "")}`).join("; ");
    else if (msg && typeof msg === "object") { code = msg.code; extra = msg; msg = msg.message ?? JSON.stringify(msg); }   // structured errors: {code, message, ...}
    throw new ApiError(res.status, String(msg), code, extra);
  }
  return data as T;
}

export const inr = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === "" ? "—" : "₹" + Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 });

export const kg = (v: number | string) => Number(v).toLocaleString("en-IN") + " kg";
export const qtl = (v: number | string) => (Number(v) / 100).toLocaleString("en-IN", { maximumFractionDigits: 2 }) + " qtl";

export function ago(iso: string) {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}
