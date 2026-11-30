"use client";
import Link from "next/link";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, BadgeIndianRupee, Mic, Languages, Gavel, ShieldCheck, TrendingDown, Truck } from "lucide-react";
import { useAuth, homeFor } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { LANGS } from "@/lib/langs";
import { Eyebrow, Label } from "@/components/ui";

export default function Landing() {
  const { user } = useAuth();
  const { t } = useI18n();
  const router = useRouter();
  useEffect(() => { if (user) router.replace(homeFor(user)); }, [user, router]);

  return (
    <div className="space-y-24">
      {/* Hero */}
      <section className="grid items-center gap-12 lg:grid-cols-[1.05fr_.95fr] pt-4">
        <div className="rise">
          <Eyebrow>{t("Free for every farmer · No commission agents")}</Eyebrow>
          <h1 className="mt-4 text-5xl sm:text-6xl font-semibold leading-[1.05] text-forest-900">
            {t("The highest bid is not always the")} <em className="not-italic text-amber-600 underline decoration-amber-500/40 decoration-4 underline-offset-8">{t("best deal")}</em>.
          </h1>
          <p className="mt-6 max-w-xl text-lg text-ink-2">{t("List your crop, let verified buyers compete in a live bidding room, and see what you will really take home after transport and handling — in your own language, by voice.")}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/register" className="inline-flex min-h-14 items-center gap-2 rounded-xl bg-forest-700 px-6 text-lg font-semibold text-white shadow-soft hover:bg-forest-800">{t("I am a farmer — start free")}<ArrowRight className="size-5 rtl-flip" aria-hidden /></Link>
            <Link href="/register?role=buyer" className="inline-flex min-h-14 items-center rounded-xl border border-line bg-white px-6 text-lg font-semibold text-forest-900 hover:bg-paper-2">{t("I am a buyer")}</Link>
          </div>
          <p className="mt-4 text-sm text-ink-3">{t("Mobile number and OTP only. No fees, no subscription.")}</p>
        </div>

        {/* FairDeal specimen */}
        <div className="relative rise" style={{ animationDelay: ".12s" }}>
          <div className="absolute -inset-4 -z-10 rounded-[36px] bg-gradient-to-br from-forest-100 to-amber-100 opacity-70 blur-2xl" aria-hidden />
          <div className="rounded-[28px] border border-line bg-white p-6 shadow-lift">
            <div className="flex items-center justify-between">
              <p className="font-display text-xl text-forest-900">{t("Tomato · 1,000 kg")}</p>
              <Label kind="Estimate" />
            </div>
            <p className="mt-1 text-sm text-ink-3">{t("Example only — shows how FairDeal ranks two bids")}</p>
            <div className="mt-5 space-y-3">
              <div className="rounded-2xl border border-line bg-paper p-4">
                <div className="flex items-center justify-between"><span className="font-semibold">{t("Nashik AgroFoods")}</span><span className="text-sm text-ink-3">{t("Highest price")} #1</span></div>
                <p className="font-display text-3xl tabular-nums">₹2,300<span className="text-base text-ink-3"> /qtl</span></p>
                <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-2"><Truck className="size-4" aria-hidden />{t("You deliver · 340 km")} · −₹510 {t("transport")}</p>
                <p className="mt-2 text-sm">{t("You keep about")} <b className="tabular-nums">₹1,790</b> {t("per quintal")}</p>
              </div>
              <div className="relative rounded-2xl border-2 border-forest-600 bg-forest-50 p-4">
                <span className="absolute -top-3 start-4 inline-flex items-center gap-1 rounded-full bg-forest-700 px-3 py-0.5 text-xs font-bold text-white"><TrendingDown className="size-3.5 rotate-180" aria-hidden />{t("FairDeal: best for you")}</span>
                <div className="flex items-center justify-between"><span className="font-semibold">{t("Davangere Traders")}</span><span className="text-sm text-ink-3">{t("Price rank")} #2</span></div>
                <p className="font-display text-3xl tabular-nums">₹2,100<span className="text-base text-ink-3"> /qtl</span></p>
                <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-2"><Truck className="size-4" aria-hidden />{t("Buyer picks up")} · ₹0 {t("transport")}</p>
                <p className="mt-2 text-sm">{t("You keep about")} <b className="tabular-nums text-forest-800">₹2,090</b> {t("per quintal")} <span className="font-semibold text-forest-700">(+₹300)</span></p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section>
        <div className="max-w-2xl"><Eyebrow>{t("How it works")}</Eyebrow><h2 className="mt-2 text-4xl text-forest-900">{t("From field to payment in four steps")}</h2></div>
        <ol className="mt-10 grid gap-6 md:grid-cols-4">
          {[
            [Mic, "Say or type what you grow", "Speak in your language. KrishiSathi prepares the listing; you confirm it."],
            [Gavel, "Buyers bid live", "Verified buyers raise bids in a transparent order book you can watch."],
            [BadgeIndianRupee, "Compare, then accept", "FairDeal shows what each bid really leaves you. Accept one, reject the rest."],
            [ShieldCheck, "Paid through the platform", "The buyer pays from their wallet. You earn loyalty points on every completed sale."],
          ].map(([I, h, p], i) => { const Icon = I as typeof Mic; return (
            <li key={i} className="relative rounded-[20px] border border-line bg-white p-6 shadow-soft">
              <span className="font-display text-5xl text-forest-100 absolute end-5 top-3 select-none" aria-hidden>{i + 1}</span>
              <span className="grid size-11 place-items-center rounded-2xl bg-forest-50 text-forest-700"><Icon className="size-5" aria-hidden /></span>
              <h3 className="mt-4 text-xl text-forest-900">{t(h as string)}</h3><p className="mt-1.5 text-ink-2">{t(p as string)}</p>
            </li>); })}
        </ol>
      </section>

      {/* Languages */}
      <section className="rounded-[32px] bg-forest-900 px-6 py-12 text-white sm:px-12 relative overflow-hidden grain">
        <div className="flex items-center gap-3 text-amber-500"><Languages className="size-6" aria-hidden /><Eyebrow>{t("22 scheduled languages + English")}</Eyebrow></div>
        <h2 className="mt-3 max-w-2xl text-4xl">{t("Speak. Listen. Trade. In the language you think in.")}</h2>
        <p className="mt-3 max-w-2xl text-forest-200">{t("Every language can be selected today. Voice support depends on your browser; the app tells you plainly where speech is not available.")}</p>
        <div className="mt-8 flex flex-wrap gap-2">
          {LANGS.map((l) => <span key={l.code} lang={l.code} className="rounded-full border border-white/15 bg-white/5 px-3.5 py-1.5 text-[15px]">{l.native}</span>)}
        </div>
      </section>
    </div>
  );
}
