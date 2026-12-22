import type { Metadata } from "next";
import { Inter } from "next/font/google";

import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin", "latin-ext"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "Finva — kişisel ve işletme finansı takibi",
  description:
    "Harcama, banka, kart, yatırım ve işletme nakit akışını tek yerde takip edin.",
  keywords: ["finans", "yapay zeka", "butce", "yatirim", "borc yonetimi", "nakit akisi"],
  authors: [{ name: "Finva Team" }],
  openGraph: {
    title: "Finva — kişisel ve işletme finansı takibi",
    description: "Kişisel ve işletme finansını tek yerde takip edin.",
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
