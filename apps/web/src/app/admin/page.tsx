import type { Metadata } from "next";
import { RequireAuth } from "@/components/RequireAuth";
import { AdminView } from "./AdminView";

export const metadata: Metadata = { title: "Admin" };

export default function AdminPage() {
  return (
    <RequireAuth roles={["platform_admin", "content_reviewer"]}>
      <AdminView />
    </RequireAuth>
  );
}
