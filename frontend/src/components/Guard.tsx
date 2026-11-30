"use client";
import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth, homeFor } from "@/lib/auth";
import { Spinner, Notice } from "./ui";
import { useI18n } from "@/lib/i18n";

/** Client-side route guard. The API enforces the same rules server-side; this only avoids showing dead screens. */
export function Guard({ roles, children }: { roles?: string[]; children: ReactNode }) {
  const { user, loading } = useAuth();
  const { t } = useI18n();
  const router = useRouter();
  useEffect(() => { if (!loading && !user) router.replace("/login"); }, [loading, user, router]);
  if (loading || !user) return <Spinner />;
  if (roles && !roles.includes(user.role)) return (
    <Notice tone="warn" title={t("This page is not for your account type")}>
      <button className="mt-2 font-semibold underline" onClick={() => router.push(homeFor(user))}>{t("Go to my home")}</button>
    </Notice>);
  return <>{children}</>;
}
