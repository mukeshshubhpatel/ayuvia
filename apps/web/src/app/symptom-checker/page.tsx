import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { SymptomChecker } from "./SymptomChecker";

export const metadata: Metadata = { title: "Symptom checker" };

export default function Page() {
  return (
    <Suspense fallback={<Spinner />}>
      <SymptomChecker />
    </Suspense>
  );
}
