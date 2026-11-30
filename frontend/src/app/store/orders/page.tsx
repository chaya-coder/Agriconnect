"use client";
import { PackageOpen } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, PageTitle, Skeleton, StatusBadge, cx, useAsync, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";

export default function Page() { return <Guard><Orders /></Guard>; }
function Orders() {
  const { t } = useI18n();
  const q = useAsync(() => api<any[]>("/store/orders"), []);
  const { toast, node } = useToast();
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  return (
    <div className="mx-auto max-w-3xl">
      <PageTitle title={t("My orders")} sub={t("Track every purchase and see your history.")} />
      {q.loading ? <Skeleton className="h-40" /> : !q.data?.length ? <Empty icon={<PackageOpen className="size-6" />} title={t("No orders yet")} hint={t("Orders you place in the store show up here.")} /> :
        <ul className="space-y-4">{q.data.map((o) => { const idx = o.tracking.indexOf(o.status); return (
          <li key={o.id}><Card><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-display text-2xl text-forest-900">{o.product} <span className="text-ink-3">× {o.qty}</span></p><p className="text-sm text-ink-3">#{o.id} · {new Date(o.created_at).toLocaleDateString("en-IN")} · {o.payment === "COD" ? t("Pay on delivery") : t("Wallet")}</p></div><div className="text-end"><p className="font-display text-2xl tabular-nums">{inr(o.total)}</p><StatusBadge s={o.status} /></div></div>
            {o.status !== "CANCELLED" ? <ol className="mt-5 grid grid-cols-4 gap-1" aria-label={t("Tracking")}>{o.tracking.map((s: string, i: number) => <li key={s} className="text-center"><div className={cx("mx-auto h-1.5 rounded-full", i <= idx ? "bg-forest-600" : "bg-line")} /><p className={cx("mt-1.5 text-xs font-semibold", i <= idx ? "text-forest-800" : "text-ink-3")}>{t(s[0] + s.slice(1).toLowerCase())}</p></li>)}</ol> : null}
            <div className="mt-3 flex flex-wrap gap-2 text-xs">{Number(o.farmer_discount) > 0 && <Badge tone="green">{t("Farmer discount")} −{inr(o.farmer_discount)}</Badge>}{Number(o.offer_discount) > 0 && <Badge tone="amber">{t("Company offer")} −{inr(o.offer_discount)}</Badge>}{o.points_used > 0 && <Badge tone="green">{o.points_used} {t("points used")}</Badge>}</div>
            {o.status === "PLACED" && <Button className="mt-4" variant="ghost" size="sm" onClick={async () => { try { await api(`/store/orders/${o.id}/cancel`, { body: {} }); toast(t("Order cancelled")); q.reload(); } catch (e: any) { toast(e.message, "error"); } }}>{t("Cancel order")}</Button>}
          </Card></li>); })}</ul>}
      {node}
    </div>
  );
}
