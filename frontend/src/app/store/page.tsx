"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { BadgePercent, Columns3, Cog, Droplets, Sprout, Wrench, Check, Sparkles, PackageSearch } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, Field, Input, Modal, Notice, PageTitle, Select, Skeleton, cx, useAsync, useToast } from "@/components/ui";

const CAT: Record<string, [string, any]> = { equipment: ["Equipment", Cog], seed: ["Seeds", Sprout], fertilizer: ["Fertilizers", Droplets], tool: ["Tools", Wrench] };

export default function Store() {
  const { t } = useI18n();
  const { user, refresh } = useAuth();
  const [cat, setCat] = useState(""); const [q, setQ] = useState("");
  const list = useAsync(() => api<any[]>(`/store/products?${cat ? `category=${cat}&` : ""}${q ? `q=${encodeURIComponent(q)}` : ""}`), [cat, q]);
  const rec = useAsync(() => (user?.role === "farmer" ? api<any>("/store/recommend") : Promise.resolve(null)), [user?.id]);
  const [cmp, setCmp] = useState<number[]>([]); const [showCmp, setShowCmp] = useState(false);
  const [buy, setBuy] = useState<any>(null);
  const { toast, node } = useToast();
  const toggle = (id: number) => setCmp((c) => (c.includes(id) ? c.filter((x) => x !== id) : c.length < 3 ? [...c, id] : (toast(t("You can compare up to 3 products"), "error"), c)));
  const canBuy = user && (user.role === "farmer" || user.role === "buyer");

  return (
    <div>
      <PageTitle title={t("Farm store")} sub={t("Seeds, fertilizers, tools and equipment. Registered farmers get exclusive discounts and can use reward points.")}
        action={user && canBuy && <Link href="/store/orders"><Button variant="soft" icon={<PackageSearch className="size-5" />}>{t("My orders")}</Button></Link>} />
      {user?.role === "farmer" && rec.data?.items?.length > 0 && (
        <Card tone="amber" className="mb-8"><p className="flex items-center gap-2 font-display text-xl text-forest-900"><Sparkles className="size-5 text-amber-700" aria-hidden />{t("Recommended for your crops")}</p><p className="text-sm text-ink-2">{rec.data.basis}</p>
          <ul className="mt-3 grid gap-3 sm:grid-cols-3">{rec.data.items.slice(0, 3).map((p: any) => <li key={p.id}><button onClick={() => setBuy(p)} className="w-full rounded-2xl border border-line bg-white p-3 text-start hover:shadow-soft"><p className="font-semibold">{p.name}</p><p className="text-xs text-ink-3">{p.why}</p><p className="mt-1 font-display text-xl tabular-nums">{inr(p.price)}</p></button></li>)}</ul></Card>)}

      <div className="mb-6 flex flex-wrap items-center gap-2">
        {[["", "All"], ...Object.entries(CAT).map(([k, [l]]) => [k, l])].map(([k, l]) => <button key={k} onClick={() => setCat(k)} aria-pressed={cat === k} className={cx("min-h-11 rounded-full border-2 px-4 font-semibold", cat === k ? "border-forest-600 bg-forest-50 text-forest-800" : "border-line bg-white text-ink-2")}>{t(l)}</button>)}
        <Input aria-label={t("Search products")} className="ms-auto max-w-56" placeholder={t("Search products")} value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {list.error ? <ErrorState error={list.error} retry={list.reload} /> : list.loading ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-56" />)}</div> :
        !list.data?.length ? <Empty title={t("No products found")} /> :
          <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{list.data.map((p) => { const Icon = CAT[p.category]?.[1] ?? Cog; const on = cmp.includes(p.id);
            const fp = user?.role === "farmer" ? Number(p.price) * (1 - Number(p.farmer_discount_pct) / 100) * (p.offer ? 1 - Number(p.offer.discount_pct) / 100 : 1) : null;
            return (<li key={p.id}><Card className="flex h-full flex-col !p-5">
              <div className="flex items-start justify-between"><span className="grid size-12 place-items-center rounded-2xl bg-forest-50 text-forest-700"><Icon className="size-6" aria-hidden /></span>{p.offer && <Badge tone="amber"><BadgePercent className="size-3.5" aria-hidden />{Number(p.offer.discount_pct)}% {t("company offer")}</Badge>}</div>
              <h2 className="mt-3 text-xl text-forest-900">{p.name}</h2><p className="text-sm text-ink-3">{p.company}</p>
              <p className="mt-1 text-sm text-ink-2">{t("Suits")}: {p.crops.map((c: string) => t(c)).join(", ")}</p>
              <div className="mt-auto pt-4"><div className="flex items-end gap-2"><p className="font-display text-3xl tabular-nums">{fp ? inr(fp.toFixed(0)) : inr(p.price)}</p>{fp && fp < Number(p.price) && <p className="pb-1 text-sm text-ink-3 line-through tabular-nums">{inr(p.price)}</p>}</div>
                {Number(p.farmer_discount_pct) > 0 && <p className="text-xs font-semibold text-forest-700">{t("Farmer discount")} {Number(p.farmer_discount_pct)}%{user?.role !== "farmer" && ` (${t("registered farmers")})`}</p>}
                <div className="mt-4 flex gap-2"><Button className="flex-1" disabled={!canBuy} onClick={() => setBuy(p)}>{canBuy ? t("Buy") : t("Log in to buy")}</Button>
                  <button onClick={() => toggle(p.id)} aria-pressed={on} aria-label={t("Compare")} className={cx("inline-flex min-h-11 items-center gap-1.5 rounded-xl border-2 px-3 text-sm font-semibold", on ? "border-forest-600 bg-forest-50" : "border-line")}>{on ? <Check className="size-4" aria-hidden /> : <Columns3 className="size-4" aria-hidden />}{t("Compare")}</button></div></div>
            </Card></li>); })}</ul>}

      {cmp.length > 0 && (<div className="fixed inset-x-0 bottom-20 z-30 mx-auto flex max-w-md items-center justify-between gap-3 rounded-2xl bg-forest-900 px-5 py-3 text-white shadow-lift md:bottom-6"><span className="font-semibold">{t("{n} selected to compare", { n: cmp.length })}</span><Button variant="amber" size="sm" disabled={cmp.length < 2} onClick={() => setShowCmp(true)}>{t("Compare now")}</Button></div>)}
      <Compare ids={cmp} open={showCmp} onClose={() => setShowCmp(false)} />
      <BuyModal p={buy} onClose={() => setBuy(null)} onDone={() => { toast(t("Order placed")); setBuy(null); refresh(); list.reload(); }} onError={(m) => toast(m, "error")} />
      {node}
    </div>
  );
}

