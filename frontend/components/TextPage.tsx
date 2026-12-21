import type { ReactNode } from "react";

/** Página de leitura: título, blocos em <section> com <h2>, links sublinhados. */
export function TextPage({ title, updated, children }: { title: string; updated?: string; children: ReactNode }) {
  return (
    <div className="mx-auto w-full max-w-[70ch] px-[18px] py-10 text-[17px] [&_h2]:text-xl [&_h2]:font-bold [&_h2]:text-lol-gold-100 [&_p]:mt-3 [&_section]:mt-9 [&_section]:scroll-mt-6">
      <h1 className="text-[28px] font-bold leading-tight text-lol-gold-100 md:text-4xl">{title}</h1>
      {updated && <p>Última atualização: {updated}</p>}
      {children}
    </div>
  );
}
