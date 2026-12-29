import { NextResponse, type NextRequest } from "next/server";
import { decide, LANG_COOKIE } from "@/lib/i18n/lang";

// Desligado até o site inteiro estar traduzido.
const AUTO_ENGLISH = false;

export function middleware(request: NextRequest) {
  const decision = decide({
    pathname: request.nextUrl.pathname,
    cookie: request.cookies.get(LANG_COOKIE)?.value,
    accept: request.headers.get("accept-language"),
    auto: AUTO_ENGLISH,
  });
  if (decision.kind === "next") return NextResponse.next();

  const url = request.nextUrl.clone();
  url.pathname = decision.path;
  if (decision.kind === "rewrite") return NextResponse.rewrite(url);
  // Depende do cookie e do navegador: a resposta não pode ficar em cache.
  return NextResponse.redirect(url, { status: 307, headers: { "Cache-Control": "no-store" } });
}

export const config = { matcher: ["/((?!api/|_next/|.*\\..*).*)"] };
