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
// (next/font requires each loader call to be a literal at module scope.)
const deva = Noto_Sans_Devanagari({ variable: "--font-deva", subsets: ["devanagari"], preload: false, display: "swap" });
const beng = Noto_Sans_Bengali({ variable: "--font-beng", subsets: ["bengali"], preload: false, display: "swap" });
const gujr = Noto_Sans_Gujarati({ variable: "--font-gujr", subsets: ["gujarati"], preload: false, display: "swap" });
const guru = Noto_Sans_Gurmukhi({ variable: "--font-guru", subsets: ["gurmukhi"], preload: false, display: "swap" });
const knda = Noto_Sans_Kannada({ variable: "--font-knda", subsets: ["kannada"], preload: false, display: "swap" });
const mlym = Noto_Sans_Malayalam({ variable: "--font-mlym", subsets: ["malayalam"], preload: false, display: "swap" });
const orya = Noto_Sans_Oriya({ variable: "--font-orya", subsets: ["oriya"], preload: false, display: "swap" });
const taml = Noto_Sans_Tamil({ variable: "--font-taml", subsets: ["tamil"], preload: false, display: "swap" });
const telu = Noto_Sans_Telugu({ variable: "--font-telu", subsets: ["telugu"], preload: false, display: "swap" });
const arab = Noto_Naskh_Arabic({ variable: "--font-arab", subsets: ["arabic"], preload: false, display: "swap" });
const olck = Noto_Sans_Ol_Chiki({ variable: "--font-olck", subsets: ["ol-chiki"], preload: false, display: "swap" });
const mtei = Noto_Sans_Meetei_Mayek({ variable: "--font-mtei", subsets: ["meetei-mayek"], preload: false, display: "swap" });
const SCRIPT_FONTS = [deva, beng, gujr, guru, knda, mlym, orya, taml, telu, arab, olck, mtei];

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
