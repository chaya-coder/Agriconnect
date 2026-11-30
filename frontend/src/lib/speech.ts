"use client";
// Free, in-browser speech (Web Speech API). Coverage depends on browser/OS; every failure is reported to the UI
// so it can say plainly what is unavailable. Typing always works.
import { API, token } from "./api";
import { langByCode } from "./langs";

export type Heard = { text: string; confidence: number };

export function sttSupported() {
  return typeof window !== "undefined" && !!((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);
}

export function listen(langCode: string, onResult: (h: Heard) => void, onError: (kind: string, msg: string) => void, onEnd: () => void) {
  const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  const tag = langByCode(langCode).speech;
  if (!SR) { onError("unsupported", "Voice input is not supported in this browser. Please type, or use Chrome/Edge."); onEnd(); return null; }
  if (!tag) { onError("language", `Voice input is not available for ${langByCode(langCode).name} in browsers. Please type, or switch to a language with voice support.`); onEnd(); return null; }
  const r = new SR();
  r.lang = tag; r.interimResults = false; r.maxAlternatives = 1; r.continuous = false;
  r.onresult = (e: any) => { const a = e.results[0][0]; onResult({ text: a.transcript, confidence: a.confidence ?? 0 }); };
  r.onerror = (e: any) => {
    const m: Record<string, string> = { "not-allowed": "Microphone permission was denied.", "no-speech": "I did not hear anything. Try again.", "language-not-supported": `This browser cannot recognise ${langByCode(langCode).name}.`, network: "Speech service unreachable (needs internet in the browser's recogniser)." };
    onError(e.error, m[e.error] ?? `Voice input error: ${e.error}`);
  };
  r.onend = onEnd;
  try { r.start(); } catch { onError("busy", "Microphone is busy. Try again."); onEnd(); }
  return r as { stop: () => void };
}

export function ttsVoiceFor(langCode: string): SpeechSynthesisVoice | null {
  if (typeof window === "undefined" || !window.speechSynthesis) return null;
  const tag = langByCode(langCode).speech; if (!tag) return null;
  const base = tag.split("-")[0];
  const vs = window.speechSynthesis.getVoices();
  return vs.find((v) => v.lang.replace("_", "-") === tag) ?? vs.find((v) => v.lang.toLowerCase().startsWith(base)) ?? null;
}

/** Speaks with a browser voice if one exists, else with the free local TTS service (if running).
 *  Returns "browser" | "server" | "none". "none" means the caller must show text plus an honest notice. */
export async function speak(text: string, langCode: string): Promise<"browser" | "server" | "none"> {
  const v = ttsVoiceFor(langCode);
  if (v) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text); u.voice = v; u.lang = v.lang; u.rate = 0.95;
    window.speechSynthesis.speak(u);
    return "browser";
  }
  try {
    const res = await fetch(`${API}/tts`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token()}` }, body: JSON.stringify({ lang: langCode, text: text.slice(0, 400) }) });
    if (!res.ok) return "none";
    const url = URL.createObjectURL(await res.blob());
    const a = new Audio(url); a.onended = () => URL.revokeObjectURL(url);
    await a.play();
    return "server";
  } catch { return "none"; }
}
