"use client";
import { use, useState } from "react";
import Link from "next/link";
import { Check, CircleDot, Gift, Printer, Truck, Wallet } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { fmtDur, useRemaining } from "@/components/Countdown";
import { Button, Card, ErrorState, Label, Modal, Notice, PageTitle, Skeleton, StatusBadge, cx, useAsync, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";

export default function Page({ params }: { params: Promise<{ id: string }> }) { const { id } = use(params); return <Guard><Txn id={Number(id)} /></Guard>; }

const STEPS = ["PENDING_PAYMENT", "PAID", "DISPATCHED", "COMPLETED"];
function Txn({ id }: { id: number }) {
  const { t } = useI18n();
  const { user, refresh } = useAuth();
  const q = useAsync(() => api<any>(`/transactions/${id}`), [id]);
  const { toast, node } = useToast();
  const x = q.data;
  const left = useRemaining(x?.status === "PENDING_PAYMENT" ? x.expires_at : null);
  const [busy, setBusy] = useState(""); const [cancel, setCancel] = useState(false); const [reason, setReason] = useState("");
  const [rate, setRate] = useState(false);
  const run = async (k: string, path: string, body: any, ok: string) => { setBusy(k); try { await api(path, { body }); toast(ok); await q.reload(); refresh(); } catch (e: any) { toast(e.message, "error"); } finally { setBusy(""); } };
  if (q.error) return <ErrorState error={q.error} retry={q.reload} />;
  if (!x) return <Skeleton className="h-96" />;
  const isFarmer = user?.id === x.farmer_id, isBuyer = user?.id === x.buyer_id;
  const idx = STEPS.indexOf(x.status === "REFUNDED" || x.status === "CANCELLED" || x.status === "EXPIRED" ? "PENDING_PAYMENT" : x.status);
  const labels = [t("Awaiting payment"), t("Paid"), t("Dispatched"), t("Completed")];
  const dead = ["CANCELLED", "REFUNDED", "EXPIRED"].includes(x.status);
  const pts = Math.floor(Number(x.amount) / 100);

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageTitle title={`${t("Transaction")} #${x.id}`} sub={`${t(x.crop)} · ${kg(x.quantity_kg)}`} action={<StatusBadge s={x.status} />} />
      <Card>
        <ol className="grid grid-cols-4 gap-2" aria-label={t("Progress")}>{labels.map((l, i) => { const done = !dead && i <= idx; return (
          <li key={l} className="text-center"><div className={cx("mx-auto grid size-10 place-items-center rounded-full border-2", done ? "border-forest-600 bg-forest-600 text-white" : "border-line bg-white text-ink-3")}>{done && i < idx || x.status === "COMPLETED" && i === 3 ? <Check className="size-5" aria-hidden /> : <CircleDot className="size-5" aria-hidden />}</div><p className={cx("mt-1.5 text-xs font-semibold", done ? "text-forest-800" : "text-ink-3")}>{l}</p></li>); })}</ol>
        {dead && <div className="mt-4"><Notice tone="warn" title={t(x.status === "EXPIRED" ? "Expired" : x.status === "REFUNDED" ? "Refunded to buyer wallet" : "Cancelled")}>{x.cancel_reason}</Notice></div>}
      </Card>

      <Card className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-sm text-ink-3">{t("Agreed amount")}</p><p className="font-display text-5xl tabular-nums text-forest-900">{inr(x.amount)}</p></div>
          <div className="text-end text-sm text-ink-2"><p>{inr(x.price)} /qtl × {kg(x.quantity_kg)}</p><p className="inline-flex items-center gap-1"><Truck className="size-4" aria-hidden />{x.term === "PICKUP" ? t("Buyer picks up") : t("Farmer delivers")}</p></div></div>
        <dl className="grid gap-3 border-t border-line pt-4 sm:grid-cols-2"><div><dt className="text-sm text-ink-3">{t("Farmer")}</dt><dd className="font-semibold">{x.farmer}</dd></div><div><dt className="text-sm text-ink-3">{t("Buyer")}</dt><dd className="font-semibold">{x.buyer}</dd></div></dl>

        {isBuyer && x.status === "PENDING_PAYMENT" && <>
          <Notice tone="warn" title={t("Pay within {t}", { t: fmtDur(left) })}>{t("The transaction expires if unpaid for 24 hours.")}</Notice>
          <div className="flex flex-wrap gap-3"><Button size="lg" loading={busy === "pay"} icon={<Wallet className="size-5" />} onClick={() => run("pay", `/transactions/${id}/pay`, {}, t("Paid from wallet"))}>{t("Pay {a} from wallet", { a: inr(x.amount) })}</Button>
            <Link href="/wallet"><Button size="lg" variant="soft">{t("Add funds")}</Button></Link></div></>}
        {isFarmer && x.status === "PAID" && <Button size="lg" loading={busy === "d"} icon={<Truck className="size-5" />} onClick={() => run("d", `/transactions/${id}/dispatch`, {}, t("Marked dispatched"))}>{t("Mark as dispatched / ready")}</Button>}
        {isBuyer && x.status === "DISPATCHED" && <div className="space-y-3"><p className="font-semibold">{t("Did the produce arrive as described?")}</p>
          <div className="flex flex-wrap gap-3"><Button size="lg" loading={busy === "c1"} onClick={() => run("c1", `/transactions/${id}/complete`, { as_described: true }, t("Delivery confirmed"))}>{t("Yes — confirm delivery")}</Button>
            <Button size="lg" variant="ghost" loading={busy === "c0"} onClick={() => run("c0", `/transactions/${id}/complete`, { as_described: false }, t("Delivery confirmed"))}>{t("Received, but not as described")}</Button></div></div>}
        {["PENDING_PAYMENT", "PAID"].includes(x.status) && (isBuyer || isFarmer) && <button onClick={() => setCancel(true)} className="text-sm font-semibold text-danger-700 underline">{x.status === "PAID" ? t("Cancel and refund to wallet") : t("Cancel transaction")}</button>}
      </Card>

      {isFarmer && !dead && <Card tone="amber" className="flex items-start gap-4"><Gift className="size-6 shrink-0 text-amber-700" aria-hidden /><div><p className="font-display text-xl text-forest-900">{x.status === "COMPLETED" ? t("{n} points confirmed", { n: pts }) : t("{n} points pending", { n: pts })}</p><p className="text-sm text-ink-2">{x.status === "COMPLETED" ? t("Added to your balance. Redeem them in the store.") : t("1 point per ₹100. Confirmed when the buyer confirms delivery; voided if cancelled.")}</p></div></Card>}
      {x.receipt_no && <Card className="border-dashed"><div className="flex items-center justify-between gap-3"><div><p className="flex items-center gap-2 text-sm text-ink-3"><Printer className="size-4" aria-hidden />{t("Digital receipt")}</p><p className="font-semibold">{x.receipt_no}</p><p className="text-sm text-ink-2">{x.paid_at && new Date(x.paid_at).toLocaleString("en-IN")}</p></div><Label kind="Sandbox" /></div></Card>}

      <Modal open={cancel} onClose={() => setCancel(false)} title={t("Cancel this transaction?")}>
        <p className="text-ink-2">{x.status === "PAID" ? t("The buyer's payment is refunded to their wallet and any pending points are voided.") : t("Pending points are voided.")}</p>
        <input aria-label={t("Reason")} className="mt-4 min-h-12 w-full rounded-xl border border-line px-3" placeholder={t("Reason")} value={reason} onChange={(e) => setReason(e.target.value)} />
        <div className="mt-5 flex gap-3"><Button variant="danger" size="lg" className="flex-1" loading={busy === "x"} disabled={reason.length < 3} onClick={() => { run("x", `/transactions/${id}/cancel`, { reason }, t("Transaction cancelled")); setCancel(false); }}>{t("Confirm cancel")}</Button><Button variant="ghost" size="lg" onClick={() => setCancel(false)}>{t("Keep it")}</Button></div>
      </Modal>
      {node}
    </div>
  );
}
