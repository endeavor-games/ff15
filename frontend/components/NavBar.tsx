"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

interface NavItem {
  name: string;
  sublabel?: string;
  href: string;
}

const NAV_ITEMS: NavItem[] = [
  { name: "Modo Manager", sublabel: "Draft no Rift", href: "/manager" },
  { name: "Simulador Rápido", sublabel: "Custom", href: "/simulation" },
  { name: "Ligas Oficiais", sublabel: "Temporada", href: "/leagues" },
];

export function NavBar() {
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isActive = (href: string) => {
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href);
  };

  return (
    <header className="sticky top-0 z-50 w-full backdrop-blur-md bg-lol-stone-900/95 border-t-2 border-lol-gold-400/80 border-b border-lol-gold-500/40 shadow-[0_4px_20px_rgba(0,0,0,0.8)] transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Brand Logo & Name */}
          <div className="flex items-center space-x-6 h-full">
            <Link
              href="/"
              className="group flex items-center space-x-3 focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300 rounded-lg p-1"
            >
              {/* Hextech Crystal / Crest Icon */}
              <div className="relative flex items-center justify-center w-10 h-10 rounded-lg bg-gradient-to-br from-lol-gold-500/30 via-lol-stone-900 to-lol-cyan-500/30 border border-lol-gold-400 group-hover:border-lol-gold-200 group-hover:shadow-[0_0_15px_rgba(200,170,110,0.5)] transition-all duration-300">
                <svg
                  className="w-5 h-5 text-lol-gold-300 group-hover:text-lol-gold-100 transition-colors"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <polygon points="12 2 2 8.5 4 15.5 12 22 20 15.5 22 8.5 12 2" />
                  <line x1="12" y1="22" x2="12" y2="15.5" />
                  <polyline points="22 8.5 12 15.5 2 8.5" />
                  <polyline points="2 15.5 12 8.5 22 15.5" />
                  <line x1="12" y1="2" x2="12" y2="8.5" />
                </svg>
              </div>

              {/* Title & Tag */}
              <div className="flex flex-col">
                <div className="flex items-center space-x-2">
                  <span className="text-2xl font-black tracking-widest text-lol-gold font-cinzel">
                    FF15
                  </span>
                  <span className="px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-widest text-lol-cyan-200 bg-lol-cyan-900/80 border border-lol-cyan-400/50 rounded font-cinzel">
                    LoL Sim
                  </span>
                </div>
                <span className="text-[10px] text-lol-gold-300/80 font-cinzel tracking-widest -mt-0.5 uppercase">
                  Modo Manager
                </span>
              </div>
            </Link>

            {/* Desktop Navigation */}
            <nav aria-label="Navegação principal" className="hidden md:flex items-stretch h-full space-x-1 pl-4 border-l border-lol-gold-500/30">
              {NAV_ITEMS.map((item) => {
                const active = isActive(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`relative inline-flex items-center px-4 -mt-[2px] text-sm uppercase font-cinzel font-bold tracking-wider transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300 rounded-sm ${
                      active
                        ? "text-lol-gold-100 bg-gradient-to-b from-lol-gold-500/20 to-transparent border-t-2 border-lol-gold-300 shadow-[0_0_15px_rgba(200,170,110,0.2)]"
                        : "text-lol-gold-300/70 hover:text-lol-gold-100 hover:bg-lol-stone-800/60 border-t-2 border-transparent"
                    }`}
                  >
                    <span>{item.name}</span>
                    {item.sublabel && (
                      <span
                        className={`ml-2 text-[10px] px-1.5 py-0.5 rounded font-mono ${
                          active
                            ? "bg-lol-gold-300/20 text-lol-gold-200 border border-lol-gold-400/40"
                            : "bg-lol-stone-800 text-lol-gold-300/60"
                        }`}
                      >
                        {item.sublabel}
                      </span>
                    )}
                  </Link>
                );
              })}
            </nav>
          </div>

          {/* Right Section: Mobile Toggle */}
          <div className="flex items-center md:hidden">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="p-2 rounded-md text-lol-gold-300/70 hover:text-lol-gold-100 hover:bg-lol-stone-800/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300"
              aria-label="Toggle navigation menu"
              aria-expanded={mobileMenuOpen}
            >
              <svg
                className="w-5 h-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                {mobileMenuOpen ? (
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                ) : (
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M4 6h16M4 12h16M4 18h16"
                  />
                )}
              </svg>
            </button>
          </div>
        </div>
      </div>

      {/* Mobile navigation drawer */}
      {mobileMenuOpen && (
        <nav
          aria-label="Menu mobile"
          className="md:hidden px-4 pt-2 pb-3 space-y-1 border-t border-lol-gold-500/30 bg-lol-stone-900/98 backdrop-blur-md"
        >
          {NAV_ITEMS.map((item) => {
            const active = isActive(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center justify-between px-3 py-2.5 rounded text-sm uppercase font-cinzel font-bold tracking-wider transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300 ${
                  active
                    ? "text-lol-gold-100 bg-gradient-to-r from-lol-gold-500/20 to-transparent border-l-2 border-lol-gold-300 shadow-[0_0_15px_rgba(200,170,110,0.15)]"
                    : "text-lol-gold-300/70 hover:text-lol-gold-100 hover:bg-lol-stone-800/60 border-l-2 border-transparent"
                }`}
              >
                <span>{item.name}</span>
                {item.sublabel && (
                  <span
                    className={`text-xs px-2 py-0.5 rounded font-mono ${
                      active
                        ? "bg-lol-gold-300/20 text-lol-gold-200 border border-lol-gold-400/40"
                        : "bg-lol-stone-800 text-lol-gold-300/60"
                    }`}
                  >
                    {item.sublabel}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>
      )}
    </header>
  );
}
