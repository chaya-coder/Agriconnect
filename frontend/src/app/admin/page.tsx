"use client";
import { useState } from "react";
import { BadgeCheck, Ban, EyeOff, Eye, ScrollText, ShieldCheck, Undo2, XCircle } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, Input, Modal, PageTitle, Skeleton, Stat, StatusBadge, cx, useAsync, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";
import { AdminInsights } from "@/components/Insights";
import { TrustShieldPanel } from "@/components/TrustShieldPanel";

export default function Page() { return <Guard roles={["admin"]}><Admin /></Guard>; }
const TABS = ["Overview", "Users", "Listings", "Bids", "Transactions", "TrustShield", "Audit log"] as const;
type Ask = { title: string; run: (reason: string) => Promise<any> | void; needReason: boolean };
type P = { ask: (a: Ask) => void; exec: (fn: () => Promise<any>, ok: string, reload: () => void) => Promise<void> };

function Admin() {
  const { t } = useI18n();
  const [tab, setTab] = useState<(typeof TABS)[number]>("Overview");
  const stats = useAsync(() => api<any>("/admin/stats"), []);
  const { toast, node } = useToast();
  const [ask, setAsk] = useState<Ask | null>(null); const [reason, setReason] = useState("");
  const exec = async (fn: () => Promise<any>, ok: string, reload: () => void) => { try { await fn(); toast(ok); reload(); stats.reload(); } catch (e: any) { toast(e.message, "error"); } };
  const close = () => { setAsk(null); setReason(""); };
  return (
    <div className="space-y-6">
      <PageTitle title={t("Admin dashboard")} sub={t("Verify buyers, moderate listings and bids, manage transactions. Every action is recorded in the audit log.")} />
      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat tone="green" icon={<ShieldCheck className="size-5" />} label={t("Awaiting verification")} value={stats.data?.unverified ?? "…"} />
        <Stat label={t("Farmers / buyers")} value={stats.data ? `${stats.data.farmers} / ${stats.data.buyers}` : "…"} />
        <Stat label={t("Live listings")} value={stats.data?.live ?? "…"} />
        <Stat label={t("Bids / transactions")} value={stats.data ? `${stats.data.bids} / ${stats.data.transactions}` : "…"} />
      </section>
      <div className="flex gap-1 overflow-x-auto rounded-2xl bg-paper-2 p-1.5" role="tablist">
        {TABS.map((x) => <button key={x} role="tab" aria-selected={tab === x} onClick={() => setTab(x)} className={cx("min-h-11 shrink-0 rounded-xl px-4 font-semibold", tab === x ? "bg-white text-forest-800 shadow-soft" : "text-ink-2")}>{t(x)}</button>)}
      </div>
      {tab === "Overview" && <AdminInsights />}
      {tab === "Users" && <Users ask={setAsk} exec={exec} />}
      {tab === "Listings" && <Listings ask={setAsk} exec={exec} />}
      {tab === "Bids" && <Bids ask={setAsk} exec={exec} />}
      {tab === "Transactions" && <Txns ask={setAsk} exec={exec} />}
      {tab === "TrustShield" && <TrustShieldPanel toast={toast} />}
      {tab === "Audit log" && <Audit />}
      <Modal open={!!ask} onClose={close} title={ask?.title ?? ""}>
        {ask?.needReason && <><label className="text-sm font-semibold" htmlFor="rs">{t("Reason (recorded in the audit log, shown to the user)")}</label><Input id="rs" className="mt-1" value={reason} onChange={(e) => setReason(e.target.value)} autoFocus /></>}
        <div className="mt-5 flex gap-3">
          <Button variant="danger" size="lg" className="flex-1" disabled={!!ask?.needReason && reason.trim().length < 3} onClick={async () => { const a = ask!; const r = reason; close(); await a.run(r); }}>{t("Confirm")}</Button>
          <Button variant="ghost" size="lg" onClick={close}>{t("Cancel")}</Button>
        </div>
      </Modal>
      {node}
    </div>
  );
}

