"use client";

import { LocalLink, useT } from "./I18n";
import { LanguageLink } from "./LanguageLink";

const PAGES = [
  { href: "/como-jogar", key: "howToPlay" },
  { href: "/sobre", key: "about" },
  { href: "/faq", key: "faq" },
  { href: "/termos", key: "terms" },
  { href: "/privacidade", key: "privacy" },
  { href: "/creditos", key: "credits" },
  { href: "/admin", key: "admin" },
] as const;

const outside = "underline decoration-lol-gold-500 underline-offset-4 hover:text-lol-gold-100";
const item = "py-1.5 text-lol-gold-100 hover:text-lol-gold-300";

export function Footer() {
  const t = useT();
  return (
    <footer className="mt-16 border-t border-lol-gold-500/50 px-[18px] py-8 text-[15px] md:px-12">
      <nav aria-label={t.footer.label} className="flex flex-wrap gap-x-7 gap-y-1">
        {PAGES.map(({ href, key }) => (
          <LocalLink key={href} href={href} className={item}>
            {t.footer[key]}
          </LocalLink>
        ))}
        <LanguageLink className={item} />
      </nav>
      <p className="mt-5 max-w-[80ch]">
        {t.footer.dataFrom}{" "}
        <a href="https://lol.fandom.com" className={outside}>
          Leaguepedia
        </a>{" "}
        {t.footer.andFrom}{" "}
        <a href="https://oracleselixir.com" className={outside}>
          Oracle&apos;s Elixir
        </a>
        . {t.footer.madeBy}{" "}
        <a href="https://endeavor-games.github.io/website/sobre" className={outside}>
          Endeavor Games
        </a>
        .
      </p>
      <p className="mt-3 max-w-[80ch] text-sm text-[#8f8b7c]">
        {t.footer.legal}
      </p>
    </footer>
  );
}
