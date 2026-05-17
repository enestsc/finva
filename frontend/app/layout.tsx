import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "Finva — Ajan Destekli Finansal Platform",
  description:
    "Bireysel ve kurumsal finansal verilerinizi yönetin. Gemini AI ile Türkçe doğal dil sorguları, senaryo analizi ve proaktif finansal tavsiye.",
  keywords: ["finans", "yapay zeka", "bütçe", "yatırım", "borç yönetimi"],
  authors: [{ name: "Finva Team" }],
  openGraph: {
    title: "Finva — Ajan Destekli Finansal Platform",
    description: "Finansal verilerinizi AI ile yönetin",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="tr" className="dark">
      <body className={`${inter.variable} font-sans antialiased bg-surface text-white`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
