import Link from "next/link";

const PAGES = [
  { href: "/como-jogar", label: "Como jogar" },
  { href: "/sobre", label: "Sobre" },
  { href: "/faq", label: "Perguntas" },
  { href: "/termos", label: "Termos" },
  { href: "/privacidade", label: "Privacidade" },
  { href: "/creditos", label: "Créditos" },
  { href: "/admin", label: "Admin" },
];

const outside = "underline decoration-lol-gold-500 underline-offset-4 hover:text-lol-gold-100";

export function Footer() {
  return (
    <footer className="mt-16 border-t border-lol-gold-500/50 px-[18px] py-8 text-[15px] md:px-12">
      <nav aria-label="Rodapé" className="flex flex-wrap gap-x-7 gap-y-1">
        {PAGES.map(({ href, label }) => (
          <Link key={href} href={href} className="py-1.5 text-lol-gold-100 hover:text-lol-gold-300">
            {label}
          </Link>
        ))}
      </nav>
      <p className="mt-5 max-w-[80ch]">
        Dados da{" "}
        <a href="https://lol.fandom.com" className={outside}>
          Leaguepedia
        </a>{" "}
        e do{" "}
        <a href="https://oracleselixir.com" className={outside}>
          Oracle&apos;s Elixir
        </a>
        . Feito pela{" "}
        <a href="https://endeavor-games.github.io/website/sobre" className={outside}>
          Endeavor Games
        </a>
        .
      </p>
      <p className="mt-3 max-w-[80ch] text-sm text-[#8f8b7c]">
        FF15 não é endossado pela Riot Games e não reflete as opiniões da Riot Games ou de qualquer pessoa
        oficialmente envolvida na gestão de suas propriedades. League of Legends e todas as marcas associadas são
        marcas registradas da Riot Games, Inc.
      </p>
    </footer>
  );
}
