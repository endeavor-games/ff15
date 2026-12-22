import "./globals.css";
import type { Metadata } from "next";
import { Cinzel, Source_Sans_3 } from "next/font/google";
import { NavBar } from "@/components/NavBar";
import { Footer } from "@/components/Footer";

const cinzel = Cinzel({ subsets: ["latin"], variable: "--font-cinzel" });
const sourceSans = Source_Sans_3({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "FF15",
  description: "Monte um time de jogadores profissionais de League of Legends e jogue o Mundial.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="pt-BR" className={`dark ${cinzel.variable} ${sourceSans.variable}`}>
      <body className="min-h-screen bg-lol-bg text-[#b9b4a0] flex flex-col font-sans selection:bg-lol-gold-500/30 selection:text-lol-gold-100">
        <NavBar />
        <main className="flex-1 flex flex-col">{children}</main>
        <Footer />
      </body>
    </html>
  );
}

