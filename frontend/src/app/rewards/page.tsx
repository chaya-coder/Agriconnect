"use client";
import Link from "next/link";
import { Gift, Hourglass, Info, ShoppingBag } from "lucide-react";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, Notice, PageTitle, Skeleton, useAsync } from "@/components/ui";
import { Guard } from "@/components/Guard";
import { PointsChart } from "@/components/Insights";

export default function Page() { return <Guard roles={["farmer"]}><Rewards /></Guard>; }
function Rewards() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/rewards"), []);
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  const d = q.data;
  return (
    <div className="space-y-8">
      <PageTitle title={t("Rewards")} sub={t("Earn points for using AgriConnect. Spend them as discounts in the store.")} action={<Link href="/store"><Button icon={<ShoppingBag className="size-5" />}>{t("Open store")}</Button></Link>} />
      {!d ? <Skeleton className="h-40" /> : <>
        <div className="grid gap-4 sm:grid-cols-2">
          <Card tone="green"><p className="flex items-center gap-2 text-forest-200"><Gift className="size-4" aria-hidden />{t("Available points")}</p><p className="font-display text-7xl tabular-nums">{d.balance.available}</p><p className="mt-1 text-forest-200">{d.value}</p></Card>
          <Card tone="amber"><p className="flex items-center gap-2 text-amber-700"><Hourglass className="size-4" aria-hidden />{t("Pending points")}</p><p className="font-display text-7xl tabular-nums text-forest-900">{d.balance.pending}</p><p className="mt-1 text-ink-2">{t("From accepted sales. Confirmed when the buyer confirms delivery; voided if the sale is cancelled or refunded.")}</p></Card>
        </div>
        <Notice tone="info"><span className="flex items-start gap-2"><Info className="mt-0.5 size-4 shrink-0" aria-hidden />{d.note}</span></Notice>
        <PointsChart />
        <section><h2 className="mb-4 text-2xl text-forest-900">{t("How to earn")}</h2>
          <Card className="!p-0"><ul className="divide-y divide-line">{d.rules.map((r: any) => <li key={r.action} className="flex items-center justify-between gap-4 p-4"><div><p className="font-semibold">{t(r.action)}</p><p className="text-sm text-ink-3">{t(r.note)}</p></div><Badge tone="green">+{r.points}</Badge></li>)}</ul></Card></section>
        <section><h2 className="mb-4 text-2xl text-forest-900">{t("Points history")}</h2>
          {!d.history.length ? <Empty title={t("No points yet")} hint={t("Complete your profile or list a crop to earn your first points.")} /> :
            <Card className="!p-0"><ul className="divide-y divide-line">{d.history.map((h: any) => <li key={h.id} className="flex items-center justify-between gap-3 p-4"><div><p className="font-semibold">{h.note || h.kind}</p><p className="text-sm text-ink-3">{new Date(h.created_at).toLocaleString("en-IN")}</p></div>
              <div className="flex items-center gap-3">{h.status !== "CONFIRMED" && <Badge tone={h.status === "PENDING" ? "amber" : "red"}>{h.status === "PENDING" ? t("Pending") : t("Voided")}</Badge>}<span className={`font-display text-2xl tabular-nums ${h.points < 0 ? "text-ink-2" : "text-forest-700"}`}>{h.points > 0 ? "+" : ""}{h.points}</span></div></li>)}</ul></Card>}</section>
      </>}
    </div>
  );
}
