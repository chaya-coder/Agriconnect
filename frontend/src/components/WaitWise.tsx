"use client";
import { useEffect, useState } from "react";
import { Hourglass, CloudRain, CheckCircle2, Clock3, Split } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Card, Label, Notice, cx } from "./ui";

// WaitWise: "accept now or wait?" — numbers come from the backend (PriceNet + FairDeal); this component only presents them.
export function WaitWise({ listingId, refreshKey }: { listingId: number; refreshKey: number }) {
  const { t } = useI18n();
  const [d, setD] = useState<any>(null);
  const [urgency, setUrgency] = useState(0.3);
  const [state, setState] = useState<"load" | "none" | "ok" | "err">("load");
  useEffect(() => {
    const id = setTimeout(() => {
      api<any>(`/listings/${listingId}/waitwise?urgency=${urgency}`).then((r) => { setD(r); setState("ok"); })
        .catch((e) => setState(e.status === 409 ? "none" : "err"));
    }, 300);
    return () => clearTimeout(id);
  }, [listingId, refreshKey, urgency]);
  if (state === "none" || state === "err") return null;
  if (!d) return null;
  const tone = d.action === "ACCEPT" ? "ok" : d.action === "SPLIT" ? "info" : "warn";
  const Icon = d.action === "ACCEPT" ? CheckCircle2 : d.action === "SPLIT" ? Split : Clock3;
  const head = d.action === "ACCEPT" ? t("Accept the best bid") : d.action === "SPLIT" ? t("Sell part now, keep part for later") : t("Waiting may pay");
  const best = d.best_wait;
  return (
    <Card className="!p-0 overflow-hidden" >
      <div className="bg-amber-600/95 p-5 text-forest-950 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2"><div className="flex items-center gap-2"><Hourglass className="size-5" aria-hidden /><h2 className="text-2xl">WaitWise</h2></div><Label kind="Estimate" /></div>
        <p className="mt-1 text-forest-950">{t("Accept the best bid now, or hold the produce and sell later? Estimated from the price forecast, spoilage and rain.")}</p>
      </div>
      <div className="space-y-5 p-5 sm:p-6">
        <Notice tone={tone as any} title={head}><span className="inline-flex items-start gap-2"><Icon className="mt-0.5 size-4 shrink-0" aria-hidden /><span>{d.reason}</span></span></Notice>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-2xl border-2 border-forest-600 bg-forest-50 p-4"><p className="text-sm font-semibold text-forest-900">{t("Accept now")}</p><p className="font-display text-3xl tabular-nums text-forest-900">{inr(d.net_now)}<span className="text-base text-ink-3"> /{t("qtl")}</span></p><p className="text-sm text-ink-2">{t("You keep (FairDeal net)")} · {d.best_bid.buyer}</p></div>
          {best && <div className="rounded-2xl border border-line bg-white p-4"><p className="text-sm font-semibold text-ink-2">{t("Best case: wait")} {best.days} {t("days")}</p><p className="font-display text-3xl tabular-nums">{inr(best.expected_net)}<span className="text-base text-ink-3"> /{t("qtl")}</span></p>
            <p className="text-sm text-ink-2">{inr(best.low)} – {inr(best.high)} · {Math.round(best.chance_beats_now * 100)}% {t("chance it beats today")}</p></div>}
        </div>
        <div className="rounded-2xl bg-paper-2/70 p-4">
          <label htmlFor="urg" className="flex flex-wrap items-center justify-between gap-2 text-sm font-semibold">{t("How soon do you need the money?")}<span className="font-normal text-ink-3">{urgency < 0.34 ? t("I can wait") : urgency < 0.67 ? t("Some hurry") : t("I need cash soon")}</span></label>
          <input id="urg" type="range" min={0} max={1} step={0.1} value={urgency} onChange={(e) => setUrgency(Number(e.target.value))} className="mt-2 w-full accent-forest-700" />
        </div>
        {!!d.options?.length && <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("If you wait")}><table className="w-full min-w-[22rem] text-sm"><caption className="mb-1 text-start font-semibold">{t("If you wait")}</caption>
          <thead><tr className="text-ink-3"><th className="text-start font-semibold">{t("Days")}</th><th className="text-end font-semibold">{t("Expected net")}</th><th className="text-end font-semibold">{t("Change")}</th><th className="text-end font-semibold">{t("Spoilage")}</th><th className="text-end font-semibold">{t("Beats today")}</th></tr></thead>
          <tbody>{d.options.map((o: any) => <tr key={o.days} className={cx("border-t border-line", best && o.days === best.days && "font-semibold")}><td>{o.days}</td><td className="text-end tabular-nums">{inr(o.expected_net)}</td><td className="text-end tabular-nums">{o.gain_pct > 0 ? "+" : ""}{o.gain_pct}%</td><td className="text-end tabular-nums">{o.spoilage_pct}%</td><td className="text-end tabular-nums">{Math.round(o.chance_beats_now * 100)}%</td></tr>)}</tbody></table></div>}
        <ul className="space-y-1 text-xs text-ink-3">
          {d.forecast && <li>{t("Price outlook")}: {d.forecast.shown}{d.forecast.beats_baseline ? "" : ` (${t("PriceNet did not beat the naive baseline here, so the baseline is shown")})`} · {d.market} · {d.forecast.data_label}</li>}
          <li className="flex items-center gap-1"><CloudRain className="size-3.5" aria-hidden />{d.rain_source}{d.rain_days_next_7 !== null && d.rain_days_next_7 !== undefined ? ` · ~${d.rain_days_next_7} ${t("rainy days expected in the next 7")}` : ""}</li>
          <li>{d.assumptions.note} ({t("spoilage")} {d.assumptions.spoilage_per_day_pct}%/{t("day")}, {t("storage")} ₹{d.assumptions.storage_per_qtl_day}/{t("qtl")}/{t("day")}). {t("Not guaranteed income.")}</li>
        </ul>
      </div>
    </Card>
  );
}
