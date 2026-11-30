"use client";
import { useEffect, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Database, MapPinned, Minus, Sparkles, Users } from "lucide-react";
import { Chart as ChartJS, LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend, Filler } from "chart.js";
import { Line } from "react-chartjs-2";
import { api, inr } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { PriceNetCard } from "@/components/PriceNetCard";
import { useI18n } from "@/lib/i18n";
import { Badge, Card, Empty, ErrorState, Label, Notice, PageTitle, Select, Skeleton, cx, useAsync } from "@/components/ui";

ChartJS.register(LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend, Filler);
const Delta = ({ v }: { v: number | null }) => v === null ? <span>—</span> : <span className={cx("inline-flex items-center gap-0.5 font-semibold tabular-nums", v > 0 ? "text-forest-700" : v < 0 ? "text-danger-700" : "text-ink-3")}>{v > 0 ? <ArrowUpRight className="size-4" aria-hidden /> : v < 0 ? <ArrowDownRight className="size-4" aria-hidden /> : <Minus className="size-4" aria-hidden />}{Math.abs(v)}%</span>;
const lab = (l: string) => (l === "Demo seed" ? "Demo seed" : "Historical");

export default function Market() {
  const { t } = useI18n();
  const { user } = useAuth();
  const crops = useAsync(() => api<string[]>("/market/crops"), []);
  const [crop, setCrop] = useState("Tomato"); const [market, setMarket] = useState("");
  const prices = useAsync(() => api<any>(`/market/prices?crop=${crop}`), [crop]);
  useEffect(() => { if (prices.data && !prices.data.rows.find((r: any) => r.market === market)) setMarket(prices.data.rows[0]?.market ?? ""); }, [prices.data]); // eslint-disable-line
  const hist = useAsync(() => (market ? api<any>(`/market/history?crop=${crop}&market=${market}`) : Promise.resolve(null)), [crop, market]);
  const fc = useAsync(() => (market ? api<any>(`/market/forecast?crop=${crop}&market=${market}`) : Promise.resolve(null)), [crop, market]);
  const dem = useAsync(() => api<any>(`/market/demand?crop=${crop}`), [crop]);
  const rec = useAsync(() => api<any>(`/market/recommend?crop=${crop}${user?.lat ? `&lat=${user.lat}&lon=${user.lon}` : ""}`), [crop, user?.lat]);
  const demo = prices.data?.rows?.[0]?.label === "Demo seed";

  return (
    <div className="space-y-8">
      <PageTitle title={t("Market intelligence")} sub={t("Compare prices across markets, see the trend, and get a forecast with its honest accuracy.")}
        action={<Select aria-label={t("Crop")} className="w-44" value={crop} onChange={(e) => setCrop(e.target.value)}>{(crops.data ?? ["Tomato"]).map((c) => <option key={c} value={c}>{t(c)}</option>)}</Select>} />
      {demo && <Notice tone="warn" title={t("Demo seed data")}>{t("These prices are SYNTHETIC demo data generated for this prototype, not real Agmarknet prices. A real Agmarknet / data.gov.in CSV can be loaded with the included loader.")}</Notice>}

      <section aria-labelledby="pr"><h2 id="pr" className="mb-3 flex items-center gap-2 text-2xl text-forest-900"><Database className="size-5 text-amber-600" aria-hidden />{t("Prices across markets")}</h2>
        {prices.error ? <ErrorState error={prices.error} /> : !prices.data ? <Skeleton className="h-56" /> : (
          <Card className="!p-0 overflow-hidden"><div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("Prices across markets")}><table className="w-full text-sm"><thead className="bg-paper-2/70 text-ink-2"><tr>{["Market", "Modal price (₹/qtl)", "vs 4 weeks", "vs 1 year", "Arrivals (qtl)"].map((h) => <th key={h} className="px-4 py-3 text-start font-semibold">{t(h)}</th>)}</tr></thead>
            <tbody className="divide-y divide-line">{prices.data.rows.map((r: any, i: number) => <tr key={r.market} onClick={() => setMarket(r.market)} className={cx("cursor-pointer hover:bg-paper", market === r.market && "bg-forest-50")}>
              <td className="px-4 py-3 font-semibold">{r.market} <span className="text-ink-3 font-normal">{r.state}</span>{i === 0 && <Badge tone="green">{t("Highest")}</Badge>}</td><td className="px-4 font-display text-xl tabular-nums">{inr(Math.round(Number(r.modal_price)))}</td><td className="px-4"><Delta v={r.change_4w_pct} /></td><td className="px-4"><Delta v={r.change_1y_pct} /></td><td className="px-4 tabular-nums">{Number(r.arrivals_qtl).toLocaleString("en-IN", { maximumFractionDigits: 0 })}</td></tr>)}</tbody></table></div>
            <p className="flex flex-wrap items-center gap-2 border-t border-line p-3 text-xs text-ink-3"><Label kind={lab(prices.data.rows[0].label) as any} />{t("As of")} {new Date(prices.data.as_of).toLocaleDateString("en-IN")} · {t("Source")}: {prices.data.rows[0].source} · {t("Tap a row to chart that market")}</p></Card>)}</section>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card><h2 className="mb-1 text-2xl text-forest-900">{t("Historical vs current")} · {market}</h2>
          {hist.data ? <><p className="mb-3 text-sm text-ink-2">{t("Now")} <b className="tabular-nums">{inr(Math.round(Number(hist.data.current)))}</b>{hist.data.year_ago && <> · {t("a year ago")} <b className="tabular-nums">{inr(Math.round(Number(hist.data.year_ago)))}</b></>}</p>
            <div className="h-64"><Line role="img" aria-label={t("Price history chart")} data={{ labels: hist.data.series.map((s: any) => new Date(s.date).toLocaleDateString("en-IN", { month: "short", year: "2-digit" })), datasets: [{ label: t("Modal price"), data: hist.data.series.map((s: any) => Number(s.price)), borderColor: "#1d5a3a", backgroundColor: "#1d5a3a1a", fill: true, pointRadius: 0, borderWidth: 2.5, tension: .25 }] }} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { maxTicksLimit: 8 }, grid: { display: false } }, y: { ticks: { callback: (v) => "₹" + Number(v).toLocaleString("en-IN") }, grid: { color: "#e4ddcb" } } } }} /></div>
            <div className="mt-2"><Label kind={lab(hist.data.label) as any} /></div></> : <Skeleton className="h-64" />}</Card>

        <Card><h2 className="mb-1 flex items-center gap-2 text-2xl text-forest-900"><Sparkles className="size-5 text-amber-600" aria-hidden />{t("Price forecast")}</h2>
          {!fc.data ? <Skeleton className="h-64" /> : !fc.data.supported ? <Notice tone="warn">{fc.data.reason}</Notice> : <>
            <p className="mb-3 flex flex-wrap items-center gap-2 text-sm text-ink-2"><Label kind="Forecast" />{fc.data.used === "model" ? t("Model beats the naive baseline") : t("Showing the naive baseline")}</p>
            <div className="h-56"><Line role="img" aria-label={t("Forecast chart with uncertainty band")} data={{ labels: fc.data.forecast.map((f: any) => `+${f.step_weeks}w`), datasets: [
              { label: t("High (80%)"), data: fc.data.forecast.map((f: any) => f.high), borderColor: "transparent", backgroundColor: "#d9992b33", fill: "+1", pointRadius: 0 },
              { label: t("Low (80%)"), data: fc.data.forecast.map((f: any) => f.low), borderColor: "transparent", pointRadius: 0 },
              { label: t("Forecast"), data: fc.data.forecast.map((f: any) => f.forecast), borderColor: "#b7791f", borderDash: [6, 4], pointRadius: 4, borderWidth: 2.5 }] }}
              options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { ticks: { callback: (v) => "₹" + Number(v).toLocaleString("en-IN") }, grid: { color: "#e4ddcb" } }, x: { grid: { display: false } } } }} /></div>
            {fc.data.message && <div className="mt-3"><Notice tone="info">{fc.data.message}</Notice></div>}
            <table className="mt-4 w-full text-sm"><caption className="mb-1 text-start font-semibold">{t("Time-ordered validation")} <span className="font-normal text-ink-3">({fc.data.validation})</span></caption><thead><tr className="text-ink-3"><th className="text-start font-semibold"></th><th className="text-end font-semibold">MAE</th><th className="text-end font-semibold">RMSE</th></tr></thead><tbody>
              <tr className={cx(fc.data.used === "model" && "font-semibold")}><td>{t("Model")}</td><td className="text-end tabular-nums">₹{fc.data.metrics.model_mae}</td><td className="text-end tabular-nums">₹{fc.data.metrics.model_rmse}</td></tr>
              <tr className={cx(fc.data.used !== "model" && "font-semibold")}><td>{t("Naive baseline")}</td><td className="text-end tabular-nums">₹{fc.data.metrics.naive_mae}</td><td className="text-end tabular-nums">₹{fc.data.metrics.naive_rmse}</td></tr></tbody></table>
            <p className="mt-3 text-xs text-ink-3">{fc.data.model_name}. {fc.data.interval}. {fc.data.disclaimer}</p></>}</Card>
      </div>

      {market && <PriceNetCard crop={crop} market={market} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card><h2 className="mb-1 flex items-center gap-2 text-2xl text-forest-900"><MapPinned className="size-5 text-amber-600" aria-hidden />{t("Where to sell")}</h2>
          {!rec.data ? <Skeleton className="h-40" /> : <><p className="mb-3 text-sm text-ink-2">{user?.lat ? t("Ranked by price minus estimated transport from your location.") : t("Log in with a profile location to include transport. Showing price only.")}</p>
            <ol className="space-y-2">{rec.data.ranked.slice(0, 5).map((r: any, i: number) => <li key={r.market} className={cx("flex items-center justify-between rounded-xl border px-3 py-2.5", i === 0 ? "border-forest-600 bg-forest-50" : "border-line")}><span><span className="font-semibold">{i + 1}. {r.market}</span>{r.distance_km !== null && <span className="text-sm text-ink-3"> · ~{Number(r.distance_km).toFixed(0)} km</span>}</span><span className="text-end"><span className="font-display text-xl tabular-nums">{inr(r.net_per_qtl)}</span><span className="block text-xs text-ink-3">{t("net per qtl")}</span></span></li>)}</ol>
            <p className="mt-3 text-xs text-ink-3">{rec.data.basis}</p></>}</Card>
        <Card><h2 className="mb-1 flex items-center gap-2 text-2xl text-forest-900"><Users className="size-5 text-amber-600" aria-hidden />{t("Demand trend")}</h2>
          {!dem.data ? <Skeleton className="h-40" /> : <div className="space-y-4">
            <div><p className="text-sm font-semibold">{t("Market arrivals (supply)")}</p><p className="font-display text-4xl tabular-nums">{dem.data.arrivals.recent_4w_vs_prior_4w_pct === null ? "—" : <Delta v={dem.data.arrivals.recent_4w_vs_prior_4w_pct} />}</p><p className="text-sm text-ink-2">{t("last 4 weeks vs the 4 before")} · {dem.data.arrivals.note}</p></div>
            <div className="rounded-2xl bg-paper-2/70 p-4"><p className="flex items-center gap-2 text-sm font-semibold">{t("Platform activity, last 30 days")} <Label kind="Proxy" /></p><p className="mt-1 text-lg tabular-nums">{dem.data.platform_activity_30d.listings} {t("listings")} · {dem.data.platform_activity_30d.bids} {t("bids")} · {dem.data.platform_activity_30d.distinct_bidders} {t("buyers")}</p><p className="mt-1 text-xs text-ink-3">{dem.data.platform_activity_30d.label}</p></div></div>}</Card>
      </div>
    </div>
  );
}
