"use client";
import { useState } from "react";
import { ArrowDownLeft, ArrowUpRight, AlertTriangle, FlaskConical, Plus, Receipt, Undo2 } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Badge, Button, Card, Empty, ErrorState, Input, Label, Modal, Notice, PageTitle, Skeleton, useAsync, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";
import { WalletChart } from "@/components/Insights";

export default function Page() { return <Guard roles={["buyer"]}><Wallet /></Guard>; }

function Wallet() {
  const { t } = useI18n();
  const { refresh } = useAuth();
  const w = useAsync(() => api<any>("/wallet"), []);
  const { toast, node } = useToast();
  const [open, setOpen] = useState(false); const [amt, setAmt] = useState("5000");
  const [stage, setStage] = useState<"form" | "paying" | "done">("form"); const [receipt, setReceipt] = useState<any>(null); const [busy, setBusy] = useState(false);
  const kindMeta: Record<string, [string, any]> = { TOPUP: [t("Added funds"), ArrowDownLeft], PAY_BID: [t("Paid accepted bid"), ArrowUpRight], PAY_ORDER: [t("Paid for order"), ArrowUpRight], REFUND: [t("Refund"), Undo2] };

  const pay = async () => {
    setBusy(true);
    try {
      const i = await api<any>("/wallet/topup", { body: { amount: Number(amt) } });
      setStage("paying"); await new Promise((r) => setTimeout(r, 900));  // sandbox "processing" so the flow is visible
      const r = await api<any>(`/wallet/sandbox/pay/${i.intent_id}`, { method: "POST", body: {} });
      setReceipt(await api(`/wallet/receipt/${r.receipt_no}`)); setStage("done"); w.reload(); refresh();
    } catch (e: any) { toast(e.message, "error"); setStage("form"); } finally { setBusy(false); }
  };
  const close = () => { setOpen(false); setStage("form"); setReceipt(null); };

  if (w.error) return <ErrorState error={w.error} retry={w.reload} />;
  return (
    <div className="mx-auto max-w-3xl">
      <PageTitle title={t("Prepaid wallet")} sub={t("Adding funds is optional. You only need a balance when you pay an accepted bid or buy something.")} />
      <Card tone="green" className="relative overflow-hidden grain">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div><p className="text-forest-200">{t("Available balance")}</p>{w.loading ? <Skeleton className="mt-2 h-12 w-48" /> : <p className="font-display text-6xl tabular-nums">{inr(w.data?.balance)}</p>}
            <div className="mt-3 flex gap-2"><Label kind="Sandbox" />{w.data?.low_balance && <Badge tone="amber"><AlertTriangle className="size-3.5" aria-hidden />{t("Low balance")}</Badge>}</div></div>
          <Button variant="amber" size="lg" icon={<Plus className="size-5" />} onClick={() => setOpen(true)}>{t("Add funds")}</Button>
        </div>
      </Card>
      <Notice tone="info"><span className="mt-0">{w.data?.label ?? ""} · {t("Free build: there is no real payment gateway.")}</span></Notice>

      <div className="mt-6"><WalletChart key={w.data?.history.length} /></div>
      <h2 className="mb-3 mt-8 text-2xl text-forest-900">{t("History")}</h2>
      {w.loading ? <Skeleton className="h-40" /> : !w.data?.history.length ? <Empty title={t("No wallet activity yet")} hint={t("Top-ups, payments and refunds will appear here.")} icon={<Receipt className="size-6" />} /> :
        <Card className="!p-0"><ul className="divide-y divide-line">{w.data.history.map((e: any) => { const [label, I] = kindMeta[e.kind] ?? [e.kind, Receipt]; const pos = Number(e.amount) > 0; return (
          <li key={e.id} className="flex items-center gap-4 p-4"><span className={`grid size-10 place-items-center rounded-full ${pos ? "bg-forest-100 text-forest-700" : "bg-paper-2 text-ink-2"}`}><I className="size-5" aria-hidden /></span>
            <div className="min-w-0 flex-1"><p className="font-semibold">{label}</p><p className="truncate text-sm text-ink-3">{new Date(e.created_at).toLocaleString("en-IN")} · {e.ref}</p></div>
            <div className="text-end"><p className={`font-display text-xl tabular-nums ${pos ? "text-forest-700" : ""}`}>{pos ? "+" : "−"}{inr(Math.abs(Number(e.amount)))}</p><p className="text-xs text-ink-3">{t("Balance")} {inr(e.balance_after)}</p></div></li>); })}</ul></Card>}

      <Modal open={open} onClose={close} title={stage === "done" ? t("Payment successful") : t("Add funds")}>
        {stage === "form" && <div className="space-y-4">
          <Notice tone="warn" title={t("Sandbox payment")}>{t("This simulator moves no real money. It signs and verifies a callback exactly like a gateway would.")}</Notice>
          <div className="flex flex-wrap gap-2">{[1000, 5000, 10000, 25000].map((v) => <button key={v} onClick={() => setAmt(String(v))} className={`min-h-11 rounded-full border-2 px-4 font-semibold ${Number(amt) === v ? "border-forest-600 bg-forest-50" : "border-line"}`}>{inr(v)}</button>)}</div>
          <label className="block text-sm font-semibold" htmlFor="amt">{t("Amount (₹)")}</label><Input id="amt" inputMode="numeric" value={amt} onChange={(e) => setAmt(e.target.value.replace(/\D/g, ""))} />
          <Button size="lg" className="w-full" loading={busy} disabled={!amt || Number(amt) < 1 || Number(amt) > 500000} onClick={pay} icon={<FlaskConical className="size-5" />}>{t("Pay")} {inr(amt)} ({t("sandbox")})</Button></div>}
        {stage === "paying" && <div className="py-10 text-center"><div className="mx-auto mb-4 size-10 animate-spin rounded-full border-4 border-forest-100 border-t-forest-700" /><p className="font-semibold">{t("Verifying signed payment callback…")}</p></div>}
        {stage === "done" && receipt && <div className="space-y-3"><div className="rounded-2xl border border-dashed border-forest-600 bg-forest-50 p-5">
          <p className="text-sm text-ink-2">{t("Digital receipt")}</p><p className="font-display text-3xl tabular-nums">{inr(receipt.amount)}</p><p className="text-sm">{receipt.receipt_no}</p><p className="text-sm text-ink-3">{new Date(receipt.paid_at).toLocaleString("en-IN")} · {receipt.buyer}</p><Label kind="Sandbox" /></div>
          <Button size="lg" className="w-full" onClick={close}>{t("Done")}</Button></div>}
      </Modal>
      {node}
    </div>
  );
}
