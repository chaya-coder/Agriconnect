"use client";
import { forwardRef, useEffect, useState, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { Loader2, Inbox, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { useI18n } from "@/lib/i18n";

export const cx = (...a: (string | false | null | undefined)[]) => a.filter(Boolean).join(" ");

/* ---------- Button ---------- */
type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "amber" | "ghost" | "danger" | "soft"; size?: "md" | "lg" | "sm"; loading?: boolean; icon?: ReactNode };
export const Button = forwardRef<HTMLButtonElement, BtnProps>(function Button({ variant = "primary", size = "md", loading, icon, className, children, disabled, ...p }, ref) {
  const v = {
    primary: "bg-forest-700 text-white hover:bg-forest-800 active:bg-forest-900 shadow-soft",
    amber: "bg-amber-500 text-forest-950 hover:bg-amber-600 hover:text-white shadow-soft",
    soft: "bg-forest-50 text-forest-800 hover:bg-forest-100 border border-forest-200",
    ghost: "bg-transparent text-ink hover:bg-paper-2 border border-line",
    danger: "bg-danger-600 text-white hover:bg-danger-700",
  }[variant];
  const s = { sm: "min-h-9 px-3 text-sm", md: "min-h-11 px-4 text-[15px]", lg: "min-h-14 px-6 text-lg" }[size];
  return (
    <button ref={ref} disabled={disabled || loading} className={cx("inline-flex items-center justify-center gap-2 rounded-[12px] font-semibold transition active:scale-[.98] disabled:opacity-50 disabled:pointer-events-none", v, s, className)} {...p}>
      {loading ? <Loader2 className="size-4 animate-spin" aria-hidden /> : icon}
      {children}
    </button>
  );
});

/* ---------- Card ---------- */
export function Card({ children, className, tone = "plain", ...p }: { children: ReactNode; className?: string; tone?: "plain" | "green" | "amber" | "flat" } & React.HTMLAttributes<HTMLDivElement>) {
  const t = { plain: "bg-card border border-line shadow-soft", flat: "bg-paper-2/60 border border-line", green: "bg-forest-900 text-white border border-forest-800 shadow-lift", amber: "bg-amber-50 border border-amber-500/30" }[tone];
  return <div className={cx("rounded-[20px] p-5 sm:p-6", t, className)} {...p}>{children}</div>;
}

export function PageTitle({ title, sub, action }: { title: string; sub?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3 mb-6">
      <div>
        <h1 className="text-3xl sm:text-4xl font-semibold text-forest-900 leading-tight">{title}</h1>
        {sub && <p className="mt-1 text-ink-2 max-w-2xl">{sub}</p>}
      </div>
      {action}
    </div>
  );
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return <p className="text-xs font-bold uppercase tracking-[0.14em] text-amber-700">{children}</p>;
}

/* ---------- Badges (always icon/text, never colour alone) ---------- */
const tones = {
  green: "bg-forest-100 text-forest-800", amber: "bg-amber-100 text-amber-700", red: "bg-danger-100 text-danger-700",
  blue: "bg-info-100 text-info-700", grey: "bg-paper-2 text-ink-2 border border-line",
};
export function Badge({ tone = "grey", children, dot }: { tone?: keyof typeof tones; children: ReactNode; dot?: boolean }) {
  return <span className={cx("inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold", tones[tone])}>{dot && <span className="size-1.5 rounded-full bg-current pulse-dot" aria-hidden />}{children}</span>;
}
export function Label({ kind }: { kind: "Live" | "Historical" | "Forecast" | "Demo seed" | "AI explanation" | "Simulated" | "Sandbox" | "Estimate" | "Proxy" | "Unreviewed" }) {
  const tone = { Live: "green", Historical: "blue", Forecast: "amber", "Demo seed": "grey", "AI explanation": "blue", Simulated: "amber", Sandbox: "amber", Estimate: "amber", Proxy: "grey", Unreviewed: "grey" }[kind] as keyof typeof tones;
  const { t } = useI18n();
  return <Badge tone={tone}>{t(kind)}</Badge>;
}
export function StatusBadge({ s }: { s: string }) {
  const { t } = useI18n();
  const map: Record<string, [keyof typeof tones, string]> = {
    LIVE: ["green", "Live"], DRAFT: ["grey", "Draft"], ENDED: ["amber", "Ended"], SOLD: ["blue", "Sold"], UNSOLD: ["grey", "Unsold"], CANCELLED: ["red", "Cancelled"],
    ACTIVE: ["green", "Active"], SUPERSEDED: ["grey", "Raised"], REJECTED: ["red", "Rejected"], ACCEPTED: ["green", "Accepted"], VOIDED: ["red", "Voided"],
    PENDING_PAYMENT: ["amber", "Awaiting payment"], PAID: ["blue", "Paid"], DISPATCHED: ["blue", "Dispatched"], COMPLETED: ["green", "Completed"], EXPIRED: ["grey", "Expired"], REFUNDED: ["amber", "Refunded"],
    PLACED: ["blue", "Placed"], PACKED: ["blue", "Packed"], SHIPPED: ["blue", "Shipped"], DELIVERED: ["green", "Delivered"],
  };
  const [tone, label] = map[s] ?? ["grey", s];
  return <Badge tone={tone} dot={s === "LIVE"}>{t(label)}</Badge>;
}

/* ---------- Form fields: label above, hint, error that says how to fix ---------- */
export function Field({ label, hint, error, children, id }: { label: string; hint?: string; error?: string; children: ReactNode; id?: string }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-semibold text-ink">{label}</label>
      {children}
      {hint && !error && <p className="text-sm text-ink-3">{hint}</p>}
      {error && <p role="alert" className="text-sm font-medium text-danger-700 flex items-center gap-1"><AlertTriangle className="size-4" aria-hidden />{error}</p>}
    </div>
  );
}
const inputCls = "w-full min-h-12 rounded-[12px] border border-line bg-white px-3.5 text-base text-ink placeholder:text-ink-3/70 transition focus:border-forest-600 focus:outline-none focus:ring-4 focus:ring-forest-100 disabled:bg-paper-2";
export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(function Input({ className, ...p }, ref) { return <input ref={ref} className={cx(inputCls, className)} {...p} />; });
export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(function Select({ className, ...p }, ref) { return <select ref={ref} className={cx(inputCls, "pe-8", className)} {...p} />; });
export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function Textarea({ className, ...p }, ref) { return <textarea ref={ref} className={cx(inputCls, "py-3 min-h-24", className)} {...p} />; });

