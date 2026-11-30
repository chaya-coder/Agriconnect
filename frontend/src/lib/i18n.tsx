"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { langByCode } from "./langs";
import coverageMap from "../locales/_coverage.json";

// Keys are the English source strings; locale files map English -> translation. Missing keys fall back to English.
type Dict = Record<string, string>;
const loaders: Record<string, () => Promise<{ default: Dict }>> = {};
// Languages with NO free machine-translation model show a clearly labelled Hindi fallback (they share the Devanagari script).
export const FALLBACK: Record<string, string> = { brx: "hi", doi: "hi", kok: "hi" };
const load = (code: string) => (loaders[code] ??= () => import(`../locales/${FALLBACK[code] ?? code}.json`));

type Ctx = { lang: string; setLang: (c: string) => void; t: (s: string, vars?: Record<string, string | number>) => string; rtl: boolean; reviewed: boolean; translated: boolean; coverage: number; fallback: string | null };
const I18n = createContext<Ctx>({ lang: "en", setLang: () => {}, t: (s) => s, rtl: false, reviewed: true, translated: true, coverage: 1, fallback: null });

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState("en");
  const [dict, setDict] = useState<Dict>({});

  useEffect(() => { const saved = localStorage.getItem("ac_lang"); if (saved) setLangState(saved); }, []);
  useEffect(() => {
    let live = true;
    if (lang === "en") { setDict({}); } else {
      load(lang)().then((m) => live && setDict(m.default as Dict)).catch(() => live && setDict({}));
    }
    const l = langByCode(lang);
    document.documentElement.lang = lang;
    document.documentElement.dir = l.rtl ? "rtl" : "ltr";
    document.documentElement.dataset.script = l.script;
    return () => { live = false; };
  }, [lang]);

  const setLang = useCallback((c: string) => { localStorage.setItem("ac_lang", c); setLangState(c); }, []);
  const t = useCallback((s: string, vars?: Record<string, string | number>) => {
    let out = dict[s] ?? s;
    if (vars) for (const [k, v] of Object.entries(vars)) out = out.replaceAll(`{${k}}`, String(v));
    return out;
  }, [dict]);
  const value = useMemo(() => ({ lang, setLang, t, rtl: !!langByCode(lang).rtl, reviewed: lang === "en", translated: lang === "en" || Object.keys(dict).length > 0, coverage: lang === "en" ? 1 : (coverageMap as Record<string, number>)[FALLBACK[lang] ?? lang] ?? 0, fallback: FALLBACK[lang] ?? null }), [lang, setLang, t, dict]);
  return <I18n.Provider value={value}>{children}</I18n.Provider>;
}

export const useI18n = () => useContext(I18n);
