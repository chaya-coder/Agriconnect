"use client";
import Link from "next/link";
import { useState } from "react";
import { Users, Truck, MapPin, ArrowRight, Plus } from "lucide-react";
import { api, kg, inr } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, Field, Input, Notice, PageTitle, Skeleton, cx, useAsync, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";

export default function Page() { return <Guard roles={["farmer"]}><Pools /></Guard>; }

const CROPS = ["Tomato", "Onion", "Rice", "Wheat", "Cotton", "Sugarcane"];
type Form = { crop: string; quantity_kg: string; quality: string; min_price: string };

function PoolForm({ initial, onSubmit, busy, cta, lockCrop }: { initial: Form; onSubmit: (f: Form) => void; busy: boolean; cta: string; lockCrop?: boolean }) {
  const { t } = useI18n();
  const [f, setF] = useState<Form>(initial);
  const num = (v: string) => v.replace(/[^\d.]/g, "");
  const ok = Number(f.quantity_kg) > 0 && Number(f.min_price) > 0;
  return (
    <form onSubmit={(e) => { e.preventDefault(); if (ok) onSubmit(f); }} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <Field label={t("Crop")} id="pc"><select id="pc" disabled={lockCrop} value={f.crop} onChange={(e) => setF({ ...f, crop: e.target.value })} className="min-h-12 w-full rounded-xl border border-line bg-white px-3">{CROPS.map((c) => <option key={c} value={c}>{t(c)}</option>)}</select></Field>
      <Field label={t("My quantity (kg)")} id="pq"><Input id="pq" inputMode="decimal" value={f.quantity_kg} onChange={(e) => setF({ ...f, quantity_kg: num(e.target.value) })} /></Field>
      <Field label={t("Quality (my own grade)")} id="pg"><select id="pg" value={f.quality} onChange={(e) => setF({ ...f, quality: e.target.value })} className="min-h-12 w-full rounded-xl border border-line bg-white px-3">{["A", "B", "C"].map((g) => <option key={g} value={g}>{g}</option>)}</select></Field>
      <Field label={t("My minimum price (₹ / qtl)")} id="pm"><Input id="pm" inputMode="decimal" value={f.min_price} onChange={(e) => setF({ ...f, min_price: num(e.target.value) })} /></Field>
      <div className="sm:col-span-2 lg:col-span-4"><Button type="submit" loading={busy} disabled={!ok}>{cta}</Button></div>
    </form>
  );
}

function PoolCard({ p, children }: { p: any; children?: React.ReactNode }) {
  const { t } = useI18n();
  const pct = Math.min(100, Math.round((Number(p.total_kg) / Number(p.min_kg)) * 100));
  return (
    <Card className="!p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><p className="font-display text-xl text-forest-900">{t(p.crop)} · {t("lead")} {p.lead}</p>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-3 text-sm text-ink-2"><span className="inline-flex items-center gap-1"><Users className="size-4" aria-hidden />{p.member_count} {t("farmers")}</span>
            {p.distance_km !== null && <span className="inline-flex items-center gap-1"><MapPin className="size-4" aria-hidden />~{Number(p.distance_km).toFixed(0)} km</span>}<span>{t("lowest grade")} {p.grade}</span></p></div>
        <Badge tone={p.status === "LISTED" ? "blue" : p.truckload_reached ? "green" : "amber"}>{p.status === "LISTED" ? t("Live as one lot") : p.truckload_reached ? t("Truckload reached") : t("Open")}</Badge>
      </div>
      <div className="mt-3"><div className="flex justify-between text-sm"><span className="inline-flex items-center gap-1 font-semibold"><Truck className="size-4" aria-hidden />{kg(p.total_kg)}</span><span className="text-ink-3">{t("truckload")} {kg(p.min_kg)}</span></div>
        <div className="mt-1 h-2.5 rounded-full bg-paper-2" role="img" aria-label={`${pct}%`}><div className={cx("h-2.5 rounded-full", pct >= 100 ? "bg-forest-600" : "bg-amber-500")} style={{ width: `${pct}%` }} /></div></div>
      {p.members && <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[22rem] text-sm"><caption className="sr-only">{t("Pool members")}</caption><thead><tr className="text-ink-3"><th className="text-start font-semibold">{t("Farmer")}</th><th className="text-end font-semibold">{t("Quantity")}</th><th className="text-end font-semibold">{t("Grade")}</th><th className="text-end font-semibold">{t("Min price")}</th><th className="text-end font-semibold">{t("Share")}</th></tr></thead><tbody>
        {p.members.map((m: any) => <tr key={m.farmer} className="border-t border-line"><td>{m.farmer}{m.is_lead && <span className="ms-2 text-xs text-forest-700">{t("lead")}</span>}</td><td className="text-end tabular-nums">{kg(m.quantity_kg)}</td><td className="text-end">{m.quality}</td><td className="text-end tabular-nums">{inr(m.min_price)}</td><td className="text-end tabular-nums">{m.share_pct}%</td></tr>)}</tbody></table></div>}
      {p.pool_min_price && p.is_member && <p className="mt-2 text-xs text-ink-3">{t("The pooled lot's minimum price is the highest member minimum, so nobody sells below their own.")} ({inr(p.pool_min_price)})</p>}
      <div className="mt-4 flex flex-wrap items-center gap-2">{children}</div>
    </Card>
  );
}

