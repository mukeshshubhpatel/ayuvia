import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { HospitalSearch } from "./HospitalSearch";

export const metadata: Metadata = { title: "Find a hospital" };

export default function HospitalsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <HospitalSearch />
    </Suspense>
  );
}