function Compare({ ids, open, onClose }: { ids: number[]; open: boolean; onClose: () => void }) {
  const { t } = useI18n();
  const q = useAsync(() => (open && ids.length >= 2 ? api<any>(`/store/compare?ids=${ids.join(",")}`) : Promise.resolve(null)), [open, ids.join(",")]);
  return (
    <Modal open={open} onClose={onClose} title={t("Compare products")}>
      {!q.data ? <Skeleton className="h-40" /> : <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("Compare products")}><table className="w-full text-sm"><thead><tr><th className="py-2 pe-3 text-start text-ink-3"></th>{q.data.items.map((p: any) => <th key={p.id} className="px-2 py-2 text-start font-display text-lg text-forest-900">{p.name}</th>)}</tr></thead>
        <tbody className="divide-y divide-line">
          <tr><td className="py-2 pe-3 text-ink-3">{t("Price")}</td>{q.data.items.map((p: any) => <td key={p.id} className="px-2 font-semibold tabular-nums">{inr(p.price)}</td>)}</tr>
          <tr><td className="py-2 pe-3 text-ink-3">{t("Farmer discount")}</td>{q.data.items.map((p: any) => <td key={p.id} className="px-2">{Number(p.farmer_discount_pct)}%</td>)}</tr>
          <tr><td className="py-2 pe-3 text-ink-3">{t("Company offer")}</td>{q.data.items.map((p: any) => <td key={p.id} className="px-2">{p.offer ? `${Number(p.offer.discount_pct)}%` : "—"}</td>)}</tr>
          {q.data.spec_keys.map((k: string) => <tr key={k}><td className="py-2 pe-3 capitalize text-ink-3">{k}</td>{q.data.items.map((p: any) => <td key={p.id} className="px-2">{p.specs[k] ?? "—"}</td>)}</tr>)}
        </tbody></table></div>}
    </Modal>
  );
}

