"use client";

import { usePathname } from "next/navigation";
import { useLang } from "./I18n";
import { dict } from "@/lib/i18n";
import { barePath, LANG_COOKIE, localPath } from "@/lib/i18n/lang";

export function LanguageLink({ className }: { className: string }) {
  const lang = useLang();
  const path = barePath(usePathname());
  if (path.startsWith("/admin")) return null;

  const other = lang === "pt" ? "en" : "pt";
  const { locale } = dict(other);
  const href = localPath(path, other);

  // <a> com carga completa: um link pré-carregado poderia guardar o redirecionamento de volta.
  return (
    <a
      href={href}
      lang={locale}
      hrefLang={locale}
      className={className}
      onClick={(e) => {
        document.cookie = `${LANG_COOKIE}=${other}; Max-Age=31536000; Path=/; SameSite=Lax`;
        e.currentTarget.href = href + location.search;
      }}
    >
      {dict(lang).footer.otherLanguage}
    </a>
  );
}
