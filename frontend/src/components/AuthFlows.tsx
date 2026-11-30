"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Smartphone, ShieldAlert, Check, Tractor, Store, Building2 } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth, homeFor } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { LANGS } from "@/lib/langs";
import { Button, Card, Field, Input, Notice, Select, cx } from "./ui";

export function Panel({ children, title, sub }: { children: React.ReactNode; title: string; sub?: string }) {
  return (
    <div className="mx-auto max-w-xl rise">
      <h1 className="text-4xl text-forest-900">{title}</h1>
      {sub && <p className="mt-2 text-ink-2">{sub}</p>}
      <Card className="mt-6">{children}</Card>
    </div>
  );
}

/* Farmer: ONE screen for sign-in and sign-up. Mobile number -> Get OTP -> code (auto-verifies at 6 digits).
   A new number creates a free account automatically (no fee). The OTP provider is SIMULATED: the code is shown on screen. */
const cleanPhone = (raw: string) => { let d = raw.replace(/\D/g, ""); if (d.length > 10 && d.startsWith("91")) d = d.slice(2); else if (d.length > 10 && d.startsWith("0")) d = d.slice(1); return d.slice(0, 10); };

export function FarmerRegister({ login }: { login?: boolean }) {
  const { t, lang, setLang } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const [phone, setPhone] = useState("");
  const [sent, setSent] = useState<{ demo?: string; resend: number } | null>(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<{ text: string; kind?: string } | null>(null);
  const [wait, setWait] = useState(0);
  const verifying = useRef(false);
  const codeRef = useRef<HTMLInputElement>(null);
  const phoneOk = /^[6-9]\d{9}$/.test(phone);

  useEffect(() => { if (wait <= 0) return; const id = setTimeout(() => setWait(wait - 1), 1000); return () => clearTimeout(id); }, [wait]);

  const request = async () => {
    if (!phoneOk || busy) return;
    setBusy(true); setErr(null);
    try {
      const r = await api<{ demo_code?: string; resend_after: number }>("/auth/otp/request", { body: { phone } });
      setSent({ demo: r.demo_code, resend: r.resend_after }); setWait(r.resend_after); setCode("");
      setTimeout(() => codeRef.current?.focus(), 50);
    } catch (e: any) {
      if (e.code === "cooldown" && e.data?.retry_after) { setWait(e.data.retry_after); setSent((x) => x ?? { resend: 20 }); setErr({ text: e.message, kind: e.code }); }
      else setErr({ text: e.message, kind: e.code });
    } finally { setBusy(false); }
  };

  const verify = async (value: string) => {
    if (verifying.current || value.length !== 6) return;
    verifying.current = true; setBusy(true); setErr(null);
    try {
      const r = await api<{ token: string; new: boolean }>("/auth/otp/verify", { body: { phone, code: value, language: lang } });
      const u = await signIn(r.token);
      if (r.new && u) await api("/me", { method: "PATCH", body: { language: lang } }).catch(() => {});
      router.push(r.new ? "/dashboard?welcome=1" : u ? homeFor(u) : "/");
    } catch (e: any) {
      setErr({ text: e.message, kind: e.code }); setCode("");
      if (e.code === "wrong") setTimeout(() => codeRef.current?.focus(), 50);
    } finally { verifying.current = false; setBusy(false); }
  };

  const onCode = (raw: string) => { const d = raw.replace(/\D/g, "").slice(0, 6); setCode(d); setErr(null); if (d.length === 6) verify(d); };
  const needsNewCode = err && ["expired", "already_used", "locked", "not_requested"].includes(err.kind ?? "");

  return (
    <Panel title={t("Sign in with your mobile number")} sub={t("New here? We create your free account automatically. No fee, no subscription.")}>
      <form onSubmit={(e) => { e.preventDefault(); if (!sent) request(); else if (code.length === 6) verify(code); }} className="space-y-5" noValidate>
        <Field label={t("Language")} id="lang">
          <Select id="lang" value={lang} onChange={(e) => setLang(e.target.value)}>{LANGS.map((l) => <option key={l.code} value={l.code} lang={l.code}>{l.native} — {l.name}</option>)}</Select>
        </Field>
        <Field label={t("Mobile number")} id="p" hint={!sent ? t("10 digits, starting with 6, 7, 8 or 9") : undefined}
          error={!sent && phone.length === 10 && !phoneOk ? t("A mobile number starts with 6, 7, 8 or 9") : undefined}>
          <div className="flex gap-2"><span className="grid min-h-12 place-items-center rounded-xl border border-line bg-paper-2 px-3 font-semibold" aria-hidden>+91</span>
            <Input id="p" inputMode="numeric" autoComplete="tel-national" autoFocus value={phone} disabled={!!sent && busy} onChange={(e) => { setPhone(cleanPhone(e.target.value)); if (sent) { setSent(null); setCode(""); setErr(null); } }} placeholder="9000000001" /></div>
        </Field>
        {!sent && <Button size="lg" className="w-full" loading={busy} disabled={!phoneOk} icon={<Smartphone className="size-5" />}>{t("Get OTP")}</Button>}
        {err && !sent && <p role="alert" className="flex items-center gap-1 text-sm font-medium text-danger-700"><ShieldAlert className="size-4" aria-hidden />{err.text}</p>}

        {sent && (<>
          <div role="status" aria-live="polite" className="rounded-xl bg-amber-100 p-3.5 text-sm text-amber-700">
            <p className="flex items-center gap-2 font-semibold"><ShieldAlert className="size-5 shrink-0" aria-hidden />{t("Simulated OTP — no SMS is sent")}</p>
            {sent.demo ? <div className="mt-2 flex flex-wrap items-center justify-between gap-3"><span>{t("Your demo code is")} <b data-testid="demo-otp" className="font-display text-2xl tracking-[0.3em] tabular-nums">{sent.demo}</b></span>
              <Button type="button" variant="amber" size="sm" data-testid="fill-otp" onClick={() => { onCode(sent.demo!); }}>{t("Fill code")}</Button></div> : <p className="mt-1">{t("In production the code arrives by SMS.")}</p>}
          </div>
          <Field label={t("6-digit code")} id="o" error={err?.text}>
            <Input id="o" ref={codeRef} inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} disabled={busy} onChange={(e) => onCode(e.target.value)} onPaste={(e) => { e.preventDefault(); onCode(e.clipboardData.getData("text")); }} className="text-center text-2xl tracking-[0.5em]" placeholder="• • • • • •" />
          </Field>
          <Button size="lg" className="w-full" loading={busy} disabled={code.length !== 6}>{t("Continue")}</Button>
          <div className="flex items-center justify-between text-sm">
            <button type="button" onClick={() => { setSent(null); setCode(""); setErr(null); }} className="font-semibold text-forest-700 underline">{t("Change number")}</button>
            {wait > 0 ? <span className="text-ink-3" aria-live="off">{t("Get a new code in {s}s", { s: wait })}</span>
              : <button type="button" onClick={request} disabled={busy} className={needsNewCode ? "min-h-10 rounded-lg bg-forest-700 px-3 font-semibold text-white" : "font-semibold text-forest-700 underline"}>{t("Get a new code")}</button>}
          </div>
          {err?.kind === "wrong_role" && <Link className="block text-center text-sm font-semibold text-forest-700 underline" href="/login?role=buyer">{t("Go to buyer login")}</Link>}
        </>)}
      </form>
      <p className="mt-5 text-center text-sm text-ink-3">{t("Buyer or company?")} <Link className="font-semibold text-forest-700 underline" href={login ? "/login?role=buyer" : "/register?role=buyer"}>{t("Use email instead")}</Link></p>
    </Panel>
  );
}

