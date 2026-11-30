"use client";
import { useState } from "react";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, Label, Notice, Skeleton, cx, useAsync } from "./ui";

const DET: Record<string, string> = { iforest: "Isolation Forest", ocsvm: "One-Class SVM", lof: "Local Outlier Factor", gbm: "Gradient Boosting" };

// TrustShield admin view: AI flags with plain reasons. Flags are for human review, never accusations.
export function TrustShieldPanel({ toast }: { toast: (m: string, kind?: any) => void }) {
  const { t } = useI18n();
  const q = useAsync(() => api<any>("/admin/trustshield"), []);
  const [busy, setBusy] = useState<number | null>(null);
  const review = async (id: number, decision: string) => {
    setBusy(id);
    try { await api(`/admin/trustshield/${id}/review`, { body: { decision, note: "" } }); toast(t("Review saved to the audit log")); q.reload(); } catch (e: any) { toast(e.message, "error"); }
    setBusy(null);
  };
  if (q.error) return <Notice tone="error">{q.error}</Notice>;
  if (!q.data) return <Skeleton className="h-64" />;
  const d = q.data, ev = d.evidence, ens = ev?.detectors_mean_5_splits?.ensemble ?? ev?.detectors?.ensemble;
  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="flex items-center gap-2 text-2xl text-forest-900"><ShieldAlert className="size-5 text-amber-600" aria-hidden />TrustShield <span className="text-base font-normal text-ink-3">· {t("bid-integrity risk queue")}</span></h2><Label kind="AI explanation" /></div>
        <p className="mt-1 text-sm text-ink-2">{t("Four algorithms look at bidding patterns (who bids on whose lots, how often a bidder out-bids itself). A flag needs repeated bids and a plain reason, and it is a signal for you to review — not an accusation.")}</p>
        <p className="mt-2 text-xs text-ink-3">{d.buyers_scored} {t("buyers")} · {d.records_scored} {t("buyer-lot records scored")}</p>
      </Card>
      {!d.queue.length ? <Card><Empty title={t("No buyers flagged")} hint={t("Nobody currently shows a repeated self-outbidding or one-sided bidding pattern.")} /></Card> :
        <ul className="space-y-4">{d.queue.map((r: any) => (
          <li key={r.buyer_id}><Card className={cx("!p-5", r.level === "HIGH" ? "border-2 border-danger-600/60" : "")}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div><p className="font-display text-xl text-forest-900">{r.buyer}</p><p className="text-sm text-ink-2">{r.flagged_lots} {t("of")} {r.lots_bid_on} {t("lots flagged")}</p></div>
              <div className="text-end"><Badge tone={r.level === "HIGH" ? "red" : "amber"}>{r.level === "HIGH" ? t("High risk") : t("Watch")}</Badge><p className="mt-1 font-display text-3xl tabular-nums">{r.risk}<span className="text-base text-ink-3">/100</span></p></div>
            </div>
            <div className="mt-2 h-2 rounded-full bg-paper-2" role="img" aria-label={`${t("Risk")} ${r.risk} / 100`}><div className={cx("h-2 rounded-full", r.level === "HIGH" ? "bg-danger-600" : "bg-amber-500")} style={{ width: `${r.risk}%` }} /></div>
            <ul className="mt-4 space-y-3">{r.lots.map((l: any) => (
              <li key={l.listing_id} className="rounded-xl bg-paper-2/60 p-3 text-sm">
                <p className="font-semibold"><a className="text-forest-700 underline" href={`/listings/${l.listing_id}`}>{t(l.crop)} #{l.listing_id}</a> · {l.bids} {t("bids")} · {t("risk")} {l.risk}</p>
                <ul className="mt-1 list-disc ps-5 text-ink-2">{l.reasons.map((x: string) => <li key={x}>{x}</li>)}</ul>
                <p className="mt-1 text-xs text-ink-3">{Object.entries(l.detectors as Record<string, number>).map(([k, v]) => `${DET[k]} ${Math.round(v * 100)}%`).join(" · ")}</p>
              </li>))}</ul>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {r.review ? <Badge tone="blue">{t("Reviewed")}: {t(r.review.decision)}</Badge> : null}
              <Button variant="ghost" loading={busy === r.buyer_id} onClick={() => review(r.buyer_id, "cleared")}>{t("Mark cleared")}</Button>
              <Button variant="ghost" loading={busy === r.buyer_id} onClick={() => review(r.buyer_id, "watch")}>{t("Keep watching")}</Button>
              <Button variant="ghost" loading={busy === r.buyer_id} onClick={() => review(r.buyer_id, "escalated")}>{t("Escalate")}</Button>
              <span className="text-xs text-ink-3">{t("To act on a bid, use the Bids tab (void with a reason).")}</span>
            </div>
          </Card></li>))}</ul>}
      {ev && <Card><h3 className="flex items-center gap-2 text-xl text-forest-900"><ShieldCheck className="size-5 text-forest-600" aria-hidden />{t("How well does it work?")} <Label kind="Historical" /></h3>
        <p className="mt-1 text-sm text-ink-2">{t("Measured on {n} labelled bidder records from {a} real online auctions it had never seen (UCI Shill Bidding dataset, CC BY 4.0). This is not a measurement of AgriConnect itself.", { n: ev.records.toLocaleString("en-IN"), a: ev.auctions })}</p>
        <div className="mt-3 overflow-x-auto" tabIndex={0} role="region" aria-label={t("Algorithm comparison")}><table className="w-full min-w-[26rem] text-sm"><thead><tr className="text-ink-3"><th className="text-start font-semibold">{t("Algorithm")}</th><th className="text-end font-semibold">ROC-AUC</th><th className="text-end font-semibold">{t("Precision")}</th><th className="text-end font-semibold">{t("Recall")}</th><th className="text-end font-semibold">F1</th></tr></thead><tbody>
          {["iforest", "ocsvm", "lof", "gbm", "ensemble"].map((k) => { const m = (ev.detectors_mean_5_splits ?? ev.detectors)[k]; return <tr key={k} className={cx("border-t border-line", k === "ensemble" && "font-semibold")}><td>{k === "ensemble" ? t("Combined (stacked)") : DET[k]}</td><td className="text-end tabular-nums">{m.roc_auc}</td><td className="text-end tabular-nums">{m.precision}</td><td className="text-end tabular-nums">{m.recall}</td><td className="text-end tabular-nums">{m.f1}</td></tr>; })}</tbody></table></div>
        <p className="mt-3 text-xs text-ink-3">{t("Honest note: on this dataset the supervised model alone scores slightly higher than the combination; the combination also uses detectors that need no labels, which helps with patterns the labelled data does not contain. Real use still needs KYC and human review.")}{ens ? "" : ""}</p></Card>}
    </div>
  );
}
