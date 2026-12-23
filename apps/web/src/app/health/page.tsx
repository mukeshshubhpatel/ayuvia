import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { HealthLibrary } from "./HealthLibrary";

export const metadata: Metadata = { title: "Health information" };

export default function HealthPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <HealthLibrary />
    </Suspense>
  );
}
