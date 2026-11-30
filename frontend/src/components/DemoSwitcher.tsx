"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Copy, KeyRound, Tractor, Store, Building2, ShieldCheck, Users, X } from "lucide-react";
import { API } from "@/lib/api";
import { useAuth, homeFor } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Badge, cx } from "./ui";

// DEMO MODE ONLY: shown only when the API runs with ALLOW_DEV_RESET=1 (the endpoint 404s otherwise, so nothing renders in production).
// No password is stored in the browser: the server issues a session for the chosen demo account.
type Persona = { id: number; role: "farmer" | "buyer" | "company" | "admin"; name: string; subtitle: string; language: string; login: string; login_kind: string; verified: boolean; suspended: boolean; note: string };
type Data = { password: string; personas: Persona[] };

const ICON = { farmer: Tractor, buyer: Store, company: Building2, admin: ShieldCheck } as const;
const LABEL = { farmer: "Farmers", buyer: "Buyers", company: "Companies", admin: "Admin" } as const;

export function useDemoPersonas() {
  const [data, setData] = useState<Data | null>(null);
  useEffect(() => { fetch(`${API}/dev/personas`).then((r) => (r.ok ? r.json() : null)).then(setData).catch(() => setData(null)); }, []);
  return data;
}

function useSwitch() {
  const { signIn, user } = useAuth();
  const router = useRouter();
  const [busy, setBusy] = useState<number | null>(null); const [err, setErr] = useState("");
  const go = async (p: Persona, after?: () => void) => {
    setBusy(p.id); setErr("");
    try {
      const r = await fetch(`${API}/dev/login-as`, { method: "POST", headers: { "Content-Type": "application/json", "X-AgriConnect-Dev": "1" }, body: JSON.stringify({ user_id: p.id }) });
      if (!r.ok) throw new Error((await r.json()).detail ?? "Could not switch");
      const u = await signIn((await r.json()).token);
      after?.();
      router.push(u ? homeFor(u) : "/");
    } catch (e: any) { setErr(e.message); } finally { setBusy(null); }
  };
  return { go, busy, err, currentId: user?.id };
}

function CopyBtn({ text, label }: { text: string; label: string }) {
  const [ok, setOk] = useState(false);
  return <button type="button" aria-label={label} onClick={() => { navigator.clipboard?.writeText(text); setOk(true); setTimeout(() => setOk(false), 1200); }} className="grid size-8 shrink-0 place-items-center rounded-lg border border-line bg-white hover:bg-forest-50">{ok ? <Check className="size-4 text-forest-700" aria-hidden /> : <Copy className="size-4 text-ink-2" aria-hidden />}</button>;
}

function PersonaList({ data, onDone, showCreds }: { data: Data; onDone?: () => void; showCreds: boolean }) {
  const { t } = useI18n();
  const { go, busy, err, currentId } = useSwitch();
  const groups = (["farmer", "buyer", "company", "admin"] as const).map((r) => [r, data.personas.filter((p) => p.role === r)] as const).filter(([, l]) => l.length);
  return (
    <div className="space-y-4">
      {err && <p role="alert" className="text-sm font-medium text-danger-700">{err}</p>}
      {groups.map(([role, list]) => { const I = ICON[role]; return (
        <section key={role} aria-label={t(LABEL[role])}>
          <h3 className="mb-1.5 flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-[0.12em] text-ink-2"><I className="size-4" aria-hidden />{t(LABEL[role])}</h3>
          <ul className="space-y-1.5">{list.map((p) => (
            <li key={p.id} className={cx("rounded-xl border p-2", currentId === p.id ? "border-forest-600 bg-forest-50" : "border-line bg-white")}>
              <button type="button" disabled={p.suspended || busy === p.id} onClick={() => go(p, onDone)} className="flex min-h-11 w-full items-center gap-3 rounded-lg px-1.5 text-start hover:bg-paper disabled:opacity-60">
                <span aria-hidden className="grid size-9 shrink-0 place-items-center rounded-full bg-forest-700 text-sm font-bold text-white">{p.name.split(" ").map((w) => w[0]).slice(0, 2).join("")}</span>
                <span className="min-w-0 flex-1"><span className="block truncate font-semibold text-ink">{p.name}</span><span className="block truncate text-xs text-ink-2">{p.subtitle}</span></span>
                {currentId === p.id ? <Badge tone="green">{t("Current")}</Badge> : p.note ? <Badge tone="amber">{p.suspended ? t("Suspended") : t("Unverified")}</Badge> : <span className="text-xs font-semibold text-forest-700">{busy === p.id ? "…" : t("Switch")}</span>}
              </button>
              {showCreds && (
                <div className="mt-1 flex items-center gap-2 border-t border-line px-1.5 pt-1.5 text-xs text-ink-2">
                  <KeyRound className="size-3.5 shrink-0" aria-hidden /><span className="min-w-0 flex-1 truncate"><b className="font-semibold text-ink">{p.login}</b> · {p.login_kind === "email + password" ? <>{t("password")} <b className="font-semibold text-ink">{data.password}</b></> : t("OTP shown on screen")}</span>
                  <CopyBtn text={p.login} label={`${t("Copy login")} ${p.name}`} />
                </div>)}
            </li>))}</ul>
        </section>); })}
      <p className="text-xs text-ink-3">{t("Demo mode: one-click sign-in for seeded demo accounts only. All data is fictional.")}</p>
    </div>
  );
}

