import type { Metadata } from "next";
import { EmergencyView } from "./EmergencyView";

export const metadata: Metadata = { title: "Emergency help" };

export default function EmergencyPage() {
  return <EmergencyView />;
}
