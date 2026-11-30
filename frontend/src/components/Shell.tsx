"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Bell, Globe, LogOut, Sprout, Home, PlusCircle, LineChart, ShoppingBag, Gift, Wallet, Search, Gavel, Mic, ShieldCheck, Building2, Languages, Check } from "lucide-react";
import { useAuth, homeFor } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { LANGS, langByCode } from "@/lib/langs";
import { api, WS, token, ago } from "@/lib/api";
import { cx, useToast } from "./ui";
import { ProfileSwitcher } from "./DemoSwitcher";

export function Logo({ light }: { light?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <span className="grid size-9 place-items-center rounded-xl bg-forest-700 text-amber-500 shadow-soft"><Sprout className="size-5" aria-hidden /></span>
      <span className={cx("font-display text-xl font-semibold tracking-tight max-[430px]:hidden", light ? "text-white" : "text-forest-900")}>Agri<span className="text-amber-600">Connect</span></span>
    </span>
  );
}

function navFor(role: string | undefined, t: (s: string) => string) {
  if (role === "farmer") return [
    { href: "/dashboard", label: t("Home"), icon: Home }, { href: "/listings/new", label: t("Sell"), icon: PlusCircle },
    { href: "/market", label: t("Market"), icon: LineChart }, { href: "/store", label: t("Store"), icon: ShoppingBag }, { href: "/rewards", label: t("Rewards"), icon: Gift }];
  if (role === "buyer") return [
    { href: "/listings", label: t("Browse"), icon: Search }, { href: "/buyer", label: t("My bids"), icon: Gavel },
    { href: "/wallet", label: t("Wallet"), icon: Wallet }, { href: "/market", label: t("Market"), icon: LineChart }, { href: "/store", label: t("Store"), icon: ShoppingBag }];
  if (role === "company") return [{ href: "/company", label: t("Company"), icon: Building2 }, { href: "/store", label: t("Store"), icon: ShoppingBag }];
  if (role === "admin") return [{ href: "/admin", label: t("Admin"), icon: ShieldCheck }, { href: "/listings", label: t("Listings"), icon: Search }, { href: "/market", label: t("Market"), icon: LineChart }];
  return [{ href: "/listings", label: t("Browse"), icon: Search }, { href: "/market", label: t("Market"), icon: LineChart }, { href: "/store", label: t("Store"), icon: ShoppingBag }];
}

function LangMenu() {
  const { lang, setLang, t, reviewed } = useI18n();
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { const f = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); }; document.addEventListener("mousedown", f); return () => document.removeEventListener("mousedown", f); }, []);
  const pick = (c: string) => { setLang(c); setOpen(false); if (user) api("/me", { method: "PATCH", body: { language: c } }).catch(() => {}); };
  return (
    <div className="relative" ref={ref}>
      <button onClick={() => setOpen(!open)} aria-haspopup="listbox" aria-expanded={open} aria-label={`${langByCode(lang).native}, ${t("Language")}`} className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-line bg-white px-3 text-sm font-semibold hover:bg-paper-2">
        <Globe className="size-4 shrink-0 text-forest-700" aria-hidden /><span className="max-w-[6.5rem] truncate">{langByCode(lang).native}</span>
      </button>
      {open && (
        <div role="listbox" aria-label={t("Choose language")} className="rise absolute end-0 z-40 mt-2 max-h-[70vh] w-64 overflow-auto rounded-2xl border border-line bg-white p-1.5 shadow-lift">
          {LANGS.map((l) => (
            <button key={l.code} role="option" aria-selected={l.code === lang} onClick={() => pick(l.code)} className={cx("flex w-full min-h-11 items-center justify-between rounded-xl px-3 text-start hover:bg-forest-50", l.code === lang && "bg-forest-50")}>
              <span><span className="font-semibold">{l.native}</span> <span className="text-sm text-ink-3">{l.name}</span></span>
              {l.code === lang && <Check className="size-4 text-forest-700" aria-hidden />}
            </button>
          ))}
          {!reviewed && <p className="p-3 text-xs text-ink-3 border-t border-line mt-1">{t("Machine-translated, not yet reviewed by a native speaker.")}</p>}
        </div>
      )}
    </div>
  );
}

type Notif = { id: number; kind: string; text: string; link: string; read: boolean; created_at: string };
function Bell_({ onNew }: { onNew: (t: string) => void }) {
  const { t } = useI18n();
  const router = useRouter();
  const [items, setItems] = useState<Notif[]>([]);
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const load = () => api<Notif[]>("/notifications").then(setItems).catch(() => {});
  useEffect(() => {
    load();
    let ws: WebSocket | null = null, closed = false, retry: ReturnType<typeof setTimeout>;
    const connect = () => {
      ws = new WebSocket(`${WS}/ws?token=${token()}`);
      ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.type === "notification") { onNew(m.text); load(); } };
      ws.onclose = () => { if (!closed) { retry = setTimeout(() => { connect(); load(); }, 2500); } };  // refetch on reconnect
    };
    connect();
    return () => { closed = true; clearTimeout(retry); ws?.close(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => { const f = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); }; document.addEventListener("mousedown", f); return () => document.removeEventListener("mousedown", f); }, []);
  const unread = items.filter((i) => !i.read).length;
  return (
    <div className="relative" ref={ref}>
      <button onClick={() => { setOpen(!open); if (!open && unread) api("/notifications/read", { method: "POST", body: {} }).then(() => setTimeout(load, 1200)); }} aria-label={t("Notifications") + (unread ? ` (${unread})` : "")} className="relative grid size-11 place-items-center rounded-xl border border-line bg-white hover:bg-paper-2">
        <Bell className="size-5 text-forest-800" aria-hidden />
        {unread > 0 && <span aria-hidden="true" data-count={unread} className="badge-count absolute -top-1 -end-1 grid min-w-5 place-items-center rounded-full bg-amber-500 px-1 text-[11px] font-bold text-forest-950" />}
      </button>
      {open && (
        <div className="rise absolute end-0 z-40 mt-2 max-h-[70vh] w-[min(22rem,90vw)] overflow-auto rounded-2xl border border-line bg-white p-1.5 shadow-lift">
          {items.length === 0 ? <p className="p-4 text-sm text-ink-2">{t("No notifications yet.")}</p> : items.map((n) => (
            <button key={n.id} onClick={() => { setOpen(false); if (n.link) router.push(n.link); }} className={cx("block w-full rounded-xl p-3 text-start hover:bg-forest-50", !n.read && "bg-amber-50")}>
              <p className="text-sm font-medium text-ink">{n.text}</p><p className="text-xs text-ink-3 mt-0.5">{ago(n.created_at)}</p>
            </button>))}
        </div>
      )}
    </div>
  );
}

