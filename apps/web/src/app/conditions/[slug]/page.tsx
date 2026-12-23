import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { ConditionView } from "./ConditionView";

export const metadata: Metadata = { title: "Condition" };

export default function Page() {
  return (
    <Suspense fallback={<Spinner />}>
      <ConditionView />
    </Suspense>
  );
}
