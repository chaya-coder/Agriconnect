"use client";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { BusinessRegister, FarmerRegister, RoleSwitch } from "@/components/AuthFlows";

function Inner() {
  const role = useSearchParams().get("role") ?? "farmer";
  return (<><RoleSwitch current={role} base="register" />
    {role === "farmer" ? <FarmerRegister /> : <BusinessRegister kind={role === "company" ? "company" : "buyer"} />}</>);
}
export default function Page() { return <Suspense><Inner /></Suspense>; }
