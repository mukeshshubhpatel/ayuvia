import type { Metadata } from "next";
import { RequireAuth } from "@/components/RequireAuth";
import { AccountView } from "./AccountView";

export const metadata: Metadata = { title: "My account" };

export default function AccountPage() {
  return (
    <RequireAuth>
      <AccountView />
    </RequireAuth>
  );
}
