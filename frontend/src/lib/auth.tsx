"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, token } from "./api";
import { useI18n } from "./i18n";

export type User = {
  id: number; role: "farmer" | "buyer" | "company" | "admin"; name: string; phone?: string; email?: string; language: string;
  state: string; district: string; lat?: number; lon?: number; crops: string[]; farm_acres?: number; farming_details: string;
  profile_complete: boolean; verified: boolean; buyer_type?: string; company_name?: string;
  points?: { available: number; pending: number }; wallet_balance?: number;
};
type Ctx = { user: User | null; loading: boolean; refresh: () => Promise<void>; signIn: (tok: string) => Promise<User | null>; signOut: () => void };
const Auth = createContext<Ctx>({ user: null, loading: true, refresh: async () => {}, signIn: async () => null, signOut: () => {} });

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const { setLang } = useI18n();

  const refresh = useCallback(async () => {
    if (!token()) { setUser(null); setLoading(false); return; }
    try { setUser(await api<User>("/me")); } catch { localStorage.removeItem("ac_token"); setUser(null); }
    setLoading(false);
  }, []);
  useEffect(() => { refresh(); }, [refresh]);

  const signIn = useCallback(async (tok: string) => {
    localStorage.setItem("ac_token", tok);
    const u = await api<User>("/me");
    setUser(u);
    if (u.language) setLang(u.language);
    return u;
  }, [setLang]);
  const signOut = useCallback(() => { localStorage.removeItem("ac_token"); setUser(null); }, []);
  return <Auth.Provider value={{ user, loading, refresh, signIn, signOut }}>{children}</Auth.Provider>;
}
export const useAuth = () => useContext(Auth);

export const homeFor = (u: User) => ({ farmer: "/dashboard", buyer: "/buyer", company: "/company", admin: "/admin" }[u.role]);
