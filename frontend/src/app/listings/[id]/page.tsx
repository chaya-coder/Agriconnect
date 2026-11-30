"use client";
import { use, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { MapPin, Calendar, ShieldQuestion, Timer, Wifi, WifiOff, Hand, Truck, Crown, Gavel, MessageSquare, History, Package } from "lucide-react";
import { API, WS, api, inr, kg, token } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { BidChart } from "@/components/BidChart";
import { Chat } from "@/components/Chat";
import { FairDeal } from "@/components/FairDeal";
import { WaitWise } from "@/components/WaitWise";
import { PoolStatement } from "@/components/PoolStatement";
import { fmtDur, useRemaining } from "@/components/Countdown";
import { Badge, Button, Card, Empty, ErrorState, Field, Input, Modal, Notice, Skeleton, StatusBadge, cx, useToast } from "@/components/ui";

const ROOT = API.replace(/\/api$/, "");

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const lid = Number(id);
  const { t } = useI18n();
  const { user } = useAuth();
  const router = useRouter();
  const { toast, node } = useToast();
  const [li, setLi] = useState<any>(null);
  const [book, setBook] = useState<any>(null);
  const [bids, setBids] = useState<any[]>([]);
  const [err, setErr] = useState("");
  const [live, setLive] = useState(false);
  const [rk, setRk] = useState(0);
  const [flash, setFlash] = useState<number | null>(null);
  const seq = useRef(0);
  const isFarmer = user?.id === li?.farmer_id;
  const isBuyer = user?.role === "buyer";

  const load = useCallback(async () => {
    try {
      const l = await api<any>(`/listings/${lid}`); setLi(l);
      if (token()) {
        const b = await api<any>(`/listings/${lid}/book`).catch(() => null); if (b) { setBook(b); seq.current = b.seq; }
        const bl = await api<any[]>(`/listings/${lid}/bids`).catch(() => []); setBids(bl);
      }
      setRk((x) => x + 1);
    } catch (e: any) { setErr(e.message); }
  }, [lid]);
  useEffect(() => { if (user !== undefined) load(); }, [load, user?.id]); // eslint-disable-line

  /* realtime: events carry a sequence number; a gap or reconnect triggers a full refetch */
  useEffect(() => {
    if (!user) return;
    let ws: WebSocket | null = null, closed = false, retry: ReturnType<typeof setTimeout>;
    const connect = () => {
      ws = new WebSocket(`${WS}/ws?token=${token()}&listing=${lid}`);
      ws.onopen = () => { setLive(true); load(); };
      ws.onmessage = (e) => {
        const m = JSON.parse(e.data);
        if (m.type === "hello" || m.type === "notification") return;
        if (m.bid) setFlash(m.bid.id);
        if (m.type === "accepted") toast(t("Sold — the listing is closed."));
        if (m.extended) toast(t("Late bid — the clock was extended by 60 seconds."));
        load();
      };
      ws.onclose = () => { setLive(false); if (!closed) retry = setTimeout(connect, 2000); };
    };
    connect();
    return () => { closed = true; clearTimeout(retry); ws?.close(); };
  }, [user?.id, lid]); // eslint-disable-line

  const remaining = useRemaining(li?.status === "LIVE" ? li.ends_at : null);
  const [accepting, setAccepting] = useState<{ id: number; buyer: string } | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const act = async (fn: () => Promise<any>, ok: string) => { try { await fn(); toast(ok); await load(); } catch (e: any) { toast(e.message, "error"); } finally { setBusyId(null); } };
  const accept = async () => { if (!accepting) return; setBusyId(accepting.id); const tid = await api<any>(`/bids/${accepting.id}/accept`, { method: "POST", body: {} }).catch((e) => { toast(e.message, "error"); return null; }); setAccepting(null); setBusyId(null); if (tid) router.push(`/transactions/${tid.transaction_id}`); };

  if (err) return <ErrorState error={err} retry={load} />;
  if (!li) return <div className="space-y-4"><Skeleton className="h-40" /><Skeleton className="h-72" /></div>;
  const img = li.images?.[0] ? ROOT + li.images[0] : null;
  const closed = !["LIVE"].includes(li.status);
  const showBoard = !["DRAFT", "CANCELLED"].includes(li.status);   // drafts and cancelled lots have no bidding board to show

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card className="!p-0 overflow-hidden">
        <div className="grid md:grid-cols-[18rem_1fr]">
          <div className="relative min-h-48 bg-gradient-to-br from-forest-100 to-amber-100">{img ? <img src={img} alt={t(li.crop)} className="absolute inset-0 size-full object-cover" /> : <div className="absolute inset-0 grid place-items-center font-display text-7xl text-forest-700/30" aria-hidden>{li.crop[0]}</div>}</div>
          <div className="p-6">
            <div className="flex flex-wrap items-center gap-2"><StatusBadge s={li.status} />{li.status === "LIVE" && (<Badge tone={remaining < 60 ? "red" : "amber"}><Timer className="size-3.5" aria-hidden /><span className="tabular-nums" aria-live="off">{fmtDur(remaining)}</span> {t("left")}</Badge>)}
              {user && <span className={cx("inline-flex items-center gap-1 text-xs font-semibold", live ? "text-forest-700" : "text-ink-3")}>{live ? <Wifi className="size-3.5" aria-hidden /> : <WifiOff className="size-3.5" aria-hidden />}{live ? t("Live updates on") : t("Reconnecting…")}</span>}</div>
            <h1 className="mt-2 text-4xl text-forest-900">{t(li.crop)} <span className="text-ink-3">· {kg(li.quantity_kg)}</span></h1>
            <p className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-ink-2">
              <span className="inline-flex items-center gap-1.5"><MapPin className="size-4" aria-hidden />{li.district}, {li.state}</span>
              {li.harvest_date && <span className="inline-flex items-center gap-1.5"><Calendar className="size-4" aria-hidden />{t("Harvested")} {new Date(li.harvest_date).toLocaleDateString("en-IN")}</span>}
              <span className="inline-flex items-center gap-1.5"><ShieldQuestion className="size-4" aria-hidden />{t("Grade")} {li.quality} <span className="text-ink-3">({t("farmer-declared")})</span></span></p>
            <div className="mt-5 flex flex-wrap gap-x-10 gap-y-3">
              <div><p className="text-xs font-semibold uppercase tracking-wide text-ink-3">{t("Expected price")}</p><p className="font-display text-3xl tabular-nums">{inr(li.expected_price)}<span className="text-base text-ink-3">/qtl</span></p></div>
              <div><p className="text-xs font-semibold uppercase tracking-wide text-ink-3">{t("Highest bid")}</p><p className="font-display text-3xl tabular-nums text-forest-700">{li.highest_bid ? inr(li.highest_bid) : "—"}<span className="text-base text-ink-3">/qtl</span></p></div>
              {isFarmer && <div><p className="text-xs font-semibold uppercase tracking-wide text-ink-3">{t("Your minimum")}</p><p className="font-display text-3xl tabular-nums">{inr(li.min_price)}</p></div>}
            </div>
            {li.description && <p className="mt-4 max-w-2xl text-ink-2">{li.description}</p>}
            <p className="mt-2 text-sm text-ink-3">{t("Farmer")}: {li.farmer}</p>
            {isFarmer && li.status === "DRAFT" && <div className="mt-4"><Button onClick={() => act(() => api(`/listings/${lid}/publish`, { body: {} }), t("Listing is live"))}>{t("Publish & start bidding")}</Button></div>}
            {isFarmer && ["SOLD", "UNSOLD", "ENDED"].includes(li.status) && <div className="mt-4"><Button variant="soft" onClick={() => act(async () => { const n = await api<any>(`/listings/${lid}/relist`, { body: {} }); router.push(`/listings/${n.id}`); }, t("Leftover listed again"))}>{t("List leftover again")}</Button></div>}
          </div>
        </div>
      </Card>

      {!user && <Notice tone="info" title={t("Log in to see the live order book")}><Link href="/login" className="font-semibold underline">{t("Log in")}</Link> · <Link href="/register" className="font-semibold underline">{t("Register free")}</Link></Notice>}
      {li.status === "CANCELLED" && <Notice tone="warn" title={t("This listing was cancelled")}>{li.cancel_reason || t("Cancelled before any bids.")}</Notice>}
      {li.status === "DRAFT" && isFarmer && <Notice tone="info" title={t("This listing is a draft")}>{t("Publish it to open live bidding.")}</Notice>}
      {closed && !["DRAFT", "CANCELLED"].includes(li.status) && <Notice tone="warn" title={t("Bidding is closed")}>{li.status === "ENDED" ? t("The farmer can still accept a bid for 24 hours after the end.") : t("This listing is no longer open for new bids.")}</Notice>}

      <div className="grid items-start gap-6 lg:grid-cols-[1.25fr_1fr]">
        <div className="space-y-6">
          {isFarmer && showBoard && <FairDeal listingId={lid} refreshKey={rk} editable={li.status === "LIVE" || li.status === "ENDED"} busyId={busyId} onAccept={(id, buyer) => setAccepting({ id, buyer })}
            onReject={(id) => { setBusyId(id); act(() => api(`/bids/${id}/reject`, { body: { reason: "" } }), t("Bid rejected — the buyer can bid again")); }} />}

          {li.pool_id && isFarmer && <PoolStatement poolId={li.pool_id} status={li.status} />}
          {isFarmer && showBoard && (li.status === "LIVE" || li.status === "ENDED") && <WaitWise listingId={lid} refreshKey={rk} />}

          {book && showBoard && (
            <Card>
              <div className="mb-4 flex items-center justify-between"><h2 className="flex items-center gap-2 text-2xl text-forest-900"><Gavel className="size-5 text-amber-600" aria-hidden />{t("Live order book")}</h2><Badge tone="green" dot>{t("Live")}</Badge></div>
              <div className="grid gap-4 sm:grid-cols-2">
                {(["PICKUP", "DELIVER"] as const).map((term) => (
                  <div key={term} className="rounded-2xl border border-line bg-paper p-3">
                    <p className="mb-2 flex items-center gap-1.5 text-sm font-bold text-ink-2">{term === "PICKUP" ? <Hand className="size-4" aria-hidden /> : <Truck className="size-4" aria-hidden />}{term === "PICKUP" ? t("Buyer pickup") : t("Farmer delivers")}</p>
                    {!book.book[term].length ? <p className="py-6 text-center text-sm text-ink-3">{t("No bids yet")}</p> : (
                      <ol className="space-y-1.5">{book.book[term].map((b: any, i: number) => (
                        <li key={b.id} className={cx("flex items-center justify-between rounded-xl bg-white px-3 py-2 border", i === 0 ? "border-forest-600" : "border-line", flash === b.id && "flash")}>
                          <span className="flex min-w-0 items-center gap-2">{i === 0 && <Crown className="size-4 shrink-0 text-amber-600" aria-label={t("Top bid")} />}<span className="truncate text-sm">{isFarmer || b.mine ? (b.mine ? t("You") : b.buyer) : t("Verified buyer")}</span></span>
                          <span className="text-end"><span className="font-display text-xl tabular-nums">{inr(b.price)}</span><span className="block text-xs text-ink-3">{kg(b.quantity_kg)}</span></span></li>))}</ol>)}
                  </div>))}
              </div>
              <p className="mt-3 text-xs text-ink-3">{t("Each delivery term has its own ladder. A new bid must beat the top bid of its term by at least {n}.", { n: inr(book.increment) })}</p>
              <div className="mt-6"><BidChart series={book.series} minPrice={isFarmer ? Number(li.min_price) : undefined} /></div>
            </Card>)}

          {(isFarmer || isBuyer) && showBoard && bids.length > 0 && (
            <Card>
              <h2 className="mb-3 flex items-center gap-2 text-2xl text-forest-900"><History className="size-5 text-amber-600" aria-hidden />{t("Bid history")}</h2>
              <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("Bid history")}><table className="w-full text-sm"><thead><tr className="text-start text-ink-3"><th className="py-2 pe-3 text-start font-semibold">{t("Buyer")}</th><th className="pe-3 text-start font-semibold">{t("Price")}</th><th className="pe-3 text-start font-semibold">{t("Qty")}</th><th className="pe-3 text-start font-semibold">{t("Term")}</th><th className="text-start font-semibold">{t("Status")}</th></tr></thead>
                <tbody className="divide-y divide-line">{bids.map((b) => (<tr key={b.id}><td className="py-2 pe-3">{b.buyer}{b.revision > 1 && <span className="text-ink-3"> · r{b.revision}</span>}</td><td className="pe-3 tabular-nums font-semibold">{inr(b.price)}</td><td className="pe-3 tabular-nums">{kg(b.quantity_kg)}</td><td className="pe-3">{b.term === "PICKUP" ? t("Pickup") : t("Deliver")}</td><td><StatusBadge s={b.status} /></td></tr>))}</tbody></table></div>
            </Card>)}
        </div>

        <div className="space-y-6 lg:sticky lg:top-24">
          {isBuyer && <BidForm li={li} book={book} verified={!!user?.verified} onDone={(m) => { toast(m); load(); }} onError={(m) => toast(m, "error")} />}
          {user && (isFarmer || isBuyer) && (
            <Card><h2 className="mb-3 flex items-center gap-2 text-2xl text-forest-900"><MessageSquare className="size-5 text-amber-600" aria-hidden />{t("Chat")}</h2>
              {isBuyer && !user.verified ? <Notice tone="warn">{t("Only verified buyers can chat. An admin will verify your account.")}</Notice> : <Chat listingId={lid} farmerId={li.farmer_id} />}</Card>)}
        </div>
      </div>

      <Modal open={!!accepting} onClose={() => setAccepting(null)} title={t("Accept this bid?")}>
        <p className="text-ink-2">{t("You are accepting the bid from {buyer}. This closes the listing, rejects all other bids and creates a transaction. It cannot be undone.", { buyer: accepting?.buyer ?? "" })}</p>
        <div className="mt-6 flex gap-3"><Button size="lg" className="flex-1" onClick={accept} loading={busyId === accepting?.id}>{t("Yes, accept")}</Button><Button size="lg" variant="ghost" onClick={() => setAccepting(null)}>{t("Cancel")}</Button></div>
      </Modal>
      {node}
    </div>
  );
}

