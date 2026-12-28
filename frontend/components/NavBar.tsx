"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Brand } from "./Brand";
import { barePath } from "@/lib/i18n/lang";

const LINKS = [
  { href: "/manager", label: "Manager" },
  { href: "/simulation", label: "Partida rápida" },
  { href: "/leagues", label: "Ligas" },
];

export function NavBar() {
  // No servidor o caminho vem com o idioma ("/pt/manager"); no navegador, sem.
  const pathname = barePath(usePathname());
  const [open, setOpen] = useState(false);
  const current = (href: string) => (pathname.startsWith(href) ? "page" : undefined);

  return (
    <header className="border-b border-lol-gold-500 bg-lol-bg">
      <div className="flex h-16 items-center gap-9 px-[18px] md:px-12">
        <Brand />
        <nav aria-label="Principal" className="hidden gap-[30px] md:flex">
          {LINKS.map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              aria-current={current(href)}
              className="border-t-2 border-transparent font-cinzel text-sm font-semibold uppercase leading-[62px] text-[#cdbe91] hover:text-lol-gold-100 aria-[current]:border-lol-gold-300 aria-[current]:text-lol-gold-100"
            >
              {label}
            </Link>
          ))}
        </nav>
        <button
          type="button"
          aria-expanded={open}
          aria-controls="menu"
          onClick={() => setOpen(!open)}
          className="-mr-3 ml-auto p-3 font-cinzel text-sm font-semibold uppercase text-lol-gold-100 md:hidden"
        >
          Menu
        </button>
      </div>
      {open && (
        <nav id="menu" aria-label="Principal" className="border-t border-lol-gold-500/40 px-[18px] pb-3 md:hidden">
          {LINKS.map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              aria-current={current(href)}
              onClick={() => setOpen(false)}
              className="block py-3 font-cinzel font-semibold text-[#cdbe91] aria-[current]:text-lol-gold-100"
            >
              {label}
            </Link>
          ))}
        </nav>
      )}
    </header>
  );
}