function Pools() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/pools"), []);
  const { toast, node } = useToast();
  const [busy, setBusy] = useState<string>("");
  const [joining, setJoining] = useState<number | null>(null);
  const [starting, setStarting] = useState(false);
  const run = async (key: string, fn: () => Promise<any>, ok: string) => { setBusy(key); try { const r = await fn(); toast(ok); q.reload(); return r; } catch (e: any) { toast(e.message, "error"); } finally { setBusy(""); } };
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  const d = q.data;
  return (
    <div className="space-y-8">
      <PageTitle title="KrishiPool" sub={t("Small lot? Pool with nearby farmers into one truckload lot, get a buyer's best price, and split the money fairly.")} />
      <Notice tone="info">{d ? <>{t("How it works")}: {t("pool the same crop with farmers within")} {d.rules.radius_km} km → {t("when you reach")} {kg(d.rules.min_kg)} {t("the lead lists one lot")} → {t("buyers bid once")} → {t("money is split by quantity and grade (A 1.00, B 0.95, C 0.90).")} {d.rules.note}</> : "…"}</Notice>
      {!d ? <Skeleton className="h-48" /> : <>
        <section className="space-y-4"><div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-2xl text-forest-900">{t("My pools")}</h2><Button variant="ghost" icon={<Plus className="size-4" />} onClick={() => setStarting(!starting)}>{t("Start a pool")}</Button></div>
          {starting && <Card><PoolForm initial={{ crop: "Tomato", quantity_kg: "", quality: "B", min_price: "" }} busy={busy === "new"} cta={t("Start pool")} onSubmit={(f) => run("new", () => api("/pools", { body: { crop: f.crop, quantity_kg: f.quantity_kg, quality: f.quality, min_price: f.min_price } }), t("Pool started — nearby farmers can now join")).then(() => setStarting(false))} /></Card>}
          {!d.mine.length ? <Card><Empty title={t("You are not in a pool yet")} hint={t("Join a nearby pool below or start your own.")} /></Card> : d.mine.map((p: any) => (
            <PoolCard key={p.id} p={p}>
              {p.status === "OPEN" && p.is_lead && <Button disabled={!p.truckload_reached || p.member_count < 2} loading={busy === `l${p.id}`} icon={<ArrowRight className="size-4" />} onClick={() => run(`l${p.id}`, () => api(`/pools/${p.id}/list`, { method: "POST" }), t("Pool listed as one lot"))}>{t("Lock and list as one lot")}</Button>}
              {p.status === "OPEN" && !p.is_lead && <Button variant="ghost" loading={busy === `v${p.id}`} onClick={() => run(`v${p.id}`, () => api(`/pools/${p.id}/leave`, { method: "POST" }), t("You left the pool"))}>{t("Leave pool")}</Button>}
              {p.status === "OPEN" && p.is_lead && <Button variant="ghost" loading={busy === `c${p.id}`} onClick={() => run(`c${p.id}`, () => api(`/pools/${p.id}/cancel`, { method: "POST" }), t("Pool cancelled"))}>{t("Cancel pool")}</Button>}
              {p.listing_id && <Link href={`/listings/${p.listing_id}`}><Button variant="ghost">{t("Open the pooled lot")}</Button></Link>}
              {p.status === "OPEN" && p.is_lead && !p.truckload_reached && <span className="text-xs text-ink-3">{t("Needs")} {kg(Number(p.min_kg) - Number(p.total_kg))} {t("more and at least 2 farmers")}</span>}
            </PoolCard>))}
        </section>
        <section className="space-y-4"><h2 className="text-2xl text-forest-900">{t("Pools near you")}</h2>
          {!d.nearby.length ? <Card><Empty title={t("No open pools within range")} hint={t("Start one — farmers near you will see it here.")} /></Card> : d.nearby.map((p: any) => (
            <PoolCard key={p.id} p={p}>
              {joining === p.id ? <div className="w-full"><PoolForm lockCrop initial={{ crop: p.crop, quantity_kg: "", quality: "B", min_price: "" }} busy={busy === `j${p.id}`} cta={t("Confirm: join this pool")}
                onSubmit={(f) => run(`j${p.id}`, () => api(`/pools/${p.id}/join`, { body: { quantity_kg: f.quantity_kg, quality: f.quality, min_price: f.min_price } }), t("You joined the pool")).then(() => setJoining(null))} /></div>
                : <Button onClick={() => setJoining(p.id)}>{t("Join this pool")}</Button>}
            </PoolCard>))}
        </section></>}
      {node}
    </div>
  );
}
