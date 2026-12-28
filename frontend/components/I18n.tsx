"use client";

import Link from "next/link";
import { createContext, useContext, type ComponentProps, type ReactNode } from "react";
import { dict, type Dict } from "@/lib/i18n";
import { localPath, type Lang } from "@/lib/i18n/lang";

// Só o idioma vem do servidor: o dicionário tem funções, que não atravessam para o navegador.
const LangContext = createContext<Lang>("pt");

export function I18nProvider({ lang, children }: { lang: Lang; children: ReactNode }) {
  return <LangContext.Provider value={lang}>{children}</LangContext.Provider>;
}

export function useLang(): Lang {
  return useContext(LangContext);
}

export function useT(): Dict {
  return dict(useLang());
}

export function LocalLink({ href, ...props }: Omit<ComponentProps<typeof Link>, "href"> & { href: string }) {
  return <Link {...props} href={localPath(href, useLang())} />;
}
