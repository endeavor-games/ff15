import Link from "next/link";

export function Footer() {
  return (
    <footer className="w-full mt-auto bg-lol-stone-900/95 border-t border-lol-gold-500/30 text-lol-gold-100">
      {/* Barra de Métricas do Acervo */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 border-b border-lol-gold-500/20">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">5</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Ligas Oficiais</div>
          </div>
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">50</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Equipes Reais</div>
          </div>
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">261+</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Pro-Players Autênticos</div>
          </div>
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">173</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Campeões Canônicos</div>
          </div>
        </div>
      </div>

      {/* Grid Principal de Informações */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-4 gap-8">
        {/* Coluna 1: Missão & Disclaimer */}
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <span className="font-cinzel text-xl font-bold tracking-wider text-lol-gold-200">FF15</span>
            <span className="px-1.5 py-0.5 text-xs font-mono font-semibold rounded bg-lol-gold-500/20 text-lol-gold-300 border border-lol-gold-500/40">
              v2.0
            </span>
          </div>
          <p className="text-xs text-lol-stone-300 leading-relaxed">
            Simulador competitivo e draft do League of Legends. Cruzando eras competitivas com 100% de elencos, jogadores e estatísticas reais.
          </p>
          <p className="text-[11px] text-lol-stone-400 leading-tight">
            FF15 não é endossado pela Riot Games e não reflete as opiniões da Riot Games ou de qualquer pessoa oficialmente envolvida na gestão de suas propriedades. League of Legends e todas as marcas associadas são marcas registradas da Riot Games, Inc.
          </p>
        </div>

        {/* Coluna 2: Guia do Jogo */}
        <div>
          <h4 className="font-cinzel text-sm font-bold tracking-wider text-lol-gold-200 border-l-2 border-lol-gold-400 pl-2 mb-4">
            Guia do Jogo
          </h4>
          <ul className="space-y-2 text-xs">
            <li>
              <Link href="/como-jogar" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Como Jogar
              </Link>
            </li>
            <li>
              <Link href="/como-jogar#draft" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Regras do Draft & Rerolls
              </Link>
            </li>
            <li>
              <Link href="/como-jogar#elos" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Guia dos 9 Elos de Overall
              </Link>
            </li>
            <li>
              <Link href="/como-jogar#desafiante" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Modo Desafiante às Cegas
              </Link>
            </li>
          </ul>
        </div>

        {/* Coluna 3: Institucional */}
        <div>
          <h4 className="font-cinzel text-sm font-bold tracking-wider text-lol-gold-200 border-l-2 border-lol-gold-400 pl-2 mb-4">
            Institucional
          </h4>
          <ul className="space-y-2 text-xs">
            <li>
              <Link href="/sobre" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Sobre o Projeto
              </Link>
            </li>
            <li>
              <Link href="/faq" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Perguntas Frequentes (FAQ)
              </Link>
            </li>
            <li>
              <Link href="/termos" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Termos de Uso
              </Link>
            </li>
            <li>
              <Link href="/privacidade" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Privacidade & Dados
              </Link>
            </li>
          </ul>
        </div>

        {/* Coluna 4: Fontes & Admin */}
        <div>
          <h4 className="font-cinzel text-sm font-bold tracking-wider text-lol-gold-200 border-l-2 border-lol-gold-400 pl-2 mb-4">
            Fontes & Sistema
          </h4>
          <ul className="space-y-2 text-xs">
            <li>
              <a
                href="https://lol.fandom.com"
                target="_blank"
                rel="noreferrer"
                className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors"
              >
                Leaguepedia Cargo API
              </a>
            </li>
            <li>
              <a
                href="https://oracleselixir.com"
                target="_blank"
                rel="noreferrer"
                className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors"
              >
                Oracle&apos;s Elixir
              </a>
            </li>
            <li className="pt-2">
              <Link
                href="/admin"
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded border border-lol-gold-500/40 bg-lol-gold-500/10 text-lol-gold-300 hover:bg-lol-gold-500/20 hover:text-lol-gold-100 text-xs font-semibold transition-all"
              >
                ⚙️ Painel Admin
              </Link>
            </li>
          </ul>
        </div>
      </div>

      {/* Barra Inferior */}
      <div className="border-t border-lol-stone-800 bg-lol-stone-950/80 py-4 px-4 sm:px-6 text-center text-xs text-lol-stone-400 flex flex-col sm:flex-row justify-between items-center max-w-7xl mx-auto gap-2">
        <div>© 2026 FF15. Dados competitivos da temporada 2024.</div>
        <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-lol-stone-400">
          <a
            href="https://endeavor-games.github.io/website/sobre"
            className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors"
          >
            Feito pela Endeavor Games
          </a>
          <span>•</span>
          <span>100% Open Source</span>
          <span>•</span>
          <span className="text-lol-cyan-400 font-mono">Hextech Engine v2</span>
        </div>
      </div>
    </footer>
  );
}
