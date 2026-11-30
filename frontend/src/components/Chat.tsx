"use client";
import { useEffect, useRef, useState } from "react";
import { Send, MessageSquare } from "lucide-react";
import { api, ago } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Button, Empty, Input, Notice, cx } from "./ui";

/** Direct text chat, per listing, between the farmer and one verified buyer. */
export function Chat({ listingId, farmerId }: { listingId: number; farmerId: number }) {
  const { t } = useI18n();
  const { user } = useAuth();
  const isFarmer = user?.id === farmerId;
  const [threads, setThreads] = useState<{ buyer_id: number; buyer: string; messages: number }[]>([]);
  const [buyer, setBuyer] = useState<number | null>(null);
  const [msgs, setMsgs] = useState<any[]>([]);
  const [text, setText] = useState(""); const [err, setErr] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const target = isFarmer ? buyer : user?.id ?? null;

  useEffect(() => { if (isFarmer) api<any[]>(`/listings/${listingId}/chat/threads`).then((t) => { setThreads(t); if (t[0] && !buyer) setBuyer(t[0].buyer_id); }).catch(() => {}); }, [isFarmer, listingId]); // eslint-disable-line
  useEffect(() => {
    if (!target) return;
    let live = true;
    const load = () => api<any[]>(`/listings/${listingId}/chat${isFarmer ? `?buyer_id=${target}` : ""}`).then((m) => live && setMsgs(m)).catch(() => {});
    load(); const id = setInterval(load, 4000); return () => { live = false; clearInterval(id); };
  }, [target, listingId, isFarmer]);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [msgs.length]);

  const send = async () => {
    if (!text.trim()) return; setErr("");
    try { await api(`/listings/${listingId}/chat`, { body: { text, buyer_id: isFarmer ? buyer : undefined } }); setText(""); setMsgs(await api(`/listings/${listingId}/chat${isFarmer ? `?buyer_id=${target}` : ""}`)); }
    catch (e: any) { setErr(e.message); }
  };

  if (isFarmer && !threads.length) return <Empty icon={<MessageSquare className="size-6" />} title={t("No messages yet")} hint={t("Buyers can message you directly about this lot.")} />;
  return (
    <div>
      {isFarmer && threads.length > 1 && (
        <div className="mb-3 flex flex-wrap gap-2">{threads.map((th) => <button key={th.buyer_id} onClick={() => setBuyer(th.buyer_id)} className={cx("rounded-full border px-3 py-1.5 text-sm font-semibold", buyer === th.buyer_id ? "border-forest-600 bg-forest-50" : "border-line bg-white")}>{th.buyer}</button>)}</div>)}
      <div className="h-64 space-y-2 overflow-auto rounded-2xl bg-paper-2/60 p-3" aria-live="polite">
        {!msgs.length && <p className="p-6 text-center text-sm text-ink-3">{t("Say hello — ask about pickup, packing or quality.")}</p>}
        {msgs.map((m) => (<div key={m.id} className={cx("flex", m.sender_id === user?.id ? "justify-end" : "justify-start")}>
          <div className={cx("max-w-[80%] rounded-2xl px-3.5 py-2", m.sender_id === user?.id ? "bg-forest-700 text-white rounded-ee-md" : "bg-white border border-line rounded-es-md")}>
            <p className="whitespace-pre-wrap break-words">{m.text}</p><p className={cx("mt-0.5 text-[11px]", m.sender_id === user?.id ? "text-forest-200" : "text-ink-3")}>{ago(m.created_at)}</p></div></div>))}
        <div ref={end} />
      </div>
      {err && <div className="mt-2"><Notice tone="error">{err}</Notice></div>}
      <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <Input value={text} onChange={(e) => setText(e.target.value)} maxLength={1000} placeholder={t("Type a message…")} aria-label={t("Message")} />
        <Button aria-label={t("Send")} disabled={!text.trim()} icon={<Send className="size-5 rtl-flip" />} />
      </form>
    </div>
  );
}
