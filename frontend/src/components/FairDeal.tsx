"use client";
import { useEffect, useState } from "react";
import { ArrowUpRight, Scale, Truck, Hand, SlidersHorizontal, ShieldCheck, ShieldAlert } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, Field, Input, Label, Notice, cx } from "./ui";

type Row = { bid_id: number; buyer: string; term: string; price: string; quantity_kg: string; gross: string; transport: string; handling: string; other: string;
  net_total: string; net_per_qtl: string; unsold_kg: string; distance_km: string; price_rank: number; net_rank: number; reversal: boolean; accepted?: boolean };

export function FairDeal({ listingId, refreshKey, onAccept, onReject, busyId, editable }: { listingId: number; refreshKey: number; onAccept: (id: number, buyer: string) => void; onReject: (id: number) => void; busyId: number | null; editable: boolean }) {
  const { t } = useI18n();
  const [data, setData] = useState<any>(null);
  const [rate, setRate] = useState("1.5"); const [handling, setHandling] = useState("10"); const [other, setOther] = useState("0");
  const [err, setErr] = useState("");
  const [integ, setInteg] = useState<Record<string, any>>({});
  useEffect(() => { api<any>(`/listings/${listingId}/integrity`).then((d) => setInteg(d.bids ?? {})).catch(() => setInteg({})); }, [listingId, refreshKey]);
  useEffect(() => {
    const id = setTimeout(() => api(`/listings/${listingId}/fairdeal?transport_rate=${rate || 0}&handling=${handling || 0}&other=${other || 0}`).then((d) => { setData(d); setErr(""); }).catch((e) => setErr(e.message)), 250);
    return () => clearTimeout(id);
  }, [listingId, refreshKey, rate, handling, other]);

  if (err) return <Notice tone="error">{err}</Notice>;
  if (!data) return null;
  const rows: Row[] = data.rows;
  return (
    <Card className="!p-0 overflow-hidden">
      <div className="bg-forest-900 p-5 text-white sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2"><div className="flex items-center gap-2"><Scale className="size-5 text-amber-500" aria-hidden /><h2 className="text-2xl">FairDeal</h2></div><Label kind="Estimate" /></div>
        <p className="mt-1 text-forest-200">{t("The highest price may not leave you the most money. This ranks bids by what you keep per quintal after transport and handling.")}</p>
      </div>
      <div className="space-y-5 p-5 sm:p-6">
        {data.closed && <Notice tone="info">{t("This lot is sold. Below is the final comparison of the bids that were open when you accepted one.")}</Notice>}
        {data.insight && <Notice tone="ok" title={t("Price reversal found")}>{data.insight.text}</Notice>}
        {!rows.length ? <Empty title={t("No active bids yet")} hint={t("When buyers bid, FairDeal ranks them here.")} /> : (
          <ul className="space-y-3">
            {rows.map((r) => (
              <li key={r.bid_id} className={cx("rounded-2xl border-2 p-4", r.net_rank === 1 ? "border-forest-600 bg-forest-50" : "border-line bg-white")}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2"><span className="font-display text-xl text-forest-900">{r.buyer}</span>
                      {r.accepted && <Badge tone="blue">{t("Accepted")}</Badge>}
                      {r.net_rank === 1 && <Badge tone="green">{t("Best for you")}</Badge>}
                      {integ[r.bid_id] && (integ[r.bid_id].level === "LOW"
                        ? <span className="inline-flex items-center gap-1 text-xs font-semibold text-forest-700" title={t("TrustShield found no suspicious bidding pattern")}><ShieldCheck className="size-4" aria-hidden />{t("Bid looks genuine")}</span>
                        : <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800" title={integ[r.bid_id].reasons.join("; ")}><ShieldAlert className="size-4" aria-hidden />{t("Check this bid")}</span>)}
                      {integ[r.bid_id] && <span className="text-xs text-ink-3">{integ[r.bid_id].trust_new ? t("New buyer") : `${t("Buyer trust")} ${integ[r.bid_id].trust}/100`}</span>}
                      {r.reversal && <Badge tone="amber">{t("Price rank")} #{r.price_rank} → {t("Net rank")} #{r.net_rank}</Badge>}</div>
                    {integ[r.bid_id] && integ[r.bid_id].level !== "LOW" && <p className="mt-1 text-sm text-amber-800">{t("TrustShield flag")}: {integ[r.bid_id].reasons.join("; ")}. {t("A signal to look closer — not proof.")}</p>}
                    <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-2">
                      <span className="inline-flex items-center gap-1">{r.term === "PICKUP" ? <Hand className="size-4" aria-hidden /> : <Truck className="size-4" aria-hidden />}{r.term === "PICKUP" ? t("Buyer picks up") : t("You deliver")}{r.term === "DELIVER" && ` · ~${Number(r.distance_km).toFixed(0)} km`}</span>
                      <span>{kg(r.quantity_kg)}</span>{Number(r.unsold_kg) > 0 && <span className="font-semibold text-amber-700">{kg(r.unsold_kg)} {t("left unsold")}</span>}</p>
                  </div>
                  <div className="w-full rounded-xl bg-white/70 p-3 sm:w-auto sm:bg-transparent sm:p-0 sm:text-end">
                    <p className="text-xs font-semibold uppercase tracking-wide text-ink-3">{t("You keep (per quintal)")}</p>
                    <p className="font-display text-3xl tabular-nums text-forest-900">{inr(r.net_per_qtl)}</p>
                    <p className="text-sm text-ink-2">{t("Bid price")} {inr(r.price)} · {t("Total net")} <b className="tabular-nums">{inr(r.net_total)}</b></p>
                  </div>
                </div>
                <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 border-t border-line/70 pt-3 text-sm sm:grid-cols-4">
                  <div><dt className="text-ink-3">{t("Gross")}</dt><dd className="tabular-nums">{inr(r.gross)}</dd></div>
                  <div><dt className="text-ink-3">{t("Transport")}</dt><dd className="tabular-nums">−{inr(r.transport)}</dd></div>
                  <div><dt className="text-ink-3">{t("Handling")}</dt><dd className="tabular-nums">−{inr(r.handling)}</dd></div>
                  <div><dt className="text-ink-3">{t("Other costs")}</dt><dd className="tabular-nums">−{inr(r.other)}</dd></div>
                </dl>
                {editable && <div className="mt-4 flex flex-wrap gap-2">
                  <Button loading={busyId === r.bid_id} onClick={() => onAccept(r.bid_id, r.buyer)} icon={<ArrowUpRight className="size-4" />}>{t("Accept this bid")}</Button>
                  <Button variant="ghost" disabled={busyId === r.bid_id} onClick={() => onReject(r.bid_id)}>{t("Reject")}</Button></div>}
              </li>))}
          </ul>)}

        <details className="rounded-2xl border border-line bg-paper p-4" open>
          <summary className="flex cursor-pointer items-center gap-2 font-semibold"><SlidersHorizontal className="size-4" aria-hidden />{t("What-if: change my cost assumptions")}</summary>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <Field label={t("Transport ₹ / qtl / km")} id="fr"><Input id="fr" inputMode="decimal" value={rate} onChange={(e) => setRate(e.target.value.replace(/[^\d.]/g, ""))} /></Field>
            <Field label={t("Handling ₹ / qtl")} id="fh"><Input id="fh" inputMode="decimal" value={handling} onChange={(e) => setHandling(e.target.value.replace(/[^\d.]/g, ""))} /></Field>
            <Field label={t("Other costs ₹ (total)")} id="fo"><Input id="fo" inputMode="decimal" value={other} onChange={(e) => setOther(e.target.value.replace(/[^\d.]/g, ""))} /></Field>
          </div>
          <p className="mt-3 text-xs text-ink-3">{t("What-if only — nothing is saved and bids are never changed.")}</p>
        </details>
        <p className="text-xs leading-relaxed text-ink-3">{data.assumptions.distance_basis} {data.assumptions.disclaimer} {t("Source")}: {data.source}. {t("Computed")} {new Date(data.computed_at).toLocaleTimeString("en-IN")}.</p>
      </div>
    </Card>
  );
}