function Table({ q, cols, row, empty }: { q: { data: any[] | null; error: string; loading: boolean; reload: () => void }; cols: string[]; row: (r: any) => React.ReactNode; empty: string }) {
  const { t } = useI18n();
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  if (q.loading) return <Skeleton className="h-48" />;
  if (!q.data?.length) return <Empty title={empty} />;
  return <Card className="!p-0"><div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("Data table")}><table className="w-full text-sm"><thead className="bg-paper-2/70 text-ink-2"><tr>{cols.map((c) => <th key={c} className="px-4 py-3 text-start font-semibold">{t(c)}</th>)}</tr></thead><tbody className="divide-y divide-line">{q.data.map(row)}</tbody></table></div></Card>;
}

function Users({ ask, exec }: P) {
  const { t } = useI18n(); const q = useAsync(() => api<any[]>("/admin/users"), []);
  return <Table q={q} empty={t("No users")} cols={["User", "Role", "Status", "Actions"]} row={(u) => (
    <tr key={u.id}>
      <td className="px-4 py-3"><p className="font-semibold">{u.name}</p><p className="text-ink-3">{u.email ?? u.phone}{u.buyer_type && ` · ${u.buyer_type}`}</p></td>
      <td className="px-4 capitalize">{u.role}</td>
      <td className="px-4"><div className="flex flex-wrap gap-1">{u.verified ? <Badge tone="green"><BadgeCheck className="size-3.5" aria-hidden />{t("Verified")}</Badge> : <Badge tone="amber">{t("Unverified")}</Badge>}{u.suspended && <Badge tone="red"><Ban className="size-3.5" aria-hidden />{t("Suspended")}</Badge>}</div></td>
      <td className="px-4"><div className="flex flex-wrap gap-2">
        {!u.verified && u.role !== "farmer" && <Button size="sm" onClick={() => exec(() => api(`/admin/users/${u.id}/verify`, { body: {} }), t("User verified"), q.reload)}>{t("Verify")}</Button>}
        {u.role !== "admin" && (u.suspended
          ? <Button size="sm" variant="soft" onClick={() => exec(() => api(`/admin/users/${u.id}/unsuspend`, { body: {} }), t("Reinstated"), q.reload)}>{t("Unsuspend")}</Button>
          : <Button size="sm" variant="ghost" onClick={() => ask({ title: t("Suspend {n}?", { n: u.name }), needReason: true, run: (r) => exec(() => api(`/admin/users/${u.id}/suspend`, { body: { reason: r } }), t("User suspended"), q.reload) })}>{t("Suspend")}</Button>)}
      </div></td>
    </tr>)} />;
}

function Listings({ ask, exec }: P) {
  const { t } = useI18n(); const q = useAsync(() => api<any[]>("/admin/listings"), []);
  return <Table q={q} empty={t("No listings")} cols={["Listing", "Status", "Highest bid", "Actions"]} row={(l) => (
    <tr key={l.id}>
      <td className="px-4 py-3"><p className="font-semibold">#{l.id} {t(l.crop)} · {kg(l.quantity_kg)}</p><p className="text-ink-3">{l.farmer} · {l.district}</p></td>
      <td className="px-4"><div className="flex gap-1"><StatusBadge s={l.status} />{l.hidden && <Badge tone="red"><EyeOff className="size-3.5" aria-hidden />{t("Hidden")}</Badge>}</div></td>
      <td className="px-4 tabular-nums">{l.highest_bid ? inr(l.highest_bid) : "—"}</td>
      <td className="px-4"><div className="flex flex-wrap gap-2">
        {l.hidden
          ? <Button size="sm" variant="soft" icon={<Eye className="size-4" />} onClick={() => exec(() => api(`/admin/listings/${l.id}/unhide`, { body: {} }), t("Listing visible"), q.reload)}>{t("Unhide")}</Button>
          : <Button size="sm" variant="ghost" icon={<EyeOff className="size-4" />} onClick={() => ask({ title: t("Hide listing #{n}?", { n: l.id }), needReason: true, run: (r) => exec(() => api(`/admin/listings/${l.id}/hide`, { body: { reason: r } }), t("Listing hidden"), q.reload) })}>{t("Hide")}</Button>}
        {!["SOLD", "CANCELLED"].includes(l.status) && <Button size="sm" variant="danger" icon={<XCircle className="size-4" />} onClick={() => ask({ title: t("Cancel listing #{n}?", { n: l.id }), needReason: true, run: (r) => exec(() => api(`/admin/listings/${l.id}/cancel`, { body: { reason: r } }), t("Listing cancelled"), q.reload) })}>{t("Cancel")}</Button>}
      </div></td>
    </tr>)} />;
}

