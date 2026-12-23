import type { Metadata, Viewport } from "next";
import { Inter, Noto_Sans_Devanagari } from "next/font/google";
import { Suspense } from "react";
import { Footer } from "@/components/Footer";
import { Header, HeaderFallback } from "@/components/Header";
import { AuthProvider } from "@/lib/auth";
import { LanguageProvider } from "@/lib/i18n";
import "./globals.css";

const inter = Inter({ variable: "--font-inter", subsets: ["latin"] });
const devanagari = Noto_Sans_Devanagari({
  variable: "--font-devanagari",
  subsets: ["devanagari"],
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: { default: "Aarogya Connect – Healthcare, connected", template: "%s · Aarogya Connect" },
  description:
    "Find verified doctors and hospitals across India, request appointments and read medically reviewed health information in English and Hindi.",
};

export const viewport: Viewport = { themeColor: "#087E8B" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${devanagari.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <LanguageProvider>
          <AuthProvider>
            <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2">
              Skip to content
            </a>
            <Suspense fallback={<HeaderFallback />}>
              <Header />
            </Suspense>
            <main id="main" className="flex-1">
              {children}
            </main>
            <Footer />
          </AuthProvider>
        </LanguageProvider>
      </body>
    </html>
  );
}