function BuyModal({ p, onClose, onDone, onError }: { p: any; onClose: () => void; onDone: () => void; onError: (m: string) => void }) {
  const { t } = useI18n();
  const { user } = useAuth();
  const [qty, setQty] = useState(1); const [pts, setPts] = useState(0); const [pay, setPay] = useState<"COD" | "WALLET">("COD"); const [addr, setAddr] = useState(""); const [busy, setBusy] = useState(false);
  const q = useAsync(() => (p ? api<any>(`/store/quote?product_id=${p.id}&qty=${qty}&use_points=${pts}`) : Promise.resolve(null)), [p?.id, qty, pts]);
  useEffect(() => { setQty(1); setPts(0); setPay(user?.role === "buyer" ? "WALLET" : "COD"); }, [p?.id, user?.role]);
  const d = q.data;
  const submit = async () => { setBusy(true); try { await api("/store/orders", { body: { product_id: p.id, qty, use_points: d?.points_used ?? 0, payment: pay, address: addr } }); onDone(); } catch (e: any) { onError(e.message); } finally { setBusy(false); } };
  return (
    <Modal open={!!p} onClose={onClose} title={p?.name ?? ""}>
      {d && <div className="space-y-4">
        <Field label={t("Quantity")} id="qy"><Input id="qy" type="number" min={1} max={100} value={qty} onChange={(e) => setQty(Math.max(1, Number(e.target.value)))} /></Field>
        {user?.role === "farmer" && <Field label={t("Use reward points")} id="pt" hint={t("You have {a} points. Up to {c} can be used on this order (20% cap).", { a: d.points_available, c: d.points_cap })}>
          <div className="flex gap-2"><Input id="pt" type="number" min={0} max={d.points_cap} value={pts} onChange={(e) => setPts(Math.max(0, Number(e.target.value)))} /><Button variant="soft" onClick={() => setPts(Math.min(d.points_cap, d.points_available))}>{t("Max")}</Button></div></Field>}
        <Field label={t("Delivery address")} id="ad"><Input id="ad" value={addr} onChange={(e) => setAddr(e.target.value)} placeholder={t("Village, taluk, district, PIN")} /></Field>
        <Field label={t("Payment")} id="pm"><Select id="pm" value={pay} onChange={(e) => setPay(e.target.value as any)}><option value="COD">{t("Pay on delivery")}</option>{user?.role === "buyer" && <option value="WALLET">{t("Wallet (sandbox)")}</option>}</Select></Field>
        <dl className="space-y-1 rounded-2xl bg-paper-2/70 p-4 text-sm"><div className="flex justify-between"><dt>{t("List price")}</dt><dd className="tabular-nums">{inr(d.list_total)}</dd></div>
          {Number(d.farmer_discount) > 0 && <div className="flex justify-between text-forest-700"><dt>{t("Farmer discount")}</dt><dd className="tabular-nums">−{inr(d.farmer_discount)}</dd></div>}
          {Number(d.offer_discount) > 0 && <div className="flex justify-between text-forest-700"><dt>{t("Company offer")}</dt><dd className="tabular-nums">−{inr(d.offer_discount)}</dd></div>}
          {d.points_used > 0 && <div className="flex justify-between text-forest-700"><dt>{t("Reward points")} ({d.points_used})</dt><dd className="tabular-nums">−{inr(d.points_used)}</dd></div>}
          <div className="flex justify-between border-t border-line pt-2 font-display text-2xl"><dt>{t("Total")}</dt><dd className="tabular-nums">{inr(d.total)}</dd></div></dl>
        <p className="text-xs text-ink-3">{d.note}</p>
        <Button size="lg" className="w-full" loading={busy} disabled={addr.length < 5} onClick={submit}>{t("Place order")}</Button></div>}
      {!d && <Skeleton className="h-48" />}
    </Modal>
  );
}
