"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface NavItem {
  name: string;
  sublabel?: string;
  href: string;
}

const NAV_ITEMS: NavItem[] = [
  { name: "Modo Manager", sublabel: "Draft", href: "/manager" },
  { name: "Simulação Rápida", href: "/simulation" },
  { name: "Ligas & Tabelas", href: "/leagues" },
];

type ApiStatus = "checking" | "online" | "offline";

export function NavBar() {
  const pathname = usePathname();
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    let isMounted = true;

    async function checkHealth() {
      try {
        const res = await api.getHealth();
        if (isMounted) {
          if (res?.status === "ok" || res?.status === "healthy") {
            setApiStatus("online");
          } else {
            setApiStatus("offline");
          }
        }
      } catch {
        if (isMounted) {
          setApiStatus("offline");
        }
      }
    }

    checkHealth();
    const interval = setInterval(checkHealth, 15000);

    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  const isActive = (href: string) => {
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href);
  };

  return (
    <header className="sticky top-0 z-50 w-full backdrop-blur-md bg-slate-950/80 border-b border-slate-800/80 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Brand Logo & Name */}
          <div className="flex items-center space-x-6">
            <Link
              href="/"
              className="group flex items-center space-x-3 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 rounded-lg p-1"
            >
              {/* Hextech Crystal / Crest Icon */}
              <div className="relative flex items-center justify-center w-10 h-10 rounded-lg bg-gradient-to-br from-amber-500/20 via-slate-900 to-cyan-500/20 border border-amber-500/40 group-hover:border-amber-400 group-hover:shadow-[0_0_12px_rgba(200,170,110,0.4)] transition-all duration-300">
                <svg
                  className="w-5 h-5 text-amber-400 group-hover:text-amber-300 transition-colors"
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
                  <span className="text-xl font-black tracking-wider bg-gradient-to-r from-amber-300 via-yellow-400 to-amber-500 bg-clip-text text-transparent group-hover:brightness-110 transition-all">
                    FF15
                  </span>
                  <span className="px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-widest text-cyan-400 bg-cyan-950/60 border border-cyan-800/60 rounded">
                    LoL Sim
                  </span>
                </div>
                <span className="text-[11px] text-slate-400 tracking-tight -mt-0.5">
                  Manager & Simulator
                </span>
              </div>
            </Link>

            {/* Desktop Navigation */}
            <nav className="hidden md:flex items-center space-x-1 pl-4 border-l border-slate-800">
              {NAV_ITEMS.map((item) => {
                const active = isActive(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`relative px-3 py-1.5 rounded-md text-sm font-medium transition-all duration-200 ${
                      active
                        ? "text-amber-300 bg-amber-500/10 border border-amber-500/30 shadow-[0_0_10px_rgba(200,170,110,0.15)]"
                        : "text-slate-300 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent"
                    }`}
                  >
                    <span>{item.name}</span>
                    {item.sublabel && (
                      <span
                        className={`ml-1.5 text-xs px-1.5 py-0.5 rounded ${
                          active
                            ? "bg-amber-400/20 text-amber-300"
                            : "bg-slate-800 text-slate-400"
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

          {/* Right Section: Live Backend Status + Mobile Toggle */}
          <div className="flex items-center space-x-3">
            {/* Live Backend Status Indicator */}
            <div
              role="status"
              aria-live="polite"
              className={`flex items-center space-x-2 px-2.5 py-1 rounded-full text-xs font-medium border transition-colors ${
                apiStatus === "online"
                  ? "bg-emerald-950/50 border-emerald-500/30 text-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.15)]"
                  : apiStatus === "offline"
                  ? "bg-rose-950/50 border-rose-500/30 text-rose-400 shadow-[0_0_8px_rgba(244,63,94,0.15)]"
                  : "bg-amber-950/50 border-amber-500/30 text-amber-400"
              }`}
              title={
                apiStatus === "online"
                  ? "Backend operacional (API Online)"
                  : apiStatus === "offline"
                  ? "Backend inacessível (API Offline). Verifique se o servidor FastAPI está em execução."
                  : "Verificando conexão com o backend..."
              }
            >
              <span className="relative flex h-2 w-2">
                {apiStatus === "online" && (
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                )}
                {apiStatus === "offline" && (
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75" />
                )}
                <span
                  className={`relative inline-flex rounded-full h-2 w-2 ${
                    apiStatus === "online"
                      ? "bg-emerald-500"
                      : apiStatus === "offline"
                      ? "bg-rose-500"
                      : "bg-amber-500"
                  }`}
                />
              </span>
              <span className="font-mono">
                {apiStatus === "online"
                  ? "API Online"
                  : apiStatus === "offline"
                  ? "API Offline"
                  : "API..."}
              </span>
            </div>

            {/* Mobile menu hamburger button */}
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="md:hidden p-2 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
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
          className="md:hidden px-4 pt-2 pb-3 space-y-1 border-t border-slate-800/80 bg-slate-950/95 backdrop-blur-md"
        >
          {NAV_ITEMS.map((item) => {
            const active = isActive(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center justify-between px-3 py-2 rounded-md text-base font-medium transition-colors ${
                  active
                    ? "text-amber-300 bg-amber-500/10 border border-amber-500/30"
                    : "text-slate-300 hover:text-white hover:bg-slate-800/60"
                }`}
              >
                <span>{item.name}</span>
                {item.sublabel && (
                  <span
                    className={`text-xs px-2 py-0.5 rounded ${
                      active
                        ? "bg-amber-400/20 text-amber-300"
                        : "bg-slate-800 text-slate-400"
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
