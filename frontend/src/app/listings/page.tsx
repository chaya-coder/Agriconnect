"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { MapPin, Search, SlidersHorizontal, Timer, Users } from "lucide-react";
import { API, api, inr, kg } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { CROPS, PLACES } from "@/lib/places";
import { Badge, Card, Empty, ErrorState, Field, Input, PageTitle, Select, Skeleton, StatusBadge, cx } from "@/components/ui";
import { Countdown } from "@/components/Countdown";

const ROOT = API.replace(/\/api$/, "");
export default function Page() {
  const { t } = useI18n();
  const [f, setF] = useState({ crop: "", state: "", district: "", min_qty: "", max_qty: "", quality: "", max_price: "", sort: "newest" });
  const [data, setData] = useState<any[] | null>(null); const [err, setErr] = useState(""); const [open, setOpen] = useState(false);
  useEffect(() => {
    const q = new URLSearchParams(); Object.entries(f).forEach(([k, v]) => v && q.set(k, v));
    const id = setTimeout(() => api<any[]>(`/listings?${q}`).then((d) => { setData(d); setErr(""); }).catch((e) => setErr(e.message)), 200);
    return () => clearTimeout(id);
  }, [f]);
  const set = (k: string) => (e: React.ChangeEvent<any>) => setF({ ...f, [k]: e.target.value });
  const states = [...new Set(PLACES.map((p) => p.state))];
  return (
    <div>
      <PageTitle title={t("Fresh from the farm")} sub={t("Live lots from farmers. Search by crop, place, quantity and quality.")} />
      <div className="mb-6 rounded-[20px] border border-line bg-white p-4 shadow-soft">
        <div className="flex flex-wrap gap-3">
          <div className="relative min-w-56 flex-1"><Search className="pointer-events-none absolute start-3.5 top-1/2 size-5 -translate-y-1/2 text-ink-3" aria-hidden />
            <Input aria-label={t("Search crop")} className="ps-11" list="crops" placeholder={t("Search crop, e.g. Tomato")} value={f.crop} onChange={set("crop")} /><datalist id="crops">{CROPS.map((c) => <option key={c} value={c} />)}</datalist></div>
          <Select aria-label={t("State")} className="w-auto" value={f.state} onChange={set("state")}><option value="">{t("All states")}</option>{states.map((s) => <option key={s}>{s}</option>)}</Select>
          <Select aria-label={t("Sort")} className="w-auto" value={f.sort} onChange={set("sort")}><option value="newest">{t("Newest")}</option><option value="price_low">{t("Price: low to high")}</option><option value="price_high">{t("Price: high to low")}</option><option value="qty">{t("Largest quantity")}</option></Select>
          <button onClick={() => setOpen(!open)} aria-expanded={open} className="inline-flex min-h-12 items-center gap-2 rounded-xl border border-line px-4 font-semibold hover:bg-paper-2"><SlidersHorizontal className="size-4" aria-hidden />{t("Filters")}</button>
        </div>
        {open && <div className="mt-4 grid gap-3 border-t border-line pt-4 sm:grid-cols-5">
          <Field label={t("District / town")} id="dt"><Input id="dt" value={f.district} onChange={set("district")} placeholder="Shivamogga" /></Field>
          <Field label={t("Min quantity (kg)")} id="a"><Input id="a" inputMode="numeric" value={f.min_qty} onChange={set("min_qty")} /></Field>
          <Field label={t("Max quantity (kg)")} id="b"><Input id="b" inputMode="numeric" value={f.max_qty} onChange={set("max_qty")} /></Field>
          <Field label={t("Quality")} id="q"><Select id="q" value={f.quality} onChange={set("quality")}><option value="">{t("Any")}</option><option value="A">Grade A</option><option value="B">Grade B</option><option value="C">Grade C</option></Select></Field>
          <Field label={t("Max price (₹/qtl)")} id="mp"><Input id="mp" inputMode="numeric" value={f.max_price} onChange={set("max_price")} /></Field></div>}
      </div>
      {err ? <ErrorState error={err} /> : !data ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-64" />)}</div> :
        !data.length ? <Empty title={t("No lots match")} hint={t("Try removing a filter or searching another crop.")} /> :
          <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{data.map((l) => (
            <li key={l.id}><Link href={`/listings/${l.id}`} className="group block overflow-hidden rounded-[20px] border border-line bg-white shadow-soft transition hover:-translate-y-0.5 hover:shadow-lift">
              <div className="relative h-40 bg-gradient-to-br from-forest-100 to-amber-100">{l.images?.[0] ? <img src={ROOT + l.images[0]} alt={t(l.crop)} className="size-full object-cover" /> : <div className="grid size-full place-items-center font-display text-7xl text-forest-700/30" aria-hidden>{l.crop[0]}</div>}
                <div className="absolute start-3 top-3"><StatusBadge s={l.status} /></div></div>
              <div className="p-5">
                <div className="flex items-start justify-between"><h2 className="text-2xl text-forest-900">{t(l.crop)}</h2><Badge tone="grey">{t("Grade")} {l.quality}</Badge></div>
                <p className="mt-0.5 flex items-center gap-1 text-sm text-ink-2"><MapPin className="size-4" aria-hidden />{l.district}, {l.state} · {kg(l.quantity_kg)}</p>
                <div className="mt-4 flex items-end justify-between"><div><p className="text-xs font-semibold uppercase tracking-wide text-ink-3">{l.highest_bid ? t("Highest bid") : t("Expected")}</p><p className="font-display text-3xl tabular-nums">{inr(l.highest_bid ?? l.expected_price)}<span className="text-sm text-ink-3">/qtl</span></p></div>
                  <div className="text-end text-sm text-ink-2"><p className="flex items-center justify-end gap-1"><Users className="size-4" aria-hidden />{l.bidders}</p>{l.status === "LIVE" && l.ends_at && <p className="flex items-center justify-end gap-1 font-semibold text-amber-700"><Timer className="size-4" aria-hidden /><Countdown to={l.ends_at} /></p>}</div></div>
              </div></Link></li>))}</ul>}
    </div>
  );
}