function Bids({ ask, exec }: P) {
  const { t } = useI18n(); const q = useAsync(() => api<any[]>("/admin/bids"), []);
  return <Table q={q} empty={t("No bids")} cols={["Bid", "Buyer", "Price", "Status", "Actions"]} row={(b) => (
    <tr key={b.id}>
      <td className="px-4 py-3">#{b.id} · {t("listing")} #{b.listing_id}</td><td className="px-4">{b.buyer}</td>
      <td className="px-4 tabular-nums">{inr(b.price)} · {kg(b.quantity_kg)}</td><td className="px-4"><StatusBadge s={b.status} /></td>
      <td className="px-4">{b.status === "ACTIVE" && <Button size="sm" variant="danger" icon={<Undo2 className="size-4" />} onClick={() => ask({ title: t("Void bid #{n}?", { n: b.id }), needReason: true, run: (r) => exec(() => api(`/admin/bids/${b.id}/void`, { body: { reason: r } }), t("Bid voided"), q.reload) })}>{t("Void")}</Button>}</td>
    </tr>)} />;
}

function Txns({ ask, exec }: P) {
  const { t } = useI18n(); const q = useAsync(() => api<any[]>("/admin/transactions"), []);
  return <Table q={q} empty={t("No transactions")} cols={["Transaction", "Parties", "Amount", "Status", "Actions"]} row={(x) => (
    <tr key={x.id}>
      <td className="px-4 py-3">#{x.id} · {t(x.crop)}</td><td className="px-4">{x.farmer} → {x.buyer}</td><td className="px-4 tabular-nums">{inr(x.amount)}</td><td className="px-4"><StatusBadge s={x.status} /></td>
      <td className="px-4">{["PENDING_PAYMENT", "PAID"].includes(x.status) && <Button size="sm" variant="danger" onClick={() => ask({ title: x.status === "PAID" ? t("Cancel and refund #{n}?", { n: x.id }) : t("Cancel #{n}?", { n: x.id }), needReason: true, run: (r) => exec(() => api(`/admin/transactions/${x.id}/cancel`, { body: { reason: r } }), t("Transaction cancelled"), q.reload) })}>{x.status === "PAID" ? t("Cancel & refund") : t("Cancel")}</Button>}</td>
    </tr>)} />;
}

function Audit() {
  const { t } = useI18n(); const q = useAsync(() => api<any[]>("/admin/audit"), []);
  return <Table q={q} empty={t("No audit entries yet")} cols={["When", "Actor", "Action", "Target", "Reason"]} row={(a) => (
    <tr key={a.id}>
      <td className="px-4 py-3 whitespace-nowrap text-ink-3"><ScrollText className="me-1 inline size-4" aria-hidden />{new Date(a.created_at).toLocaleString("en-IN")}</td>
      <td className="px-4">{a.actor_id ?? "—"}</td><td className="px-4 font-semibold">{a.action}</td><td className="px-4">{a.target}</td><td className="px-4 text-ink-2">{a.reason}</td>
    </tr>)} />;
}