function BidForm({ li, book, verified, onDone, onError }: { li: any; book: any; verified: boolean; onDone: (m: string) => void; onError: (m: string) => void }) {
  const { t } = useI18n();
  const [term, setTerm] = useState<"PICKUP" | "DELIVER">("PICKUP");
  const [price, setPrice] = useState(""); const [qty, setQty] = useState(String(Number(li.quantity_kg)));
  const [busy, setBusy] = useState(false);
  const top = book?.book?.[term]?.[0]; const mine = book?.book?.[term]?.find((b: any) => b.mine);
  const floor = Math.max(Number(top ? Number(top.price) + Number(book.increment) : 0), 0);
  const submit = async () => {
    setBusy(true);
    try { await api(`/listings/${li.id}/bids`, { body: { term, price: Number(price), quantity_kg: Number(qty) } }); setPrice(""); onDone(mine ? t("Bid raised") : t("Bid placed")); }
    catch (e: any) { onError(e.message); } finally { setBusy(false); }
  };
  if (li.status !== "LIVE") return null;
  return (
    <Card tone="green" className="!p-6">
      <h2 className="flex items-center gap-2 text-2xl"><Gavel className="size-5 text-amber-500" aria-hidden />{mine ? t("Raise your bid") : t("Place a bid")}</h2>
      {!verified && <div className="mt-3"><Notice tone="warn">{t("Your account is awaiting admin verification before you can bid.")}</Notice></div>}
      <div className="mt-4 grid grid-cols-2 gap-2" role="radiogroup" aria-label={t("Delivery term")}>
        {(["PICKUP", "DELIVER"] as const).map((x) => (<button key={x} role="radio" aria-checked={term === x} onClick={() => setTerm(x)} className={cx("flex min-h-14 flex-col items-center justify-center rounded-xl border-2 px-2 text-sm font-semibold transition", term === x ? "border-amber-500 bg-white/10" : "border-white/15 hover:bg-white/5")}>
          {x === "PICKUP" ? <Hand className="mb-0.5 size-4" aria-hidden /> : <Truck className="mb-0.5 size-4" aria-hidden />}{x === "PICKUP" ? t("I pick up") : t("Farmer delivers")}</button>))}
      </div>
      <p className="mt-4 text-sm text-forest-200">{top ? t("Top {term} bid: {p}. You must bid at least {m}.", { term: term === "PICKUP" ? t("pickup") : t("delivery"), p: inr(top.price), m: inr(floor) }) : t("No bids on this term yet. Minimum price is set by the farmer.")}</p>
      <div className="mt-3 space-y-3 [&_label]:text-white">
        <Field label={t("Your price (₹ per quintal)")} id="bp"><Input id="bp" inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value.replace(/[^\d.]/g, ""))} placeholder={floor ? String(floor) : ""} className="text-ink" /></Field>
        <Field label={t("Quantity (kg)")} id="bq" hint={undefined}><Input id="bq" inputMode="decimal" value={qty} onChange={(e) => setQty(e.target.value.replace(/[^\d.]/g, ""))} className="text-ink" /></Field>
      </div>
      {Number(price) > 0 && Number(qty) > 0 && <p className="mt-3 text-sm text-forest-200">{t("Order value")}: <b className="text-white tabular-nums">{inr((Number(price) * Number(qty)) / 100)}</b></p>}
      <Button variant="amber" size="lg" className="mt-4 w-full" loading={busy} disabled={!verified || !price || !qty} onClick={submit}>{mine ? t("Raise bid") : t("Place bid")}</Button>
      <p className="mt-3 text-xs text-forest-200">{t("Bids only go up and cannot be withdrawn. Paying happens only after the farmer accepts.")}</p>
    </Card>
  );
}
