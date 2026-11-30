"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Bot, Check, Mic, MicOff, Send, Volume2, X } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { langByCode } from "@/lib/langs";
import { listen, speak, sttSupported } from "@/lib/speech";
import { Badge, Button, Card, Notice, cx, useToast } from "@/components/ui";
import { Guard } from "@/components/Guard";

type Msg = { id: number; who: "me" | "bot"; text: string; label?: string; action?: any; token?: string; link?: string; spoke?: boolean; done?: boolean };
export default function Page() { return <Guard><Agent /></Guard>; }

function Agent() {
  const { t, lang } = useI18n();
  const { user, refresh } = useAuth();
  const router = useRouter();
  const { toast, node } = useToast();
  const [msgs, setMsgs] = useState<Msg[]>([]); const [text, setText] = useState(""); const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false); const [heard, setHeard] = useState<{ text: string; low: boolean } | null>(null);
  const [ctx, setCtx] = useState<any>({}); const [voiceNote, setVoiceNote] = useState("");
  const rec = useRef<any>(null); const end = useRef<HTMLDivElement>(null); const id = useRef(1);
  const L = langByCode(lang);
  const add = (m: Omit<Msg, "id">) => setMsgs((x) => [...x, { ...m, id: id.current++ }]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end", behavior: "smooth" }); }, [msgs.length]);
  useEffect(() => { add({ who: "bot", text: t("Namaste! I am KrishiSathi. I can explain prices and bidding, suggest markets, help you list a crop, rank your bids with FairDeal, and explain points and offers. What would you like to do?"), label: t("Template answer (numbers from backend tools)") }); /* eslint-disable-next-line */ }, []);
  useEffect(() => { if (typeof window !== "undefined") window.speechSynthesis?.getVoices(); }, []);

  const send = async (q: string, viaVoice = false) => {
    q = q.trim(); if (!q) return;
    add({ who: "me", text: q }); setText(""); setHeard(null); setBusy(true);
    try {
      const r = await api<any>("/agent/chat", { body: { text: q, lang, context: ctx } });
      // the template is translated with the same locale files as the UI; numbers are inserted verbatim afterwards
      let reply = t(r.template, r.vars ?? {});
      if (r.template_id === "best_bid") { const rv = r.reversal_vars ? t(r.reversal_template, r.reversal_vars) : ""; reply = t(r.template, { ...r.vars, reversal: rv }); }
      setCtx({ draft: r.draft ?? undefined, crop: r.crop ?? ctx.crop });
      const spoke = viaVoice ? (await speak(reply, lang)) !== "none" : false;
      if (viaVoice && !spoke) setVoiceNote(t("Spoken replies are not available for {l} on this device. The answer is shown as text.", { l: L.name }));
      add({ who: "bot", text: reply, label: r.understood_as ? t("AI explanation") : t(r.label), action: r.action, token: r.action_token, link: r.link, spoke });
    } catch (e: any) { add({ who: "bot", text: t("I could not reach the server. Please try again."), label: e.message }); } finally { setBusy(false); }
  };

  const mic = () => {
    if (listening) { rec.current?.stop(); return; }
    setVoiceNote(""); setListening(true);
    rec.current = listen(lang, (h) => { const low = h.confidence > 0 && h.confidence < 0.6; setHeard({ text: h.text, low }); if (!low) send(h.text, true); },
      (_k, m) => setVoiceNote(m), () => setListening(false));
  };

  const confirm = async (m: Msg) => {
    try { const r = await api<any>("/agent/confirm", { body: { action_token: m.token } }); setMsgs((x) => x.map((y) => (y.id === m.id ? { ...y, done: true } : y))); toast(t("Listing published")); setCtx({}); refresh(); router.push(`/listings/${r.listing_id}`); }
    catch (e: any) { toast(e.message, "error"); }
  };
  const chips = user?.role === "farmer" ? [t("Tomato price"), t("Where should I sell onion?"), t("Which bid is best?"), t("I want to sell 500 kg tomato"), t("Tomato forecast"), t("My points"), t("Is registration free?")] : [t("Tomato price"), t("How does bidding work?"), t("How does the wallet work?")];

  return (
    <div className="mx-auto flex max-w-3xl flex-col" style={{ minHeight: "calc(100vh - 11rem)" }}>
      <div className="mb-4 flex items-center gap-3"><span className="grid size-12 place-items-center rounded-2xl bg-forest-700 text-amber-500"><Bot className="size-6" aria-hidden /></span>
        <div><h1 className="text-3xl text-forest-900">KrishiSathi</h1><p className="text-sm text-ink-2">{t("Speaking {l}", { l: L.native })} · {L.speech ? t("voice available if your browser supports it") : t("voice not available for this language; typing works")}</p></div></div>

      <Card className="flex-1 !p-4 sm:!p-5">
        <div className="space-y-4" aria-live="polite">
          {msgs.map((m) => (
            <div key={m.id} className={cx("flex", m.who === "me" ? "justify-end" : "justify-start")}>
              <div className={cx("max-w-[88%] rounded-2xl px-4 py-3", m.who === "me" ? "rounded-ee-md bg-forest-700 text-white" : "rounded-es-md border border-line bg-paper")}>
                <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
                {m.who === "bot" && m.label && <p className="mt-1.5 flex items-center gap-1.5 text-[11px] text-ink-3">{m.spoke && <Volume2 className="size-3.5" aria-label={t("Spoken")} />}{m.label}</p>}
                {m.who === "bot" && m.id > 1 && <button onClick={async () => { const how = await speak(m.text, lang); setVoiceNote(how === "none" ? t("Spoken replies are not available for {l} on this device. The answer is shown as text.", { l: L.name }) : ""); }} className="mt-1 inline-flex min-h-9 items-center gap-1.5 rounded-full border border-line bg-white px-3 text-xs font-semibold text-forest-800 hover:bg-forest-50"><Volume2 className="size-3.5" aria-hidden />{t("Listen")}</button>}
                {m.who === "bot" && m.link && <Link href={m.link} className="mt-2 inline-block text-sm font-semibold text-forest-700 underline">{t("Open")}</Link>}
                {m.action && !m.done && (
                  <div className="mt-3 rounded-xl border-2 border-amber-500/50 bg-amber-50 p-3">
                    <p className="text-sm font-semibold text-amber-700">{t("Confirm to publish — I will not do it without your OK")}</p>
                    <dl className="mt-1 grid grid-cols-2 gap-x-3 text-sm"><dt className="text-ink-3">{t("Crop")}</dt><dd>{t(m.action.payload.crop)}</dd><dt className="text-ink-3">{t("Quantity")}</dt><dd>{m.action.payload.quantity_kg} kg</dd><dt className="text-ink-3">{t("Expected")}</dt><dd>{inr(m.action.payload.expected_price)}/qtl</dd><dt className="text-ink-3">{t("Minimum")}</dt><dd>{inr(m.action.payload.min_price)}/qtl</dd></dl>
                    <div className="mt-3 flex gap-2"><Button size="sm" icon={<Check className="size-4" />} onClick={() => confirm(m)}>{t("Confirm & publish")}</Button><Button size="sm" variant="ghost" icon={<X className="size-4" />} onClick={() => { setMsgs((x) => x.map((y) => (y.id === m.id ? { ...y, done: true } : y))); setCtx({}); }}>{t("Cancel")}</Button></div></div>)}
              </div>
            </div>))}
          {busy && <p className="text-sm text-ink-3" role="status">{t("Thinking…")}</p>}
          <div ref={end} />
        </div>
      </Card>

      {heard?.low && <div className="mt-3"><Notice tone="warn" title={t("I am not sure I heard you correctly")}><p>“{heard.text}”</p><div className="mt-2 flex gap-2"><Button size="sm" onClick={() => send(heard.text, true)}>{t("Yes, that is right")}</Button><Button size="sm" variant="ghost" onClick={() => { setText(heard.text); setHeard(null); }}>{t("Edit")}</Button><Button size="sm" variant="ghost" onClick={mic}>{t("Say again")}</Button></div></Notice></div>}
      {voiceNote && <div className="mt-3"><Notice tone="warn">{voiceNote}</Notice></div>}
      <div className="mt-3 flex flex-wrap gap-2">{chips.map((c) => <button key={c} onClick={() => send(c)} className="min-h-10 rounded-full border border-line bg-white px-3.5 text-sm font-semibold text-forest-800 hover:bg-forest-50">{c}</button>)}</div>

      <form onSubmit={(e) => { e.preventDefault(); send(text); }} className="sticky bottom-24 mt-4 flex items-center gap-2 rounded-[22px] border border-line bg-white p-2 shadow-lift md:bottom-4">
        <button type="button" data-testid="mic" onClick={mic} aria-pressed={listening} aria-label={listening ? t("Stop listening") : t("Speak")} className={cx("grid size-14 shrink-0 place-items-center rounded-full transition", listening ? "bg-danger-600 text-white" : "bg-amber-500 text-forest-950 hover:bg-amber-600")}>
          {listening ? <MicOff className="size-6" aria-hidden /> : <Mic className="size-6" aria-hidden />}</button>
        <input value={text} onChange={(e) => setText(e.target.value)} lang={lang} placeholder={listening ? t("Listening…") : sttSupported() ? t("Type or tap the mic and speak") : t("Type your question")} aria-label={t("Message")} className="min-h-12 min-w-0 flex-1 bg-transparent px-2 text-base outline-none" maxLength={600} />
        <Button aria-label={t("Send")} disabled={!text.trim() || busy} icon={<Send className="size-5 rtl-flip" />} />
      </form>
      <p className="mt-2 text-center text-xs text-ink-3">{t("KrishiSathi never publishes, bids, accepts, redeems or pays without your on-screen confirmation. Numbers come from the platform, not from AI guesses.")}</p>
      {node}
    </div>
  );
}
