import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { HospitalProfile } from "./HospitalProfile";

export const metadata: Metadata = { title: "Hospital" };

export default function HospitalPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <HospitalProfile />
    </Suspense>
  );
}
