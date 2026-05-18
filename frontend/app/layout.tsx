import type { Metadata } from "next";
import { Inter } from "next/font/google";

import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "Finva | Ajan Destekli Finansal Platform",
  description:
    "Bireysel ve sirket finansinizi yonetin. Finva ile dogal Turkce sorular, senaryo analizi ve proaktif finansal tavsiye alin.",
  keywords: ["finans", "yapay zeka", "butce", "yatirim", "borc yonetimi", "nakit akisi"],
  authors: [{ name: "Finva Team" }],
  openGraph: {
    title: "Finva | Ajan Destekli Finansal Platform",
    description: "Finansal verilerinizi AI ile yonetin.",
    type: "website",
  },
  icons: {
    icon: "/icon.svg",
    shortcut: "/icon.svg",
    apple: "/icon.svg",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html className="dark" lang="tr">
      <body className={`${inter.variable} bg-surface font-sans text-white antialiased`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
