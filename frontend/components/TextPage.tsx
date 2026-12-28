import type { Metadata } from "next";
import type { ComponentType, ReactNode } from "react";
import { dict, type Dict } from "@/lib/i18n";

export const sourceLink = "underline decoration-lol-gold-500 underline-offset-4 hover:text-lol-gold-100";

interface Content {
  title: string;
  /** Título na página, quando não é o mesmo da aba. */
  heading?: string;
  updated?: string;
  default: ComponentType;
}

interface PageProps {
  params: Promise<{ lang: string }>;
}

/** Página de leitura: título, blocos em <section> com <h2>, links sublinhados. */
export function TextPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mx-auto w-full max-w-[70ch] px-[18px] py-10 text-[17px] [&_h2]:text-xl [&_h2]:font-bold [&_h2]:text-lol-gold-100 [&_p]:mt-3 [&_section]:mt-9 [&_section]:scroll-mt-6">
      <h1 className="text-[28px] font-bold leading-tight text-lol-gold-100 md:text-4xl">{title}</h1>
      {children}
    </div>
  );
}

/** Rota de uma página de texto nos dois idiomas. `Extra` vem depois do texto. */
export function textRoute(content: { pt: Content; en: Content }, Extra?: ComponentType<{ t: Dict }>) {
  const read = async ({ params }: PageProps) => {
    // Como em dict(): outro valor cai no português, e o layout responde 404.
    const lang = (await params).lang === "en" ? "en" : "pt";
    return { t: dict(lang), text: content[lang] };
  };

  async function generateMetadata(props: PageProps): Promise<Metadata> {
    return { title: `${(await read(props)).text.title} | FF15` };
  }

  async function Page(props: PageProps) {
    const { t, text } = await read(props);
    const Body = text.default;
    return (
      <TextPage title={text.heading ?? text.title}>
        {text.updated && <p>{t.site.updated(text.updated)}</p>}
        <Body />
        {Extra && <Extra t={t} />}
      </TextPage>
    );
  }

  return { generateMetadata, Page };
}
