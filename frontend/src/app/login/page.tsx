"use client";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { EmailLogin, FarmerRegister, RoleSwitch } from "@/components/AuthFlows";

function Inner() {
  const role = useSearchParams().get("role") ?? "farmer";
  return (<><RoleSwitch current={role} base="login" />{role === "farmer" ? <FarmerRegister login /> : <EmailLogin />}</>);
}
export default function Page() { return <Suspense><Inner /></Suspense>; }
