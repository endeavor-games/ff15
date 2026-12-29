import "../globals.css";
import type { Metadata } from "next";
import { Cinzel, Source_Sans_3 } from "next/font/google";
import { notFound } from "next/navigation";
import { NavBar } from "@/components/NavBar";
import { Footer } from "@/components/Footer";
import { I18nProvider } from "@/components/I18n";
import { dict } from "@/lib/i18n";
import { isLang, LANGS } from "@/lib/i18n/lang";

const cinzel = Cinzel({ subsets: ["latin"], variable: "--font-cinzel" });
const sourceSans = Source_Sans_3({ subsets: ["latin"], variable: "--font-sans" });

export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang } = await params;
  if (!isLang(lang)) return {};
  const { title, description } = dict(lang).site;
  return { title, description };
}

export function generateStaticParams() {
  return LANGS.map((lang) => ({ lang }));
}

export default async function RootLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ lang: string }>;
}) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();

  return (
    <html lang={lang === "pt" ? "pt-BR" : "en"} className={`dark ${cinzel.variable} ${sourceSans.variable}`}>
      <body className="min-h-screen bg-lol-bg text-[#b9b4a0] flex flex-col font-sans selection:bg-lol-gold-500/30 selection:text-lol-gold-100">
        <I18nProvider lang={lang}>
          <NavBar />
          <main className="flex-1 flex flex-col">{children}</main>
          <Footer />
        </I18nProvider>
      </body>
    </html>
  );
}
