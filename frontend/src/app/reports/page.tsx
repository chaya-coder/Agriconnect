"use client";
import { Download, Printer } from "lucide-react";
import { api, inr, kg } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { AdminInsights, BuyerInsights, CompanyInsights, FarmerInsights } from "@/components/Insights";
import { Button, Card, Label, PageTitle, StatusBadge, useAsync } from "@/components/ui";
import { Guard } from "@/components/Guard";

export default function Page() { return <Guard><Report /></Guard>; }

function Report() {
  const { t } = useI18n();
  const { user } = useAuth();
  const tx = useAsync(() => (user?.role === "company" ? Promise.resolve([]) : api<any[]>(user?.role === "admin" ? "/admin/transactions" : "/transactions")), [user?.role]);
  const csv = () => {
    const rows = [["id", "crop", "farmer", "buyer", "quantity_kg", "price_per_qtl", "amount", "status", "created_at"], ...(tx.data ?? []).map((x) => [x.id, x.crop, x.farmer, x.buyer, x.quantity_kg, x.price, x.amount, x.status, x.created_at])];
    const blob = new Blob([rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\n")], { type: "text/csv" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `agriconnect-${user?.role}-transactions.csv`; a.click(); URL.revokeObjectURL(a.href);
  };
  const title = { farmer: t("My farm report"), buyer: t("My buying report"), admin: t("Platform report"), company: t("Company sales report") }[user?.role ?? "farmer"];
  return (
    <div className="space-y-8">
      <PageTitle title={title} sub={`${user?.name} · ${t("Generated")} ${new Date().toLocaleString("en-IN")}`}
        action={<div className="no-print flex gap-2"><Button variant="soft" icon={<Printer className="size-5" />} onClick={() => window.print()}>{t("Print / Save as PDF")}</Button>{user?.role !== "company" && <Button variant="ghost" icon={<Download className="size-5" />} onClick={csv} disabled={!tx.data?.length}>{t("Download CSV")}</Button>}</div>} />
      <div className="flex flex-wrap gap-2"><Label kind="Live" /><span className="text-sm text-ink-2">{t("Every chart is computed from live database records for your account. Estimates are labelled; nothing here is guaranteed income.")}</span></div>
      {user?.role === "farmer" && <FarmerInsights />}
      {user?.role === "buyer" && <BuyerInsights />}
      {user?.role === "admin" && <AdminInsights />}
      {user?.role === "company" && <CompanyInsights />}
      {user?.role !== "company" && (
        <section aria-labelledby="tt"><h2 id="tt" className="mb-3 text-2xl text-forest-900">{t("Transactions")}</h2>
          <Card className="!p-0 overflow-hidden"><div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("Transactions")}><table className="w-full text-sm"><thead className="bg-paper-2/70 text-ink-2"><tr>{["Transaction", "Parties", "Quantity", "Amount", "Status"].map((h) => <th key={h} className="px-4 py-3 text-start font-semibold">{t(h)}</th>)}</tr></thead>
            <tbody className="divide-y divide-line">{(tx.data ?? []).map((x) => <tr key={x.id}><td className="px-4 py-3">#{x.id} · {t(x.crop)}</td><td className="px-4">{x.farmer} → {x.buyer}</td><td className="px-4 tabular-nums">{kg(x.quantity_kg)}</td><td className="px-4 tabular-nums">{inr(x.amount)}</td><td className="px-4"><StatusBadge s={x.status} /></td></tr>)}
              {!tx.data?.length && <tr><td colSpan={5} className="px-4 py-6 text-center text-ink-3">{t("No transactions yet")}</td></tr>}</tbody></table></div></Card></section>)}
    </div>
  );
}
