"use client";
import { Chart as ChartJS, LineElement, PointElement, LinearScale, TimeScale, CategoryScale, Tooltip, Legend, Filler } from "chart.js";
import { Line } from "react-chartjs-2";
import { useI18n } from "@/lib/i18n";

ChartJS.register(LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend, Filler);

type P = { t: string; price: number | string; term: string; status: string };
export function BidChart({ series, minPrice }: { series: P[]; minPrice?: number }) {
  const { t } = useI18n();
  if (!series.length) return null;
  const labels = series.map((s) => new Date(s.t).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" }));
  const mk = (term: string, color: string, label: string, dash?: number[]) => ({
    label, data: series.map((s) => (s.term === term ? Number(s.price) : null)), borderColor: color, backgroundColor: color + "22", spanGaps: true,
    stepped: "before" as const, pointRadius: 4, pointHoverRadius: 6, borderWidth: 2.5, borderDash: dash, tension: 0,
  });
  return (
    <div className="h-64">
      <Line role="img" aria-label={t("Chart of bid prices over time, by delivery term")}
        data={{ labels, datasets: [mk("PICKUP", "#1d5a3a", t("Buyer pickup")), mk("DELIVER", "#b7791f", t("Farmer delivers"), [6, 4])] }}
        options={{
          responsive: true, maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
          plugins: { legend: { position: "bottom", labels: { usePointStyle: true, font: { family: "inherit", size: 13 } } }, tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ₹${Number(c.parsed.y).toLocaleString("en-IN")}/qtl` } } },
          scales: { y: { ticks: { callback: (v) => "₹" + Number(v).toLocaleString("en-IN") }, grid: { color: "#e4ddcb" }, suggestedMin: minPrice }, x: { grid: { display: false } } },
        }}
      />
      <div className="sr-only"><table><caption>{t("Bid prices over time, by delivery term")}</caption>
        <thead><tr><th scope="col">{t("Time")}</th><th scope="col">{t("Price")}</th><th scope="col">{t("Delivery term")}</th><th scope="col">{t("Status")}</th></tr></thead>
        <tbody>{series.map((x, i) => <tr key={i}><td>{labels[i]}</td><td>{Number(x.price)}</td><td>{x.term}</td><td>{x.status}</td></tr>)}</tbody></table></div>
    </div>
  );
}
