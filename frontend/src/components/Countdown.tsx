"use client";
import { useEffect, useState } from "react";

export function useRemaining(to?: string | null) {
  const [s, setS] = useState(() => (to ? Math.max(0, Math.floor((new Date(to).getTime() - Date.now()) / 1000)) : 0));
  useEffect(() => {
    if (!to) return;
    const tick = () => setS(Math.max(0, Math.floor((new Date(to).getTime() - Date.now()) / 1000)));
    tick(); const id = setInterval(tick, 1000); return () => clearInterval(id);
  }, [to]);
  return s;
}
export function fmtDur(s: number) {
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  if (d) return `${d}d ${h}h`; if (h) return `${h}h ${String(m).padStart(2, "0")}m`; return `${m}:${String(x).padStart(2, "0")}`;
}
export function Countdown({ to }: { to: string }) { return <span className="tabular-nums">{fmtDur(useRemaining(to))}</span>; }
