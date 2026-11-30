"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ImagePlus, Mic, X, Info } from "lucide-react";
import { API, api, inr, token } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { CROPS } from "@/lib/places";
import { Button, Card, Field, Input, Notice, PageTitle, Select, Textarea, cx } from "@/components/ui";
import { Guard } from "@/components/Guard";

const ROOT = API.replace(/\/api$/, "");
export default function Page() { return <Guard roles={["farmer"]}><NewListing /></Guard>; }

function NewListing() {
  const { t } = useI18n();
  const { user } = useAuth();
  const router = useRouter();
  const [f, setF] = useState({ crop: "Tomato", quantity_kg: "", quality: "A", harvest_date: "", expected_price: "", min_price: "", description: "", duration_minutes: "60" });
  const [images, setImages] = useState<string[]>([]);
  const [hint, setHint] = useState<{ avg: number; n: number; label: string } | null>(null);
  const [busy, setBusy] = useState(false); const [err, setErr] = useState(""); const [up, setUp] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<any>) => setF({ ...f, [k]: e.target.value });

  useEffect(() => {
    api<any>(`/market/prices?crop=${encodeURIComponent(f.crop)}`).then((r) => {
      const rows = r.rows as any[]; const avg = rows.reduce((a, x) => a + Number(x.modal_price), 0) / rows.length;
      setHint({ avg, n: rows.length, label: rows[0].label });
    }).catch(() => setHint(null));
  }, [f.crop]);

  const upload = async (files: FileList | null) => {
    if (!files) return; setUp(true); setErr("");
    try {
      for (const file of Array.from(files).slice(0, 4 - images.length)) {
        const fd = new FormData(); fd.append("file", file);
        const res = await fetch(`${API}/uploads`, { method: "POST", headers: { Authorization: `Bearer ${token()}` }, body: fd });
        const j = await res.json(); if (!res.ok) throw new Error(j.detail); setImages((x) => [...x, j.url]);
      }
    } catch (e: any) { setErr(e.message); } finally { setUp(false); }
  };

  const submit = async (publish: boolean) => {
    setBusy(true); setErr("");
    try {
      const r = await api<{ id: number }>("/listings", { body: {
        crop: f.crop, quantity_kg: Number(f.quantity_kg), quality: f.quality, harvest_date: f.harvest_date ? new Date(f.harvest_date).toISOString() : null,
        expected_price: Number(f.expected_price), min_price: Number(f.min_price), description: f.description, images, publish, duration_minutes: Number(f.duration_minutes) } });
      router.push(`/listings/${r.id}`);
    } catch (e: any) { setErr(e.message); setBusy(false); }
  };
  const ok = f.quantity_kg && f.expected_price && f.min_price && Number(f.min_price) <= Number(f.expected_price);
  const grades = [["A", "Fresh, uniform, no damage"], ["B", "Good, minor marks"], ["C", "Mixed or older stock"]];

  return (
    <div className="mx-auto max-w-2xl">
      <PageTitle title={t("List your crop")} sub={t("Buyers will compete to give you the best price.")}
        action={<Link href="/agent?intent=list"><Button variant="soft" icon={<Mic className="size-5" />}>{t("Fill by voice")}</Button></Link>} />
      <div className="mb-4"><Notice tone="info">{t("Small lot?")} <Link href="/pools" className="font-semibold underline">{t("Pool with nearby farmers")}</Link> {t("to sell one truckload and get a buyer's best price.")}</Notice></div>
      {!user?.profile_complete && <div className="mb-4"><Notice tone="warn">{t("Tip: complete your profile so your location is attached to the listing.")} <Link href="/profile" className="font-semibold underline">{t("Profile")}</Link></Notice></div>}
      <Card className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t("Crop")} id="c"><Select id="c" value={f.crop} onChange={set("crop")}>{CROPS.map((c) => <option key={c} value={c}>{t(c)}</option>)}</Select></Field>
          <Field label={t("Quantity (kg)")} id="q" hint={t("100 kg = 1 quintal")}><Input id="q" inputMode="decimal" value={f.quantity_kg} onChange={(e) => setF({ ...f, quantity_kg: e.target.value.replace(/[^\d.]/g, "") })} placeholder="1000" /></Field>
        </div>

        <fieldset><legend className="mb-2 text-sm font-semibold">{t("Quality (your own grading)")}</legend>
          <div className="grid gap-2 sm:grid-cols-3">{grades.map(([g, d]) => (
            <button type="button" key={g} aria-pressed={f.quality === g} onClick={() => setF({ ...f, quality: g })} className={cx("rounded-2xl border-2 p-3 text-start transition", f.quality === g ? "border-forest-600 bg-forest-50" : "border-line bg-white hover:bg-paper-2")}>
              <span className="font-display text-2xl text-forest-900">{t("Grade")} {g}</span><span className="block text-sm text-ink-2">{t(d)}</span></button>))}</div>
        </fieldset>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t("Harvest date")} id="h"><Input id="h" type="date" max={new Date().toISOString().slice(0, 10)} value={f.harvest_date} onChange={set("harvest_date")} /></Field>
          <Field label={t("Bidding stays open for")} id="d"><Select id="d" value={f.duration_minutes} onChange={set("duration_minutes")}><option value="5">5 {t("minutes")} (demo)</option><option value="60">1 {t("hour")}</option><option value="360">6 {t("hours")}</option><option value="1440">1 {t("day")}</option><option value="4320">3 {t("days")}</option></Select></Field>
        </div>

        {hint && <Notice tone="info"><span className="flex items-start gap-2"><Info className="size-4 mt-0.5 shrink-0" aria-hidden /><span>{t("Average modal price across {n} markets:", { n: hint.n })} <b>{inr(hint.avg.toFixed(0))}/qtl</b> <span>({hint.label})</span></span></span></Notice>}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t("Expected price (₹ per quintal)")} id="e"><Input id="e" inputMode="decimal" value={f.expected_price} onChange={(e) => setF({ ...f, expected_price: e.target.value.replace(/[^\d.]/g, "") })} placeholder="2500" /></Field>
          <Field label={t("Minimum you will accept (₹ per quintal)")} id="m" hint={t("Bids below this are blocked. Buyers cannot see it.")} error={f.min_price && f.expected_price && Number(f.min_price) > Number(f.expected_price) ? t("Minimum cannot be higher than expected price") : undefined}><Input id="m" inputMode="decimal" value={f.min_price} onChange={(e) => setF({ ...f, min_price: e.target.value.replace(/[^\d.]/g, "") })} placeholder="1800" /></Field>
        </div>

        <div>
          <p className="mb-2 text-sm font-semibold">{t("Photos")} <span className="font-normal text-ink-3">({t("up to 4")})</span></p>
          <div className="flex flex-wrap gap-3">
            {images.map((u) => (<div key={u} className="relative size-24 overflow-hidden rounded-2xl border border-line"><img src={ROOT + u} alt={t("Crop photo")} className="size-full object-cover" />
              <button aria-label={t("Remove photo")} onClick={() => setImages(images.filter((x) => x !== u))} className="absolute end-1 top-1 grid size-7 place-items-center rounded-full bg-white/90"><X className="size-4" /></button></div>))}
            {images.length < 4 && <label className="grid size-24 cursor-pointer place-items-center rounded-2xl border-2 border-dashed border-line bg-paper-2/60 text-ink-2 hover:bg-forest-50 focus-within:ring-4 focus-within:ring-forest-100">
              <span className="grid place-items-center gap-1 text-xs font-semibold"><ImagePlus className="size-6" aria-hidden />{up ? t("Uploading…") : t("Add")}</span>
              <input type="file" accept="image/jpeg,image/png,image/webp" multiple className="sr-only" onChange={(e) => upload(e.target.files)} /></label>}
          </div>
        </div>
        <Field label={t("Notes for buyers")} id="n" error={err}><Textarea id="n" value={f.description} onChange={set("description")} placeholder={t("Variety, packing, pickup place…")} /></Field>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Button size="lg" className="flex-1" loading={busy} disabled={!ok} onClick={() => submit(true)}>{t("Publish & start bidding")}</Button>
          <Button size="lg" variant="ghost" disabled={busy || !ok} onClick={() => submit(false)}>{t("Save as draft")}</Button>
        </div>
      </Card>
    </div>
  );
}
