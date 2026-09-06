import "./globals.css";
import type { Metadata } from "next";
import { NavBar } from "@/components/NavBar";
import { Footer } from "@/components/Footer";

export const metadata: Metadata = {
  title: "FF15 - LoL Manager & Simulator",
  description: "Simulador de elencos, drafts e temporadas competitivas de League of Legends",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="pt-BR" className="dark">
      <body className="min-h-screen bg-lol-bg text-lol-gold-100 flex flex-col font-sans selection:bg-lol-gold-500/30 selection:text-lol-gold-100">
        <NavBar />
        <main className="flex-1 flex flex-col">{children}</main>
        <Footer />
      </body>
    </html>
  );
}

