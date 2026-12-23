import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { MedicineView } from "./MedicineView";

export const metadata: Metadata = { title: "Medicine" };

export default function Page() {
  return (
    <Suspense fallback={<Spinner />}>
      <MedicineView />
    </Suspense>
  );
}
