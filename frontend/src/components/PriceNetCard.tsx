"use client";
import { useEffect, useState } from "react";
import { Line } from "react-chartjs-2";
import { Brain } from "lucide-react";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Card, Label, Notice, Skeleton, cx } from "./ui";

const NAMES: Record<string, string> = { persist: "Last price carried forward", ets: "Damped-trend smoothing", ridge: "Ridge (lags + season)", hgb: "Gradient boosting", chronos: "Chronos-Bolt Tiny (pretrained)" };

// PriceNet: our own price-range model (4+ algorithms stacked). All numbers come from the backend; evidence is measured on REAL Agmarknet history.
export function PriceNetCard({ crop, market }: { crop: string; market: string }) {
  const { t } = useI18n();
  const [d, setD] = useState<any>(null);
  const [ev, setEv] = useState<any>(null);
  useEffect(() => { setD(null); if (market) api(`/pricenet/forecast?crop=${crop}&market=${market}`).then(setD).catch(() => setD({ supported: false, reason: t("Forecast unavailable right now.") })); }, [crop, market]); // eslint-disable-line
  useEffect(() => { api("/pricenet/evidence").then(setEv).catch(() => {}); }, []);
  const s = ev?.summary;
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="flex items-center gap-2 text-2xl text-forest-900"><Brain className="size-5 text-amber-600" aria-hidden />PriceNet <span className="text-base font-normal text-ink-3">· {t("our price-range model")}</span></h2><Label kind="Forecast" /></div>
      <p className="mt-1 text-sm text-ink-2">{t("Four different algorithms predict the next 4 weeks; a learned combination gives the likely range. It is checked against the simple ‘price stays the same’ baseline and the screen says when it does not win.")}</p>
      {!d ? <Skeleton className="mt-4 h-64" /> : !d.supported ? <div className="mt-4"><Notice tone="warn">{d.reason}</Notice></div> : <div className="mt-4 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <div>
          <div className="h-60"><Line role="img" aria-label={t("PriceNet forecast range")} data={{ labels: ["Now", ...d.weeks.map((w: any) => `+${w.h}w`)], datasets: [
            { label: "P90", data: [d.last_price, ...d.weeks.map((w: any) => w.p90)], borderColor: "transparent", backgroundColor: "#d9992b33", fill: "+1", pointRadius: 0 },
            { label: "P10", data: [d.last_price, ...d.weeks.map((w: any) => w.p10)], borderColor: "transparent", pointRadius: 0 },
            { label: "P50", data: [d.last_price, ...d.weeks.map((w: any) => w.p50)], borderColor: "#b7791f", borderDash: [6, 4], pointRadius: 4, borderWidth: 2.5 }] }}
            options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { ticks: { callback: (v) => "₹" + Number(v).toLocaleString("en-IN") }, grid: { color: "#e4ddcb" } }, x: { grid: { display: false } } } }} /></div>
          <table className="sr-only"><caption>{t("PriceNet forecast range")}</caption><thead><tr><th>{t("Week")}</th><th>P10</th><th>P50</th><th>P90</th></tr></thead><tbody>{d.weeks.map((w: any) => <tr key={w.h}><td>+{w.h}</td><td>{Math.round(w.p10)}</td><td>{Math.round(w.p50)}</td><td>{Math.round(w.p90)}</td></tr>)}</tbody></table>
          <p className="mt-2 text-sm"><b>{d.beats_baseline ? t("Showing the PriceNet ensemble") : t("Showing the naive baseline — PriceNet did not beat it here")}</b> · {d.data_label} · {t("band covered")} {Math.round(d.metrics.band_coverage * 100)}% {t("of recent weeks (target 80%)")}</p>
        </div>
        <div>
          <p className="mb-2 text-sm font-semibold">{t("How much each algorithm is trusted")}</p>
          <ul className="space-y-2">{Object.entries(d.weights as Record<string, number>).sort((a, b) => b[1] - a[1]).map(([k, w]) => <li key={k}><div className="flex justify-between text-sm"><span>{NAMES[k] ?? k}</span><span className="tabular-nums">{Math.round(w * 100)}%</span></div><div className="h-2 rounded-full bg-paper-2"><div className="h-2 rounded-full bg-forest-600" style={{ width: `${w * 100}%` }} /></div></li>)}</ul>
          {!d.chronos_used && <p className="mt-2 text-xs text-ink-3">{t("The pretrained Chronos model is not running, so 4 local algorithms were combined.")}</p>}
          <table className="mt-3 w-full text-sm"><caption className="mb-1 text-start font-semibold">{t("Error on weeks it had not seen (MAE, lower is better)")}</caption><tbody>
            <tr className={cx(d.beats_baseline && "font-semibold")}><td>PriceNet</td><td className="text-end tabular-nums">₹{d.metrics.ensemble_mae.toFixed(0)}</td></tr>
            <tr className={cx(!d.beats_baseline && "font-semibold")}><td>{t("Naive baseline")}</td><td className="text-end tabular-nums">₹{d.metrics.naive_mae.toFixed(0)}</td></tr></tbody></table>
        </div></div>}
      {s && <div className="mt-5 rounded-2xl bg-paper-2/70 p-4 text-sm"><p className="flex flex-wrap items-center gap-2 font-semibold">{t("Tested on real government price history")} <Label kind="Historical" /></p>
        <p className="mt-1 text-ink-2">{t("On {n} real Agmarknet rice and wheat price series (2012–2016, weeks it had never seen) PriceNet beat the baseline on {w} of {n}; its range covered {c}% (target 80%). Simple models are often as good — we report that honestly.", { n: s.series, w: s.ensemble_wins_vs_naive, c: Math.round(s.mean_band_coverage * 100) })}</p></div>}
    </Card>
  );
}