/* Buyer / company registration (email + password). Admin verification required before bidding. */
export function BusinessRegister({ kind }: { kind: "buyer" | "company" }) {
  const { t, lang } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const [f, setF] = useState({ name: "", email: "", password: "", buyer_type: "wholesaler", company_name: "", state: "Karnataka", district: "" });
  const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  const set = (k: string) => (e: React.ChangeEvent<any>) => setF({ ...f, [k]: e.target.value });
  const submit = async () => {
    setBusy(true); setErr("");
    try {
      const body = kind === "company" ? { name: f.name, email: f.email, password: f.password, company_name: f.company_name } : { ...f, language: lang, company_name: f.buyer_type === "company" ? f.company_name : undefined };
      const r = await api<{ token: string; user: any }>(kind === "company" ? "/auth/company/register" : "/auth/buyer/register", { body });
      const u = await signIn(r.token);
      router.push(u ? homeFor(u) : "/");
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <Panel title={kind === "company" ? t("Register your company") : t("Register as a buyer")} sub={t("An admin verifies every buyer and company before they can bid, chat or list offers.")}>
      <form onSubmit={(e) => { e.preventDefault(); submit(); }} className="space-y-4">
        <Field label={t("Your name")} id="bn"><Input id="bn" required value={f.name} onChange={set("name")} /></Field>
        {kind === "buyer" && (
          <Field label={t("Buyer type")} id="bt"><Select id="bt" value={f.buyer_type} onChange={set("buyer_type")}>
            <option value="retailer">{t("Retailer")}</option><option value="wholesaler">{t("Wholesaler")}</option><option value="company">{t("Company")}</option><option value="consumer">{t("Consumer")}</option></Select></Field>)}
        {(kind === "company" || f.buyer_type === "company") && <Field label={t("Company name")} id="cn"><Input id="cn" required value={f.company_name} onChange={set("company_name")} /></Field>}
        <Field label={t("Email")} id="be"><Input id="be" type="email" required autoComplete="email" value={f.email} onChange={set("email")} /></Field>
        <Field label={t("Password")} id="bp" hint={t("At least 8 characters")} error={err}><Input id="bp" type="password" required minLength={8} autoComplete="new-password" value={f.password} onChange={set("password")} /></Field>
        <Button size="lg" className="w-full" loading={busy}>{t("Create account")}</Button>
      </form>
    </Panel>
  );
}

export function EmailLogin() {
  const { t } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  const submit = async () => {
    setBusy(true); setErr("");
    try { const r = await api<{ token: string }>("/auth/login", { body: { email, password } }); const u = await signIn(r.token); router.push(u ? homeFor(u) : "/"); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <Panel title={t("Buyer, company or admin login")}>
      <form onSubmit={(e) => { e.preventDefault(); submit(); }} className="space-y-4">
        <Field label={t("Email")} id="le"><Input id="le" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
        <Field label={t("Password")} id="lp" error={err}><Input id="lp" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
        <Button size="lg" className="w-full" loading={busy}>{t("Log in")}</Button>
      </form>
      <p className="mt-5 text-center text-sm text-ink-3">{t("No account?")} <Link className="font-semibold text-forest-700 underline" href="/register?role=buyer">{t("Register as buyer")}</Link> · <Link className="font-semibold text-forest-700 underline" href="/register?role=company">{t("as company")}</Link></p>
    </Panel>
  );
}

export function RoleSwitch({ current, base }: { current: string; base: "login" | "register" }) {
  const { t } = useI18n();
  const items = [{ k: "farmer", label: t("Farmer"), I: Tractor }, { k: "buyer", label: t("Buyer"), I: Store }, ...(base === "register" ? [{ k: "company", label: t("Company"), I: Building2 }] : [])];
  return (
    <div className="mx-auto mb-6 flex max-w-xl gap-2 rounded-2xl bg-paper-2 p-1.5" role="tablist">
      {items.map(({ k, label, I }) => (
        <Link key={k} role="tab" aria-selected={current === k} href={`/${base}${k === "farmer" ? "" : `?role=${k}`}`}
          className={cx("flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl text-[15px] font-semibold transition", current === k ? "bg-white text-forest-800 shadow-soft" : "text-ink-2")}>
          <I className="size-4" aria-hidden />{label}</Link>))}
    </div>
  );
}
