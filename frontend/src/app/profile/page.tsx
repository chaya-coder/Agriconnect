"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { LocateFixed, Check } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { CROPS, PLACES } from "@/lib/places";
import { Button, Card, Field, Input, PageTitle, Select, Textarea, Notice, cx, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";

export default function Profile() {
  return <Guard roles={["farmer"]}><Form /></Guard>;
}

function Form() {
  const { t } = useI18n();
  const { user, refresh } = useAuth();
  const router = useRouter();
  const { toast, node } = useToast();
  const [f, setF] = useState({ name: "", place: "", crops: [] as string[], farm_acres: "", farming_details: "" });
  const [coords, setCoords] = useState<{ lat?: number; lon?: number }>({});
  const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  useEffect(() => { if (user) { setF({ name: user.name, place: user.district, crops: user.crops ?? [], farm_acres: user.farm_acres ? String(user.farm_acres) : "", farming_details: user.farming_details ?? "" }); setCoords({ lat: user.lat, lon: user.lon }); } }, [user]);
  const place = PLACES.find((p) => p.name === f.place);
  const toggle = (c: string) => setF({ ...f, crops: f.crops.includes(c) ? f.crops.filter((x) => x !== c) : [...f.crops, c] });
  const locate = () => navigator.geolocation?.getCurrentPosition((p) => { setCoords({ lat: p.coords.latitude, lon: p.coords.longitude }); toast(t("Location captured")); }, () => toast(t("Could not get location. Pick your district instead."), "error"));
  const save = async () => {
    setBusy(true); setErr("");
    try {
      const body: any = { name: f.name, crops: f.crops, farm_acres: f.farm_acres ? Number(f.farm_acres) : null, farming_details: f.farming_details };
      if (place) { body.district = place.name; body.state = place.state; body.lat = coords.lat ?? place.lat; body.lon = coords.lon ?? place.lon; }
      const r = await api<{ points_awarded: number }>("/me", { method: "PATCH", body });
      await refresh();
      toast(r.points_awarded ? t("Profile saved. You earned {n} points!", { n: r.points_awarded }) : t("Profile saved"));
      setTimeout(() => router.push("/dashboard"), 900);
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="mx-auto max-w-2xl">
      <PageTitle title={t("Your farm profile")} sub={t("Complete it once to earn 50 reward points and get better market suggestions.")} />
      <Card className="space-y-6">
        <Field label={t("Your name")} id="nm"><Input id="nm" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></Field>
        <Field label={t("Nearest town / district")} id="pl" hint={t("Used to estimate transport distance to buyers")}>
          <div className="flex gap-2">
            <Select id="pl" value={f.place} onChange={(e) => setF({ ...f, place: e.target.value })}><option value="">{t("Choose…")}</option>{PLACES.map((p) => <option key={p.name} value={p.name}>{p.name}, {p.state}</option>)}</Select>
            <Button type="button" variant="soft" onClick={locate} aria-label={t("Use my location")} icon={<LocateFixed className="size-5" />} />
          </div>
        </Field>
        <fieldset>
          <legend className="mb-2 text-sm font-semibold">{t("What do you grow?")}</legend>
          <div className="flex flex-wrap gap-2">
            {CROPS.map((c) => { const on = f.crops.includes(c); return (
              <button type="button" key={c} onClick={() => toggle(c)} aria-pressed={on} className={cx("inline-flex min-h-11 items-center gap-1.5 rounded-full border-2 px-4 font-semibold transition", on ? "border-forest-600 bg-forest-50 text-forest-800" : "border-line bg-white text-ink-2 hover:bg-paper-2")}>
                {on && <Check className="size-4" aria-hidden />}{t(c)}</button>); })}
          </div>
        </fieldset>
        <Field label={t("Farm size (acres)")} id="ac"><Input id="ac" inputMode="decimal" value={f.farm_acres} onChange={(e) => setF({ ...f, farm_acres: e.target.value.replace(/[^\d.]/g, "") })} placeholder="4.5" /></Field>
        <Field label={t("Farming details")} id="fd" hint={t("Irrigation, seasons, organic or not — anything buyers should know")} error={err}><Textarea id="fd" value={f.farming_details} onChange={(e) => setF({ ...f, farming_details: e.target.value })} /></Field>
        <Button size="lg" className="w-full" loading={busy} onClick={save} disabled={!f.name || !f.place || !f.crops.length || !f.farm_acres}>{t("Save profile")}</Button>
      </Card>
      {node}
    </div>
  );
}
