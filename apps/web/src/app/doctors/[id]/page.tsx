import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { DoctorProfile } from "./DoctorProfile";

export const metadata: Metadata = { title: "Doctor profile" };

export default function DoctorPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <DoctorProfile />
    </Suspense>
  );
}
