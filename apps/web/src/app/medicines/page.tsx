import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { MedicineSearch } from "./MedicineSearch";

export const metadata: Metadata = { title: "Medicines" };

export default function Page() {
  return (
    <Suspense fallback={<Spinner />}>
      <MedicineSearch />
    </Suspense>
  );
}
