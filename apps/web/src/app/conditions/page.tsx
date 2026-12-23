import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { ConditionLibrary } from "./ConditionLibrary";

export const metadata: Metadata = { title: "Diseases & conditions" };

export default function Page() {
  return (
    <Suspense fallback={<Spinner />}>
      <ConditionLibrary />
    </Suspense>
  );
}
