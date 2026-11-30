"use client";
import { useState } from "react";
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

/* Farmer: language -> mobile -> OTP. Free; no charges. */
export function FarmerRegister({ login }: { login?: boolean }) {
  const { t, lang, setLang } = useI18n();
  const { signIn } = useAuth();
  const router = useRouter();
  const [step, setStep] = useState(login ? 1 : 0);
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [demo, setDemo] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const send = async () => {
    setBusy(true); setErr("");
    try { const r = await api<{ demo_code: string }>("/auth/otp/request", { body: { phone } }); setDemo(r.demo_code); setStep(2); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const verify = async () => {
    setBusy(true); setErr("");
    try {
      const r = await api<{ token: string; new: boolean }>("/auth/otp/verify", { body: { phone, code, name: name || "Farmer", language: lang } });
      const u = await signIn(r.token);
      if (r.new && u) await api("/me", { method: "PATCH", body: { language: lang } });
      router.push(r.new ? "/dashboard?welcome=1" : u ? homeFor(u) : "/");
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };

  return (
    <Panel title={login ? t("Welcome back") : t("Join AgriConnect — free")} sub={login ? undefined : t("No registration fee. No subscription. Ever.")}>
      {step === 0 && (
        <div>
          <p className="font-semibold mb-3">{t("Step 1 of 3 · Choose your language")}</p>
          <div className="grid grid-cols-2 gap-2 max-h-[22rem] overflow-auto pe-1" role="radiogroup" aria-label={t("Language")}>
            {LANGS.map((l) => (
              <button key={l.code} role="radio" aria-checked={lang === l.code} onClick={() => setLang(l.code)} lang={l.code}
                className={cx("flex min-h-14 items-center justify-between rounded-xl border-2 px-4 text-start transition", lang === l.code ? "border-forest-600 bg-forest-50" : "border-line bg-white hover:bg-paper-2")}>
                <span><span className="block text-lg font-semibold leading-tight">{l.native}</span><span className="text-xs text-ink-3">{l.name}</span></span>
                {lang === l.code && <Check className="size-5 text-forest-700" aria-hidden />}
              </button>))}
          </div>
          <Button size="lg" className="mt-5 w-full" data-testid="lang-continue" onClick={() => setStep(1)}>{t("Continue")}</Button>
        </div>)}
      {step === 1 && (
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="space-y-4">
          {!login && <p className="font-semibold">{t("Step 2 of 3 · Your mobile number")}</p>}
          {!login && <Field label={t("Your name")} id="n"><Input id="n" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" placeholder="Ravi Gowda" /></Field>}
          <Field label={t("Mobile number")} id="p" hint={t("10 digits, starting with 6–9")} error={err}>
            <div className="flex gap-2"><span className="grid min-h-12 place-items-center rounded-xl border border-line bg-paper-2 px-3 font-semibold">+91</span>
              <Input id="p" inputMode="numeric" autoComplete="tel-national" maxLength={10} value={phone} onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))} placeholder="9000000001" /></div>
          </Field>
          <Button size="lg" className="w-full" loading={busy} disabled={phone.length !== 10} icon={<Smartphone className="size-5" />}>{t("Send OTP")}</Button>
        </form>)}
      {step === 2 && (
        <form onSubmit={(e) => { e.preventDefault(); verify(); }} className="space-y-4">
          {!login && <p className="font-semibold">{t("Step 3 of 3 · Enter the OTP")}</p>}
          <Notice tone="warn" title={t("Simulated OTP — no SMS is sent")}>
            {t("This free build has no SMS provider. Your demo code is")} <b data-testid="demo-otp" className="font-display text-xl tracking-[0.3em] tabular-nums">{demo}</b>
          </Notice>
          <Field label={t("6-digit OTP")} id="o" error={err}><Input id="o" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} className="text-center text-2xl tracking-[0.4em]" /></Field>
          <Button size="lg" className="w-full" loading={busy} disabled={code.length !== 6}>{login ? t("Log in") : t("Create my free account")}</Button>
          <button type="button" onClick={() => { setStep(1); setCode(""); }} className="w-full text-sm font-semibold text-forest-700 underline">{t("Change number")}</button>
        </form>)}
      <p className="mt-5 text-center text-sm text-ink-3">
        {login ? <>{t("New here?")} <Link className="font-semibold text-forest-700 underline" href="/register">{t("Register free")}</Link></> : <>{t("Already registered?")} <Link className="font-semibold text-forest-700 underline" href="/login">{t("Log in")}</Link></>}
      </p>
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
