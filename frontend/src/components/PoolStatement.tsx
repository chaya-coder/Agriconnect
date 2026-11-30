"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Users } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { Card, Label, Notice } from "./ui";

// Pooled (KrishiPool) lot: explains the pool and, for member farmers, shows each member's estimated share once sold.
export function PoolStatement({ poolId, status }: { poolId: number; status: string }) {
  const { t } = useI18n();
  const [st, setSt] = useState<any>(null);
  const [member, setMember] = useState(true);
  useEffect(() => { api(`/pools/${poolId}/statement`).then(setSt).catch(() => setMember(false)); }, [poolId, status]);
  return (
    <Card className="!p-5">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="flex items-center gap-2 text-xl text-forest-900"><Users className="size-5 text-forest-600" aria-hidden />{t("KrishiPool lot")}</h2><Link href="/pools" className="text-sm font-semibold text-forest-700 underline">{member ? t("Open pools") : ""}</Link></div>
      <p className="mt-1 text-sm text-ink-2">{t("Several nearby farmers pooled their produce into this one lot. The grade shown is the lowest declared grade.")}</p>
      {member && st && !st.sold && <p className="mt-2 text-sm text-ink-3">{t("Each member will see their share here once the lot sells.")}</p>}
      {member && st?.sold && <div className="mt-3 space-y-2"><div className="flex items-center gap-2"><p className="font-semibold">{t("Each farmer's share")}</p><Label kind="Estimate" /></div>
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("Each farmer's share")}><table className="w-full min-w-[26rem] text-sm"><caption className="sr-only">{t("Each farmer's share")}</caption><thead><tr className="text-ink-3"><th className="text-start font-semibold">{t("Farmer")}</th><th className="text-end font-semibold">{t("Quantity")}</th><th className="text-end font-semibold">{t("Share")}</th><th className="text-end font-semibold">{t("Gross")}</th><th className="text-end font-semibold">{t("Transport + handling")}</th><th className="text-end font-semibold">{t("Net")}</th></tr></thead><tbody>
          {st.shares.map((s: any) => <tr key={s.farmer_id} className="border-t border-line"><td>{s.farmer}</td><td className="text-end tabular-nums">{kg(s.quantity_kg)} · {s.quality}</td><td className="text-end tabular-nums">{s.weight_pct}%</td><td className="text-end tabular-nums">{inr(s.gross)}</td><td className="text-end tabular-nums">−{inr(Number(s.transport) + Number(s.handling))}</td><td className="text-end font-semibold tabular-nums">{inr(s.net)}</td></tr>)}</tbody></table></div>
        <p className="text-xs text-ink-3">{st.basis}</p></div>}
      {!member && status === "SOLD" && <Notice tone="info">{t("The pool lead and members see the split on their own screen.")}</Notice>}
    </Card>
  );
}
