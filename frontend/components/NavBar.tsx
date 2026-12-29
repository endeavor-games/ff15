"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { Brand } from "./Brand";
import { LocalLink, useT } from "./I18n";
import { barePath } from "@/lib/i18n/lang";

const LINKS = [
  { href: "/manager", key: "manager" },
  { href: "/simulation", key: "quick" },
  { href: "/leagues", key: "leagues" },
] as const;

export function NavBar() {
  const t = useT();
  // No servidor o caminho vem com o idioma ("/pt/manager"); no navegador, sem.
  const pathname = barePath(usePathname());
  const [open, setOpen] = useState(false);
  const current = (href: string) => (pathname.startsWith(href) ? "page" : undefined);

  return (
    <header className="border-b border-lol-gold-500 bg-lol-bg">
      <div className="flex h-16 items-center gap-9 px-[18px] md:px-12">
        <Brand />
        <nav aria-label={t.nav.main} className="hidden gap-[30px] md:flex">
          {LINKS.map(({ href, key }) => (
            <LocalLink
              key={href}
              href={href}
              aria-current={current(href)}
              className="border-t-2 border-transparent font-cinzel text-sm font-semibold uppercase leading-[62px] text-[#cdbe91] hover:text-lol-gold-100 aria-[current]:border-lol-gold-300 aria-[current]:text-lol-gold-100"
            >
              {t.nav[key]}
            </LocalLink>
          ))}
        </nav>
        <button
          type="button"
          aria-expanded={open}
          aria-controls="menu"
          onClick={() => setOpen(!open)}
          className="-mr-3 ml-auto p-3 font-cinzel text-sm font-semibold uppercase text-lol-gold-100 md:hidden"
        >
          {t.nav.menu}
        </button>
      </div>
      {open && (
        <nav id="menu" aria-label={t.nav.main} className="border-t border-lol-gold-500/40 px-[18px] pb-3 md:hidden">
          {LINKS.map(({ href, key }) => (
            <LocalLink
              key={href}
              href={href}
              aria-current={current(href)}
              onClick={() => setOpen(false)}
              className="block py-3 font-cinzel font-semibold text-[#cdbe91] aria-[current]:text-lol-gold-100"
            >
              {t.nav[key]}
            </LocalLink>
          ))}
        </nav>
      )}
    </header>
  );
}
