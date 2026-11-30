import type { Metadata, Viewport } from "next";
import { Fraunces, Figtree } from "next/font/google";
import "./globals.css";
import { I18nProvider } from "@/lib/i18n";
import { AuthProvider } from "@/lib/auth";
import { Shell } from "@/components/Shell";

const head = Fraunces({ variable: "--font-head", subsets: ["latin"], axes: ["SOFT", "opsz"] });
const body = Figtree({ variable: "--font-body", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "AgriConnect AI — Farmers trade directly, fairly",
  description: "Direct farmer-to-buyer bidding with FairDeal net-income estimates, a multilingual voice assistant and market intelligence.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#123524" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${head.variable} ${body.variable}`}>
      <body>
        <I18nProvider>
          <AuthProvider>
            <Shell>{children}</Shell>
          </AuthProvider>
        </I18nProvider>
      </body>
    </html>
  );
}
