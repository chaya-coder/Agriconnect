"use client";
import { ArcElement, BarElement, CategoryScale, Chart as ChartJS, Filler, Legend, LineElement, LinearScale, PointElement, Tooltip } from "chart.js";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import type { ReactNode } from "react";
import { useI18n } from "@/lib/i18n";
import { Card, Empty } from "./ui";

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, LineElement, PointElement, Tooltip, Legend, Filler);
// Brand palette (never colour alone: legends/labels + the hidden data table carry the same information)
export const PALETTE = ["#1d5a3a", "#d9992b", "#2f5d8a", "#a83a2b", "#6f8f7a", "#8f5a0b", "#4a5a51", "#bcd9c3"];
const GRID = "#e4ddcb";
const fmt = (v: number, money?: boolean) => (money ? "₹" : "") + Number(v).toLocaleString("en-IN", { maximumFractionDigits: 0 });

/** Visually-hidden table so screen-reader users get the same numbers as the chart. */
function DataTable({ caption, labels, series }: { caption: string; labels: string[]; series: { name: string; data: (number | null)[] }[] }) {
  return (
    <div className="sr-only"><table>
      <caption>{caption}</caption>
      <thead><tr><th scope="col"></th>{series.map((s) => <th scope="col" key={s.name}>{s.name}</th>)}</tr></thead>
      <tbody>{labels.map((l, i) => <tr key={l + i}><th scope="row">{l}</th>{series.map((s) => <td key={s.name}>{s.data[i] ?? ""}</td>)}</tr>)}</tbody>
    </table></div>
  );
}

export function ChartCard({ title, sub, children, empty, height = 240 }: { title: string; sub?: string; children: ReactNode; empty?: boolean; height?: number }) {
  const { t } = useI18n();
  return (
    <Card className="!p-5 break-inside-avoid">
      <h3 className="text-lg font-semibold text-forest-900 font-display">{title}</h3>
      {sub && <p className="mb-2 text-xs text-ink-3">{sub}</p>}
      {empty ? <div className="mt-3"><Empty title={t("No data yet")} hint={t("This chart fills in as you use the platform.")} /></div> : <div className="mt-2" style={{ height }}>{children}</div>}
    </Card>
  );
}

type S = { name: string; data: number[]; color?: string };
export function BarChart({ title, labels, series, money, horizontal, stacked, sub }: { title: string; labels: string[]; series: S[]; money?: boolean; horizontal?: boolean; stacked?: boolean; sub?: string }) {
  const empty = !labels.length || series.every((s) => s.data.every((v) => !v));
  return (
    <ChartCard title={title} sub={sub} empty={empty}>
      <Bar role="img" aria-label={`${title}: ${labels.map((l, i) => `${l} ${series.map((s) => fmt(s.data[i], money)).join(" / ")}`).join(", ")}`}
        data={{ labels, datasets: series.map((s, i) => ({ label: s.name, data: s.data, backgroundColor: s.color ?? PALETTE[i % PALETTE.length], borderRadius: 6, maxBarThickness: 38 })) }}
        options={{ indexAxis: horizontal ? "y" : "x", responsive: true, maintainAxisSizeLimit: true, maintainAspectRatio: false, plugins: { legend: { display: series.length > 1, position: "bottom", labels: { usePointStyle: true } }, tooltip: { callbacks: { label: (c: any) => `${c.dataset.label}: ${fmt(c.parsed[horizontal ? "x" : "y"], money)}` } } },
          scales: { x: { stacked, grid: { display: horizontal ? true : false, color: GRID }, ticks: horizontal ? { callback: (v: any) => fmt(Number(v), money) } : {} }, y: { stacked, grid: { color: GRID }, ticks: horizontal ? {} : { callback: (v: any) => fmt(Number(v), money) }, beginAtZero: true } } } as any} />
      <DataTable caption={title} labels={labels} series={series} />
    </ChartCard>
  );
}

export function LineChart({ title, labels, series, money, sub, stepped }: { title: string; labels: string[]; series: S[]; money?: boolean; sub?: string; stepped?: boolean }) {
  const empty = !labels.length || series.every((s) => s.data.every((v) => !v));
  return (
    <ChartCard title={title} sub={sub} empty={empty}>
      <Line role="img" aria-label={`${title}: ${labels.length} points, from ${fmt(series[0]?.data[0] ?? 0, money)} to ${fmt(series[0]?.data[labels.length - 1] ?? 0, money)}`}
        data={{ labels, datasets: series.map((s, i) => ({ label: s.name, data: s.data, borderColor: s.color ?? PALETTE[i % PALETTE.length], backgroundColor: (s.color ?? PALETTE[i % PALETTE.length]) + "22", fill: i === 0, pointRadius: labels.length > 20 ? 0 : 3, borderWidth: 2.5, tension: stepped ? 0 : 0.25, stepped: stepped ? ("before" as const) : false })) }}
        options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: series.length > 1, position: "bottom", labels: { usePointStyle: true } }, tooltip: { callbacks: { label: (c: any) => `${c.dataset.label}: ${fmt(c.parsed.y, money)}` } } },
          scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 7 } }, y: { grid: { color: GRID }, ticks: { callback: (v: any) => fmt(Number(v), money) } } } }} />
      <DataTable caption={title} labels={labels} series={series} />
    </ChartCard>
  );
}

export function DonutChart({ title, data, sub }: { title: string; data: Record<string, number>; sub?: string }) {
  const labels = Object.keys(data), values = Object.values(data);
  const total = values.reduce((a, b) => a + b, 0);
  return (
    <ChartCard title={title} sub={sub} empty={!total}>
      <Doughnut role="img" aria-label={`${title}: ${labels.map((l, i) => `${l} ${values[i]}`).join(", ")}`}
        data={{ labels, datasets: [{ data: values, backgroundColor: labels.map((_, i) => PALETTE[i % PALETTE.length]), borderWidth: 2, borderColor: "#fff" }] }}
        options={{ responsive: true, maintainAspectRatio: false, cutout: "62%", plugins: { legend: { position: "right", labels: { usePointStyle: true, padding: 14, generateLabels: (c: any) => c.data.labels.map((l: string, i: number) => ({ text: `${l} (${values[i]})`, fillStyle: PALETTE[i % PALETTE.length], strokeStyle: "#fff", index: i, pointStyle: "circle" })) } } } }} />
      <DataTable caption={title} labels={labels} series={[{ name: "Count", data: values }]} />
    </ChartCard>
  );
}
