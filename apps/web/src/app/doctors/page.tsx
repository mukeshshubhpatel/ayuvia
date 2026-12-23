import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { DoctorSearch } from "./DoctorSearch";

export const metadata: Metadata = { title: "Find a doctor" };

export default function DoctorsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <DoctorSearch />
    </Suspense>
  );
}
