"use client";
import Link from "next/link";
import { Gavel, Wallet, PackageCheck, ShieldCheck } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Button, Card, Empty, Eyebrow, Notice, Skeleton, Stat, StatusBadge, useAsync } from "@/components/ui";
import { Guard } from "@/components/Guard";
import { BuyerInsights } from "@/components/Insights";

export default function Page() { return <Guard roles={["buyer"]}><Buyer /></Guard>; }
function Buyer() {
  const { t } = useI18n();
  const { user } = useAuth();
  const tx = useAsync(() => api<any[]>("/transactions"), []);
  const live = useAsync(() => api<any[]>("/listings"), []);
  const pending = tx.data?.filter((x) => x.status === "PENDING_PAYMENT") ?? [];
  return (
    <div className="space-y-8">
      <div className="rise"><Eyebrow>{user?.buyer_type ? t(user.buyer_type[0].toUpperCase() + user.buyer_type.slice(1)) : ""}</Eyebrow><h1 className="mt-1 text-4xl text-forest-900">{user?.name}</h1></div>
      {!user?.verified && <Notice tone="warn" title={t("Awaiting verification")}>{t("An admin must verify your account before you can bid or chat. You can still browse and add wallet funds.")}</Notice>}
      {user?.verified && <Notice tone="ok"><span className="inline-flex items-center gap-2"><ShieldCheck className="size-4" aria-hidden />{t("Verified buyer")}</span></Notice>}
      <section className="grid grid-cols-2 gap-4 lg:grid-cols-3">
        <Stat tone="green" icon={<Wallet className="size-5" />} label={t("Wallet balance")} value={inr(user?.wallet_balance ?? 0)} sub={<Link href="/wallet" className="underline">{t("Add funds")}</Link>} />
        <Stat icon={<Gavel className="size-5" />} label={t("Awaiting payment")} value={pending.length} />
        <Stat icon={<PackageCheck className="size-5" />} label={t("Completed purchases")} value={tx.data?.filter((x) => x.status === "COMPLETED").length ?? 0} />
      </section>
      <section><div className="mb-4 flex items-center justify-between"><h2 className="text-2xl text-forest-900">{t("Insights")}</h2><Link href="/reports" className="text-sm font-semibold text-forest-700 underline">{t("Open full report")}</Link></div><BuyerInsights /></section>
      <section><h2 className="mb-4 text-2xl text-forest-900">{t("My transactions")}</h2>
        {tx.loading ? <Skeleton className="h-24" /> : !tx.data?.length ? <Empty title={t("No accepted bids yet")} hint={t("When a farmer accepts your bid, you pay here from your wallet.")} action={<Link href="/listings"><Button size="lg">{t("Browse live lots")}</Button></Link>} /> :
          <Card className="!p-0"><ul className="divide-y divide-line">{tx.data.map((x) => <li key={x.id}><Link href={`/transactions/${x.id}`} className="flex flex-wrap items-center justify-between gap-3 p-4 hover:bg-paper"><div><p className="font-semibold">{t(x.crop)} · {kg(x.quantity_kg)}</p><p className="text-sm text-ink-3">{x.farmer}</p></div><div className="flex items-center gap-4"><span className="font-display text-xl tabular-nums">{inr(x.amount)}</span><StatusBadge s={x.status} /></div></Link></li>)}</ul></Card>}</section>
      <section><h2 className="mb-4 text-2xl text-forest-900">{t("Live lots to bid on")}</h2>
        {live.loading ? <Skeleton className="h-24" /> : !live.data?.length ? <Empty title={t("No live lots right now")} /> :
          <ul className="grid gap-3 sm:grid-cols-2">{live.data.slice(0, 6).map((l) => <li key={l.id}><Link href={`/listings/${l.id}`} className="flex items-center justify-between rounded-2xl border border-line bg-white p-4 shadow-soft hover:shadow-lift"><div><p className="font-display text-xl text-forest-900">{t(l.crop)}</p><p className="text-sm text-ink-2">{kg(l.quantity_kg)} · {l.district}</p></div><p className="font-display text-2xl tabular-nums">{inr(l.highest_bid ?? l.expected_price)}</p></Link></li>)}</ul>}</section>
    </div>
  );
}
