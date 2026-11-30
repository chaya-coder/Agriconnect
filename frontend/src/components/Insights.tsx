"use client";
import { api, inr } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { ErrorState, Skeleton, Stat, useAsync } from "./ui";
import { BarChart, DonutChart, LineChart } from "./Charts";

const dayLabel = (d: string) => new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const tr = (t: (s: string) => string, o: Record<string, number>) => Object.fromEntries(Object.entries(o).map(([k, v]) => [t(k[0] + k.slice(1).toLowerCase().replace(/_/g, " ")), v]));

export function FarmerInsights() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/analytics/farmer"), []);
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  if (!q.data) return <Skeleton className="h-64" />;
  const d = q.data;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label={t("Gross sales")} value={inr(d.totals.gross_sales)} /><Stat label={t("Sales made")} value={d.totals.transactions} />
        <Stat label={t("Average price / qtl")} value={d.totals.avg_price ? inr(Math.round(d.totals.avg_price)) : "—"} /><Stat label={t("Lots listed")} value={d.totals.listings} />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <BarChart title={t("Bids on my lots (last 14 days)")} labels={d.bids_per_day.map((x: any) => dayLabel(x.date))} series={[{ name: t("Bids"), data: d.bids_per_day.map((x: any) => x.value) }]} />
        <DonutChart title={t("My lots by status")} data={tr(t, d.listings_by_status)} />
        <BarChart title={t("Price I got vs market average (₹ per quintal)")} sub={t("Highest bid for live lots; agreed price for sales. Market average is the latest modal price across markets.")} money
          labels={d.price_vs_market.map((x: any) => x.label)} series={[{ name: t("My price"), data: d.price_vs_market.map((x: any) => x.achieved), color: "#1d5a3a" }, { name: t("Market average"), data: d.price_vs_market.map((x: any) => x.market_avg ?? 0), color: "#d9992b" }]} />
        <LineChart title={t("Reward points over time")} sub={t("Cumulative confirmed and pending points, last 30 days")} labels={d.points_cumulative.map((x: any) => dayLabel(x.date))} series={[{ name: t("Points"), data: d.points_cumulative.map((x: any) => x.value) }]} />
      </div>
      <p className="text-xs text-ink-3">{d.label}</p>
    </div>
  );
}

export function BuyerInsights() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/analytics/buyer"), []);
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  if (!q.data) return <Skeleton className="h-64" />;
  const d = q.data;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3"><Stat label={t("Lots bid on")} value={d.totals.lots_bid_on} /><Stat label={t("Lots won")} value={d.totals.lots_won} /><Stat label={t("Win rate")} value={d.totals.win_rate_pct === null ? "—" : `${d.totals.win_rate_pct}%`} /></div>
      <div className="grid gap-4 lg:grid-cols-2">
        <LineChart title={t("Wallet balance over time")} money stepped labels={d.wallet_balance_series.map((x: any) => dayLabel(x.date))} series={[{ name: t("Balance"), data: d.wallet_balance_series.map((x: any) => x.value) }]} />
        <DonutChart title={t("My bids by outcome")} data={tr(t, d.bids_by_status)} />
        <BarChart title={t("Spend by crop (₹)")} money horizontal labels={Object.keys(d.spend_by_crop).map((c) => t(c))} series={[{ name: t("Spend"), data: Object.values(d.spend_by_crop) as number[] }]} />
      </div>
      <p className="text-xs text-ink-3">{d.label}</p>
    </div>
  );
}

export function AdminInsights() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/analytics/admin"), []);
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  if (!q.data) return <Skeleton className="h-64" />;
  const d = q.data;
  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        <BarChart title={t("Bids per day (14 days)")} labels={d.bids_per_day.map((x: any) => dayLabel(x.date))} series={[{ name: t("Bids"), data: d.bids_per_day.map((x: any) => x.value) }]} />
        <LineChart title={t("Trade value per day (₹)")} money labels={d.trade_value_per_day.map((x: any) => dayLabel(x.date))} series={[{ name: t("Value"), data: d.trade_value_per_day.map((x: any) => x.value) }]} />
        <DonutChart title={t("Users by role")} data={d.users_by_role} />
        <DonutChart title={t("Listings by status")} data={tr(t, d.listings_by_status)} />
        <DonutChart title={t("Transactions by status")} data={tr(t, d.transactions_by_status)} />
        <BarChart title={t("Listed volume by crop (kg)")} horizontal labels={Object.keys(d.volume_kg_by_crop).map((c) => t(c))} series={[{ name: "kg", data: Object.values(d.volume_kg_by_crop) as number[] }]} />
      </div>
      <p className="text-xs text-ink-3">{d.label}</p>
    </div>
  );
}

export function CompanyInsights() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/analytics/company"), []);
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  if (!q.data) return <Skeleton className="h-48" />;
  const d = q.data;
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <BarChart title={t("Revenue by product (₹)")} money horizontal labels={Object.keys(d.revenue_by_product)} series={[{ name: t("Revenue"), data: Object.values(d.revenue_by_product) as number[] }]} />
      <BarChart title={t("Units and points redeemed by product")} labels={Object.keys(d.units_by_product)} series={[{ name: t("Units"), data: Object.values(d.units_by_product) as number[] }, { name: t("Points redeemed"), data: Object.keys(d.units_by_product).map((k) => d.points_redeemed_by_product[k] ?? 0), color: "#d9992b" }]} />
      <DonutChart title={t("Orders by status")} data={tr(t, d.orders_by_status)} />
    </div>
  );
}

export function WalletChart() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/analytics/buyer"), []);
  if (!q.data) return null;
  const d = q.data;
  return <LineChart title={t("Balance over time")} money stepped labels={d.wallet_balance_series.map((x: any) => dayLabel(x.date))} series={[{ name: t("Balance"), data: d.wallet_balance_series.map((x: any) => x.value) }]} />;
}

export function PointsChart() {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/analytics/farmer"), []);
  if (!q.data) return null;
  const d = q.data;
  return <LineChart title={t("Reward points over time")} sub={t("Cumulative confirmed and pending points, last 30 days")} labels={d.points_cumulative.map((x: any) => dayLabel(x.date))} series={[{ name: t("Points"), data: d.points_cumulative.map((x: any) => x.value) }]} />;
}
