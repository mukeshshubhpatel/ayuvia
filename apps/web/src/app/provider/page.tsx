import type { Metadata } from "next";
import { RequireAuth } from "@/components/RequireAuth";
import { ProviderView } from "./ProviderView";

export const metadata: Metadata = { title: "Provider portal" };

export default function ProviderPage() {
  return (
    <RequireAuth roles={["doctor", "hospital_admin"]}>
      <ProviderView />
    </RequireAuth>
  );
}
