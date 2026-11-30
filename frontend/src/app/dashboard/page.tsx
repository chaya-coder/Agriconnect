"use client";
import Link from "next/link";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { Gavel, Gift, Package, Sprout, PlusCircle, UserRoundCheck, Wheat, Timer, ArrowUpRight } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Button, Card, Empty, Eyebrow, Notice, Skeleton, Stat, StatusBadge, useAsync } from "@/components/ui";
import { Guard } from "@/components/Guard";
import { Countdown } from "@/components/Countdown";
import { FarmerInsights } from "@/components/Insights";

export default function Page() { return <Guard roles={["farmer"]}><Suspense><Dash /></Suspense></Guard>; }

function Dash() {
  const { t } = useI18n();
  const { user } = useAuth();
  const welcome = useSearchParams().get("welcome");
  const listings = useAsync(() => api<any[]>("/listings?mine=true"), []);
  const txns = useAsync(() => api<any[]>("/transactions"), []);
  const live = listings.data?.filter((l) => l.status === "LIVE") ?? [];
  const totalBids = listings.data?.reduce((a, l) => a + (l.bidders ?? 0), 0) ?? 0;
  const done = txns.data?.filter((x) => x.status === "COMPLETED").length ?? 0;
  const incomplete = user && !user.profile_complete;

  return (
    <div className="space-y-8">
      <div className="rise">
        <Eyebrow>{welcome ? t("Welcome to AgriConnect") : t("Your farm, your price")}</Eyebrow>
        <h1 className="mt-1 text-4xl text-forest-900">{t("Namaste, {name}", { name: user?.name?.split(" ")[0] ?? "" })}</h1>
      </div>

      {incomplete && (
        <Card tone="amber" className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-4"><span className="grid size-12 place-items-center rounded-2xl bg-amber-100 text-amber-700"><UserRoundCheck className="size-6" aria-hidden /></span>
            <div><p className="font-display text-xl text-forest-900">{t("Complete your profile — earn 50 points")}</p><p className="text-ink-2">{t("Add your place and crops so buyers and KrishiSathi can help you better.")}</p></div></div>
          <Link href="/profile"><Button variant="amber" size="lg">{t("Complete profile")}</Button></Link>
        </Card>)}

      <section aria-label={t("Summary")} className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat tone="green" icon={<Gift className="size-5" />} label={t("Reward points")} value={user?.points?.available ?? 0} sub={user?.points?.pending ? t("+{n} pending", { n: user.points.pending }) : t("Loyalty credits")} />
        <Stat icon={<Sprout className="size-5" />} label={t("Live listings")} value={live.length} />
        <Stat icon={<Gavel className="size-5" />} label={t("Buyers bidding")} value={totalBids} />
        <Stat icon={<Package className="size-5" />} label={t("Completed sales")} value={done} />
      </section>

      <section aria-labelledby="ins">
        <div className="mb-4 flex items-center justify-between"><h2 id="ins" className="text-2xl text-forest-900">{t("Insights")}</h2><Link href="/reports" className="text-sm font-semibold text-forest-700 underline">{t("Open full report")}</Link></div>
        <FarmerInsights />
      </section>

      <section aria-labelledby="ml">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2"><h2 id="ml" className="text-2xl text-forest-900">{t("My listings")}</h2>
          <div className="flex flex-wrap gap-2"><Link href="/pools"><Button variant="ghost">{t("Pool with neighbours")}</Button></Link>
          <Link href="/listings/new"><Button icon={<PlusCircle className="size-5" />}>{t("List new crop")}</Button></Link></div></div>
        {listings.loading ? <div className="space-y-3"><Skeleton className="h-24" /><Skeleton className="h-24" /></div>
          : !listings.data?.length ? <Empty title={t("Nothing listed yet")} hint={t("List your first crop in under a minute — by voice or typing.")} icon={<Wheat className="size-6" />} action={<Link href="/listings/new"><Button size="lg">{t("List my first crop")}</Button></Link>} />
          : <ul className="grid gap-4 md:grid-cols-2">{listings.data.map((l) => (
            <li key={l.id}><Link href={`/listings/${l.id}`} className="group block rounded-[20px] border border-line bg-white p-5 shadow-soft transition hover:shadow-lift hover:-translate-y-0.5">
              <div className="flex items-start justify-between gap-3"><div><p className="font-display text-2xl text-forest-900">{t(l.crop)}</p><p className="text-ink-2">{kg(l.quantity_kg)} · {l.district}</p></div><StatusBadge s={l.status} /></div>
              <div className="mt-4 flex items-end justify-between">
                <div><p className="text-xs font-semibold uppercase tracking-wide text-ink-3">{l.highest_bid ? t("Highest bid") : t("Expected")}</p><p className="font-display text-3xl tabular-nums">{inr(l.highest_bid ?? l.expected_price)}<span className="text-base text-ink-3"> /qtl</span></p></div>
                <div className="text-end text-sm text-ink-2"><p>{l.bidders} {l.bidders === 1 ? t("buyer") : t("buyers")}</p>{l.status === "LIVE" && l.ends_at && <p className="flex items-center justify-end gap-1 font-semibold text-amber-700"><Timer className="size-4" aria-hidden /><Countdown to={l.ends_at} /></p>}</div>
              </div>
              <p className="mt-3 flex items-center gap-1 text-sm font-semibold text-forest-700 opacity-0 transition group-hover:opacity-100">{t("Open bidding room")}<ArrowUpRight className="size-4" aria-hidden /></p>
            </Link></li>))}</ul>}
      </section>

      <section aria-labelledby="tx">
        <h2 id="tx" className="mb-4 text-2xl text-forest-900">{t("Transactions")}</h2>
        {txns.loading ? <Skeleton className="h-20" /> : !txns.data?.length ? <Notice>{t("When you accept a bid, the transaction appears here.")}</Notice> :
          <div className="overflow-hidden rounded-[20px] border border-line bg-white shadow-soft"><ul className="divide-y divide-line">{txns.data.map((x) => (
            <li key={x.id}><Link href={`/transactions/${x.id}`} className="flex flex-wrap items-center justify-between gap-3 p-4 hover:bg-paper">
              <div><p className="font-semibold">{t(x.crop)} · {kg(x.quantity_kg)}</p><p className="text-sm text-ink-3">{t("Buyer")}: {x.buyer}</p></div>
              <div className="flex items-center gap-4"><span className="font-display text-xl tabular-nums">{inr(x.amount)}</span><StatusBadge s={x.status} /></div></Link></li>))}</ul></div>}
      </section>
    </div>
  );
}
