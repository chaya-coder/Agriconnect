import type { Metadata, Viewport } from "next";
import { Fraunces, Figtree, Noto_Sans_Devanagari, Noto_Sans_Bengali, Noto_Sans_Gujarati, Noto_Sans_Gurmukhi, Noto_Sans_Kannada, Noto_Sans_Malayalam,
  Noto_Sans_Oriya, Noto_Sans_Tamil, Noto_Sans_Telugu, Noto_Naskh_Arabic, Noto_Sans_Ol_Chiki, Noto_Sans_Meetei_Mayek } from "next/font/google";
import "./globals.css";
import { I18nProvider } from "@/lib/i18n";
import { AuthProvider } from "@/lib/auth";
import { Shell } from "@/components/Shell";

const head = Fraunces({ variable: "--font-head", subsets: ["latin"], axes: ["SOFT", "opsz"] });
const body = Figtree({ variable: "--font-body", subsets: ["latin"] });

// One font per script; @font-face unicode-range makes the browser fetch a script font only when that script is on screen.
const sc = (f: any, v: string, subset: string) => f({ variable: v, subsets: [subset], preload: false, display: "swap" });
const SCRIPT_FONTS = [
  sc(Noto_Sans_Devanagari, "--font-deva", "devanagari"), sc(Noto_Sans_Bengali, "--font-beng", "bengali"), sc(Noto_Sans_Gujarati, "--font-gujr", "gujarati"),
  sc(Noto_Sans_Gurmukhi, "--font-guru", "gurmukhi"), sc(Noto_Sans_Kannada, "--font-knda", "kannada"), sc(Noto_Sans_Malayalam, "--font-mlym", "malayalam"),
  sc(Noto_Sans_Oriya, "--font-orya", "oriya"), sc(Noto_Sans_Tamil, "--font-taml", "tamil"), sc(Noto_Sans_Telugu, "--font-telu", "telugu"),
  sc(Noto_Naskh_Arabic, "--font-arab", "arabic"), sc(Noto_Sans_Ol_Chiki, "--font-olck", "ol-chiki"), sc(Noto_Sans_Meetei_Mayek, "--font-mtei", "meetei-mayek"),
];

export const metadata: Metadata = {
  title: "AgriConnect AI — Farmers trade directly, fairly",
  description: "Direct farmer-to-buyer bidding with FairDeal net-income estimates, a multilingual voice assistant and market intelligence.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#123524" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${head.variable} ${body.variable} ${SCRIPT_FONTS.map((f) => f.variable).join(" ")}`}>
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
