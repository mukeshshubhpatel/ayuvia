import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { ArticleView } from "./ArticleView";

export const metadata: Metadata = { title: "Health information" };

export default function ArticlePage() {
  return (
    <Suspense fallback={<Spinner />}>
      <ArticleView />
    </Suspense>
  );
}