/** Header button + popover (every page, when demo mode is on). */
export function ProfileSwitcher() {
  const data = useDemoPersonas();
  const { user } = useAuth();
  const { t } = useI18n();
  const [open, setOpen] = useState(false); const [creds, setCreds] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { const f = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); }; const k = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false); document.addEventListener("mousedown", f); document.addEventListener("keydown", k); return () => { document.removeEventListener("mousedown", f); document.removeEventListener("keydown", k); }; }, []);
  if (!data) return null;
  return (
    <div className="relative" ref={ref}>
      <button type="button" onClick={() => setOpen(!open)} aria-haspopup="dialog" aria-expanded={open} aria-label={t("Switch profile")} className="inline-flex min-h-11 items-center gap-2 rounded-xl border-2 border-amber-500 bg-amber-50 px-3 text-sm font-semibold text-amber-700 hover:bg-amber-100">
        <Users className="size-4 shrink-0" aria-hidden /><span className="hidden sm:inline">{t("Switch profile")}</span>
      </button>
      {open && (
        <div role="dialog" aria-label={t("Switch profile")} className="rise absolute end-0 z-40 mt-2 max-h-[75vh] w-[min(24rem,92vw)] overflow-auto rounded-2xl border border-line bg-white p-4 shadow-lift">
          <div className="mb-3 flex items-center justify-between"><h2 className="font-display text-xl text-forest-900">{t("Switch profile")}</h2>
            <div className="flex items-center gap-1"><button type="button" aria-pressed={creds} onClick={() => setCreds(!creds)} className={cx("inline-flex min-h-9 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-semibold", creds ? "border-forest-600 bg-forest-50 text-forest-800" : "border-line text-ink-2")}><KeyRound className="size-3.5" aria-hidden />{t("Credentials")}</button>
              <button type="button" aria-label={t("Close")} onClick={() => setOpen(false)} className="grid size-9 place-items-center rounded-lg hover:bg-paper-2"><X className="size-4" /></button></div></div>
          {user && <p className="mb-3 text-xs text-ink-2">{t("Signed in as")} <b className="text-ink">{user.name}</b> ({user.role})</p>}
          <PersonaList data={data} showCreds={creds} onDone={() => setOpen(false)} />
        </div>)}
    </div>
  );
}

/** Full panel for the login/landing pages (logged-out visitors). */
export function DemoAccountsPanel() {
  const data = useDemoPersonas();
  const { t } = useI18n();
  const [creds, setCreds] = useState(true);
  if (!data) return null;
  return (
    <div className="mx-auto mt-8 max-w-xl rounded-[20px] border-2 border-dashed border-amber-500/60 bg-amber-50/60 p-5">
      <div className="mb-3 flex items-center justify-between gap-3"><div><h2 className="font-display text-2xl text-forest-900">{t("Demo accounts")}</h2><p className="text-sm text-ink-2">{t("Click a profile to sign in instantly, or copy its credentials.")}</p></div>
        <button type="button" aria-pressed={creds} onClick={() => setCreds(!creds)} className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 text-xs font-semibold"><KeyRound className="size-3.5" aria-hidden />{creds ? t("Hide credentials") : t("Show credentials")}</button></div>
      <PersonaList data={data} showCreds={creds} />
    </div>
  );
}