export function Shell({ children, bare }: { children: ReactNode; bare?: boolean }) {
  const { user, signOut } = useAuth();
  const { t, lang, translated, reviewed, coverage, fallback } = useI18n();
  const path = usePathname();
  const router = useRouter();
  const { toast, node } = useToast();
  const nav = navFor(user?.role, t);
  const active = (h: string) => path === h || (h !== "/" && path.startsWith(h + "/") && !nav.some((n) => n.href !== h && n.href.length > h.length && path.startsWith(n.href)));
  return (
    <div className="min-h-screen flex flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:m-2 focus:rounded-lg focus:bg-white focus:p-3">{t("Skip to content")}</a>
      <header className="sticky top-0 z-30 border-b border-line/80 bg-paper/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-2 px-3 sm:gap-3 sm:px-4">
          <Link href={user ? homeFor(user) : "/"} aria-label="AgriConnect"><Logo /></Link>
          {!bare && (
            <nav aria-label={t("Main")} className="ms-6 hidden md:flex items-center gap-1">
              {nav.map((n) => (
                <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined} className={cx("inline-flex min-h-10 items-center gap-2 rounded-xl px-3.5 text-[15px] font-semibold transition", active(n.href) ? "bg-forest-700 text-white" : "text-ink-2 hover:bg-paper-2")}>
                  <n.icon className="size-4" aria-hidden />{n.label}
                </Link>))}
            </nav>)}
          <div className="ms-auto flex min-w-0 items-center gap-1.5 sm:gap-2">
            <ProfileSwitcher />
            <LangMenu />
            {user && <Bell_ onNew={(m) => toast(m)} />}
            {user ? (
              <button onClick={() => { signOut(); router.push("/"); }} aria-label={t("Log out")} className="grid size-11 place-items-center rounded-xl border border-line bg-white hover:bg-paper-2"><LogOut className="size-5 text-forest-800" aria-hidden /></button>
            ) : (
              <Link href="/login" className="inline-flex min-h-11 items-center rounded-xl bg-forest-700 px-4 text-[15px] font-semibold text-white hover:bg-forest-800">{t("Log in")}</Link>
            )}
          </div>
        </div>
      </header>
      {lang !== "en" && (!translated || !reviewed || coverage < 0.95 || fallback) && (
        <div role="status" className="border-b border-amber-500/30 bg-amber-50 px-4 py-2 text-center text-sm text-amber-700">
          {fallback ? t("The interface is shown in Hindi as a fallback: no free translation model exists for {l}. It is not {l} text.", { l: langByCode(lang).name })
            : !translated ? t("The interface is not yet translated into {l}; showing English. No free machine-translation model covers this language.", { l: langByCode(lang).name })
            : coverage < 0.95 ? t("Only {p}% of the interface is translated into {l}; the rest shows English. Machine-translated and not reviewed.", { p: Math.round(coverage * 100), l: langByCode(lang).name })
            : t("Machine-translated and not yet reviewed by a native speaker.")}
        </div>)}
      <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 pb-32 pt-8 md:pb-16">{children}</main>

      {/* KrishiSathi: mic is always visible */}
      {user && user.role !== "admin" && (
        <Link href="/agent" aria-label={t("Talk to KrishiSathi")} className="fixed bottom-24 end-4 z-30 md:bottom-8 md:end-8 inline-flex min-h-14 items-center gap-2 rounded-full bg-amber-500 ps-4 pe-5 font-bold text-forest-950 shadow-lift hover:bg-amber-600 hover:text-white transition">
          <span className="grid size-9 place-items-center rounded-full bg-forest-900 text-amber-500"><Mic className="size-5" aria-hidden /></span>
          <span className="hidden sm:inline">KrishiSathi</span>
        </Link>)}

      {!bare && user && (
        <nav aria-label={t("Main")} className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-paper/95 backdrop-blur md:hidden pb-[env(safe-area-inset-bottom)]">
          <ul className="mx-auto grid max-w-lg" style={{ gridTemplateColumns: `repeat(${nav.length}, minmax(0,1fr))` }}>
            {nav.map((n) => (
              <li key={n.href}>
                <Link href={n.href} aria-current={active(n.href) ? "page" : undefined} className={cx("flex min-h-16 flex-col items-center justify-center gap-1 text-[12px] font-semibold", active(n.href) ? "text-forest-700" : "text-ink-3")}>
                  <span className={cx("grid h-8 w-14 place-items-center rounded-full transition", active(n.href) && "bg-forest-100")}><n.icon className="size-5" aria-hidden /></span>{n.label}
                </Link>
              </li>))}
          </ul>
        </nav>)}
      {node}
    </div>
  );
}
