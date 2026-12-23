import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { InteractionChecker } from "./InteractionChecker";

export const metadata: Metadata = { title: "Drug interaction checker" };

export default function Page() {
  return (
    <Suspense fallback={<Spinner />}>
      <InteractionChecker />
    </Suspense>
  );
}