/* ---------- Feedback ---------- */
export function Spinner({ label }: { label?: string }) {
  const { t } = useI18n();
  return <div className="flex items-center gap-2 text-ink-2 py-8 justify-center" role="status"><Loader2 className="size-5 animate-spin" aria-hidden />{label ?? t("Loading…")}</div>;
}
export function Skeleton({ className }: { className?: string }) { return <div className={cx("skeleton h-6", className)} aria-hidden />; }
export function Empty({ title, hint, action, icon }: { title: string; hint?: string; action?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="rounded-[20px] border border-dashed border-line bg-paper-2/50 p-10 text-center">
      <div className="mx-auto mb-3 grid size-12 place-items-center rounded-full bg-forest-50 text-forest-700">{icon ?? <Inbox className="size-6" aria-hidden />}</div>
      <p className="font-display text-xl text-forest-900">{title}</p>
      {hint && <p className="mt-1 text-ink-2 max-w-md mx-auto">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
export function Notice({ tone = "info", children, title }: { tone?: "info" | "warn" | "error" | "ok"; children: ReactNode; title?: string }) {
  const m = { info: ["bg-info-100 text-info-700", Info], warn: ["bg-amber-100 text-amber-700", AlertTriangle], error: ["bg-danger-100 text-danger-700", AlertTriangle], ok: ["bg-forest-100 text-forest-800", CheckCircle2] } as const;
  const [c, I] = m[tone];
  return <div role={tone === "error" ? "alert" : "status"} className={cx("flex gap-3 rounded-[12px] p-3.5 text-sm", c)}><I className="size-5 shrink-0 mt-0.5" aria-hidden /><div>{title && <p className="font-semibold">{title}</p>}{children}</div></div>;
}
export function ErrorState({ error, retry }: { error: string; retry?: () => void }) {
  const { t } = useI18n();
  return <Notice tone="error" title={t("Something went wrong")}><p>{error}</p>{retry && <button onClick={retry} className="mt-2 font-semibold underline">{t("Try again")}</button>}</Notice>;
}

/* ---------- Modal ---------- */
export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  const { t } = useI18n();
  useEffect(() => { if (!open) return; const f = (e: KeyboardEvent) => e.key === "Escape" && onClose(); window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f); }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 grid place-items-end sm:place-items-center bg-forest-950/50 backdrop-blur-sm p-0 sm:p-4" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()} className="rise w-full sm:max-w-lg max-h-[90vh] overflow-auto rounded-t-[24px] sm:rounded-[24px] bg-card p-6 shadow-lift">
        <div className="flex items-start justify-between gap-4 mb-4">
          <h2 className="text-2xl text-forest-900">{title}</h2>
          <button onClick={onClose} aria-label={t("Close")} className="grid size-10 place-items-center rounded-full hover:bg-paper-2"><X className="size-5" /></button>
        </div>
        {children}
      </div>
    </div>
  );
}

/* ---------- Toast ---------- */
export function useToast() {
  const [msg, setMsg] = useState<{ text: string; tone: "ok" | "error" } | null>(null);
  useEffect(() => { if (!msg) return; const id = setTimeout(() => setMsg(null), 4200); return () => clearTimeout(id); }, [msg]);
  const node = msg && (
    <div className="fixed bottom-24 sm:bottom-6 start-1/2 -translate-x-1/2 z-[60] rise" role="status" aria-live="polite">
      <div className={cx("flex items-center gap-2 rounded-full px-5 py-3 text-sm font-semibold shadow-lift", msg.tone === "ok" ? "bg-forest-900 text-white" : "bg-danger-600 text-white")}>
        {msg.tone === "ok" ? <CheckCircle2 className="size-5" aria-hidden /> : <AlertTriangle className="size-5" aria-hidden />}{msg.text}
      </div>
    </div>
  );
  return { toast: (text: string, tone: "ok" | "error" = "ok") => setMsg({ text, tone }), node };
}

export function Stat({ label, value, sub, icon, tone = "plain" }: { label: string; value: ReactNode; sub?: ReactNode; icon?: ReactNode; tone?: "plain" | "green" | "amber" }) {
  return (
    <Card tone={tone} className="!p-5 flex items-start gap-4">
      {icon && <div className={cx("grid size-11 shrink-0 place-items-center rounded-2xl", tone === "green" ? "bg-white/10 text-amber-500" : "bg-forest-50 text-forest-700")}>{icon}</div>}
      <div className="min-w-0">
        <p className={cx("text-sm font-medium", tone === "green" ? "text-forest-200" : "text-ink-2")}>{label}</p>
        <p className="font-display text-3xl font-semibold leading-tight tabular-nums">{value}</p>
        {sub && <p className={cx("text-sm mt-0.5", tone === "green" ? "text-forest-200" : "text-ink-3")}>{sub}</p>}
      </div>
    </Card>
  );
}

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let live = true; setLoading(true);
    fn().then((d) => { if (live) { setData(d); setError(""); } }).catch((e) => live && setError(e.message)).finally(() => live && setLoading(false));
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { data, error, loading, reload: () => setTick((x) => x + 1), setData };
}
