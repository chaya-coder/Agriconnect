"use client";
import { useState } from "react";
import { BadgePercent, Gift, PackagePlus, Truck } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, Field, Input, Modal, Notice, PageTitle, Select, Skeleton, Stat, StatusBadge, Textarea, useAsync, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";
import { CompanyInsights } from "@/components/Insights";

export default function Page() { return <Guard roles={["company"]}><Company /></Guard>; }

function Company() {
  const { t } = useI18n();
  const { user } = useAuth();
  const q = useAsync(() => api<any>("/company/dashboard"), []);
  const { toast, node } = useToast();
  const [prod, setProd] = useState(false); const [offer, setOffer] = useState(false);
  const d = q.data;
  const act = async (fn: () => Promise<any>, ok: string) => { try { await fn(); toast(ok); q.reload(); } catch (e: any) { toast(e.message, "error"); } };
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  return (
    <div className="space-y-8">
      <PageTitle title={user?.company_name ?? t("Company")} sub={t("Publish products and company-sponsored offers. Farmers see exclusive discounts and can pay part with reward points.")}
        action={<div className="flex gap-2"><Button variant="soft" icon={<PackagePlus className="size-5" />} onClick={() => setProd(true)} disabled={!d?.verified}>{t("Add product")}</Button><Button icon={<BadgePercent className="size-5" />} onClick={() => setOffer(true)} disabled={!d?.verified || !d?.products.length}>{t("New offer")}</Button></div>} />
      {d && !d.verified && <Notice tone="warn" title={t("Awaiting verification")}>{t("An admin must verify your company before you can publish products and offers.")}</Notice>}
      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label={t("Products")} value={d?.products.length ?? "…"} /><Stat label={t("Active offers")} value={d?.offers.filter((o: any) => o.active).length ?? "…"} />
        <Stat label={t("Orders")} value={d?.orders.length ?? "…"} /><Stat tone="green" icon={<Gift className="size-5" />} label={t("Points redeemed")} value={d?.redemptions.points ?? "…"} sub={d && `${d.redemptions.count} ${t("redemptions")}`} />
      </section>

      <section><h2 className="mb-3 text-2xl text-forest-900">{t("Sales insights")}</h2><CompanyInsights /></section>

      <section><h2 className="mb-3 text-2xl text-forest-900">{t("Offers & discounts")}</h2>
        {!d ? <Skeleton className="h-24" /> : !d.offers.length ? <Empty title={t("No offers yet")} hint={t("Create a discount on one of your products.")} /> :
          <Card className="!p-0"><ul className="divide-y divide-line">{d.offers.map((o: any) => <li key={o.id} className="flex flex-wrap items-center justify-between gap-3 p-4"><div><p className="font-semibold">{o.title}</p><p className="text-sm text-ink-3">{o.product}{o.valid_until && ` · ${t("until")} ${new Date(o.valid_until).toLocaleDateString("en-IN")}`}</p></div>
            <div className="flex items-center gap-3"><Badge tone="amber">{Number(o.discount_pct)}% {t("off")}</Badge><Badge tone={o.active ? "green" : "grey"}>{o.active ? t("Active") : t("Paused")}</Badge><Button size="sm" variant="ghost" onClick={() => act(() => api(`/company/offers/${o.id}/toggle`, { body: {} }), t("Offer updated"))}>{o.active ? t("Pause") : t("Resume")}</Button></div></li>)}</ul></Card>}</section>

      <section><h2 className="mb-3 text-2xl text-forest-900">{t("Products")}</h2>
        {!d ? <Skeleton className="h-24" /> : !d.products.length ? <Empty title={t("No products yet")} /> :
          <Card className="!p-0"><ul className="divide-y divide-line">{d.products.map((p: any) => <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 p-4"><div><p className="font-semibold">{p.name}</p><p className="text-sm text-ink-3 capitalize">{p.category} · {t("stock")} {p.stock}</p></div><div className="text-end"><p className="font-display text-xl tabular-nums">{inr(p.price)}</p><p className="text-xs text-forest-700">{t("Farmer discount")} {Number(p.farmer_discount_pct)}%</p></div></li>)}</ul></Card>}</section>

      <section><h2 className="mb-3 text-2xl text-forest-900">{t("Orders & redemptions")}</h2>
        {!d ? <Skeleton className="h-24" /> : !d.orders.length ? <Empty title={t("No orders yet")} hint={t("Orders from farmers and buyers appear here.")} /> :
          <Card className="!p-0"><ul className="divide-y divide-line">{d.orders.map((o: any) => { const next = ["PLACED", "PACKED", "SHIPPED", "DELIVERED"][["PLACED", "PACKED", "SHIPPED", "DELIVERED"].indexOf(o.status) + 1];
            return <li key={o.id} className="flex flex-wrap items-center justify-between gap-3 p-4"><div><p className="font-semibold">#{o.id} · {o.product} × {o.qty}</p><p className="text-sm text-ink-3">{o.address}{o.points_used > 0 && ` · ${o.points_used} ${t("points redeemed")}`}</p></div>
              <div className="flex items-center gap-3"><span className="font-display text-xl tabular-nums">{inr(o.total)}</span><StatusBadge s={o.status} />{next && o.status !== "CANCELLED" && <Button size="sm" icon={<Truck className="size-4" />} onClick={() => act(() => api(`/company/orders/${o.id}/status?status=${next}`, { body: {} }), t("Status updated"))}>{t("Mark")} {t(next[0] + next.slice(1).toLowerCase())}</Button>}</div></li>; })}</ul></Card>}</section>

      <ProductModal open={prod} onClose={() => setProd(false)} onSaved={() => { setProd(false); toast(t("Product added")); q.reload(); }} onError={(m) => toast(m, "error")} />
      <OfferModal open={offer} products={d?.products ?? []} onClose={() => setOffer(false)} onSaved={() => { setOffer(false); toast(t("Offer published")); q.reload(); }} onError={(m) => toast(m, "error")} />
      {node}
    </div>
  );
}

function ProductModal({ open, onClose, onSaved, onError }: { open: boolean; onClose: () => void; onSaved: () => void; onError: (m: string) => void }) {
  const { t } = useI18n();
  const [f, setF] = useState({ category: "seed", name: "", price: "", farmer_discount_pct: "5", crops: "", description: "", spec: "" }); const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<any>) => setF({ ...f, [k]: e.target.value });
  const save = async () => {
    setBusy(true);
    try {
      const specs: Record<string, string> = {}; f.spec.split("\n").forEach((l) => { const [k, ...v] = l.split(":"); if (k && v.length) specs[k.trim()] = v.join(":").trim(); });
      await api("/company/products", { body: { category: f.category, name: f.name, price: Number(f.price), farmer_discount_pct: Number(f.farmer_discount_pct), crops: f.crops.split(",").map((c) => c.trim()).filter(Boolean), description: f.description, specs } });
      onSaved();
    } catch (e: any) { onError(e.message); } finally { setBusy(false); }
  };
  return (
    <Modal open={open} onClose={onClose} title={t("Add product")}>
      <div className="space-y-3">
        <Field label={t("Category")} id="pc"><Select id="pc" value={f.category} onChange={set("category")}><option value="seed">{t("Seeds")}</option><option value="fertilizer">{t("Fertilizers")}</option><option value="tool">{t("Tools")}</option><option value="equipment">{t("Equipment")}</option></Select></Field>
        <Field label={t("Name")} id="pn"><Input id="pn" value={f.name} onChange={set("name")} /></Field>
        <div className="grid grid-cols-2 gap-3"><Field label={t("Price (₹)")} id="pp"><Input id="pp" inputMode="decimal" value={f.price} onChange={set("price")} /></Field><Field label={t("Farmer discount %")} id="pd"><Input id="pd" inputMode="decimal" value={f.farmer_discount_pct} onChange={set("farmer_discount_pct")} /></Field></div>
        <Field label={t("Suits crops (comma separated)")} id="pcr"><Input id="pcr" value={f.crops} onChange={set("crops")} placeholder="Tomato, Rice" /></Field>
        <Field label={t("Specs (one per line, name: value)")} id="ps"><Textarea id="ps" value={f.spec} onChange={set("spec")} placeholder={"warranty: 1 year\npack: 5 kg"} /></Field>
        <Button size="lg" className="w-full" loading={busy} disabled={!f.name || !f.price} onClick={save}>{t("Save product")}</Button>
      </div>
    </Modal>
  );
}

function OfferModal({ open, products, onClose, onSaved, onError }: { open: boolean; products: any[]; onClose: () => void; onSaved: () => void; onError: (m: string) => void }) {
  const { t } = useI18n();
  const [f, setF] = useState({ product_id: "", title: "", discount_pct: "10", days_valid: "30" }); const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<any>) => setF({ ...f, [k]: e.target.value });
  const save = async () => { setBusy(true); try { await api("/company/offers", { body: { product_id: Number(f.product_id || products[0]?.id), title: f.title, discount_pct: Number(f.discount_pct), days_valid: Number(f.days_valid) } }); onSaved(); } catch (e: any) { onError(e.message); } finally { setBusy(false); } };
  return (
    <Modal open={open} onClose={onClose} title={t("New company-sponsored offer")}>
      <div className="space-y-3">
        <Field label={t("Product")} id="op"><Select id="op" value={f.product_id || products[0]?.id} onChange={set("product_id")}>{products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field>
        <Field label={t("Offer title")} id="ot"><Input id="ot" value={f.title} onChange={set("title")} placeholder={t("Kharif seed festival")} /></Field>
        <div className="grid grid-cols-2 gap-3"><Field label={t("Discount %")} id="od"><Input id="od" inputMode="decimal" value={f.discount_pct} onChange={set("discount_pct")} /></Field><Field label={t("Valid for (days)")} id="ov"><Input id="ov" inputMode="numeric" value={f.days_valid} onChange={set("days_valid")} /></Field></div>
        <Button size="lg" className="w-full" loading={busy} disabled={f.title.length < 3} onClick={save}>{t("Publish offer")}</Button>
      </div>
    </Modal>
  );
}
