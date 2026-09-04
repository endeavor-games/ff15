import Link from "next/link";

export default function HomePage() {
  return (
    <div className="relative overflow-hidden">
      {/* Background Decorative Glow Elements */}
      <div className="absolute -top-40 left-1/2 -translate-x-1/2 w-[600px] h-[600px] bg-gradient-to-b from-amber-500/15 via-cyan-500/10 to-transparent rounded-full blur-3xl pointer-events-none" />
      <div className="absolute top-1/3 -left-40 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute top-2/3 -right-40 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Hero Section */}
      <section className="relative pt-16 pb-20 sm:pt-24 sm:pb-28 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto text-center">
        {/* Top Badges */}
        <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full text-xs font-bold uppercase tracking-wider bg-amber-500/10 text-amber-300 border border-amber-500/30 mb-8 glow-gold-sm">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2 w-2 bg-amber-500" />
          </span>
          <span>Temporada 2024 / 2025 • Modo Manager & Simulator</span>
        </div>

        {/* Main Hero Headline */}
        <h1 className="text-4xl sm:text-6xl lg:text-7xl font-black tracking-tight text-white max-w-5xl mx-auto leading-tight sm:leading-none">
          Assuma o Controle do{" "}
          <span className="bg-gradient-to-r from-amber-300 via-yellow-400 to-amber-500 bg-clip-text text-transparent">
            League of Legends
          </span>
        </h1>

        {/* Hero Subtitle */}
        <p className="mt-6 text-base sm:text-xl text-slate-300 max-w-3xl mx-auto leading-relaxed">
          Escale seu quinteto titular em drafts por rodadas no Summoner&apos;s Rift,
          otimize o entrosamento e a química de equipe, e dispute partidas Bo1,
          Bo3 e Bo5 com simulações orientadas por dados de pro-players reais.
        </p>

        {/* Call to Action Group */}
        <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4 max-w-xl mx-auto">
          {/* Primary CTA: Modo Manager */}
          <Link
            href="/manager"
            className="w-full sm:w-auto px-8 py-4 rounded-xl font-black text-sm uppercase tracking-wider transition-all duration-200 bg-gradient-to-r from-amber-500 via-amber-400 to-yellow-500 hover:brightness-110 text-slate-950 shadow-[0_0_20px_rgba(200,170,110,0.4)] hover:shadow-[0_0_30px_rgba(200,170,110,0.6)] active:scale-[0.98] flex items-center justify-center space-x-2.5 group"
          >
            <svg
              className="w-5 h-5 text-slate-950 group-hover:scale-110 transition-transform"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polygon points="5 3 19 12 5 21 5 3" />
            </svg>
            <span>Jogar Modo Manager</span>
          </Link>

          {/* Secondary CTA: Simulação Rápida */}
          <Link
            href="/simulation"
            className="w-full sm:w-auto px-6 py-4 rounded-xl font-bold text-sm uppercase tracking-wider transition-all duration-200 bg-slate-900/90 hover:bg-slate-800 text-slate-100 border border-slate-700 hover:border-cyan-500/50 hover:text-cyan-300 active:scale-[0.98] flex items-center justify-center space-x-2"
          >
            <svg
              className="w-4 h-4 text-cyan-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M14.5 17.5L3 6V3h3l11.5 11.5" />
              <path d="M13 19l6-6" />
              <path d="M16 16l4 4" />
              <path d="M19 21l2-2" />
            </svg>
            <span>Simulação Rápida</span>
          </Link>

          {/* Secondary CTA: Ligas e Tabelas */}
          <Link
            href="/leagues"
            className="w-full sm:w-auto px-6 py-4 rounded-xl font-bold text-sm uppercase tracking-wider transition-all duration-200 bg-slate-900/90 hover:bg-slate-800 text-slate-100 border border-slate-700 hover:border-amber-500/50 hover:text-amber-300 active:scale-[0.98] flex items-center justify-center space-x-2"
          >
            <svg
              className="w-4 h-4 text-amber-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6" />
              <path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18" />
              <path d="M4 22h16" />
              <path d="M10 14.66V17c0 .55-.45 1-1 1H7" />
              <path d="M14 14.66V17c0 .55.45 1 1 1h2" />
              <path d="M18 2H6v7a6 6 0 0 0 12 0V2Z" />
            </svg>
            <span>Ligas e Tabelas</span>
          </Link>
        </div>

        {/* Feature Highlights Grid */}
        <div className="mt-20 sm:mt-28 grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8 text-left">
          {/* Card 1: Draft Tático */}
          <div className="relative rounded-2xl bg-slate-900/80 backdrop-blur border border-slate-800 hover:border-amber-500/40 p-6 sm:p-8 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl group">
            <div className="w-12 h-12 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400 mb-5 group-hover:scale-110 transition-transform">
              <svg
                className="w-6 h-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <polygon points="12 2 21 12 12 22 3 12" />
                <circle cx="12" cy="12" r="3" />
              </svg>
            </div>
            <h2 className="text-xl font-bold text-white mb-2 group-hover:text-amber-300 transition-colors">
              Draft Tático no Rift
            </h2>
            <p className="text-sm text-slate-400 leading-relaxed">
              Posicione Top, Jungle, Mid, ADC e Support diretamente no Summoner&apos;s
              Rift. Avalie notas overall de 50 a 99, utilize re-rolls táticos e
              busque a química perfeita por time e região de origem.
            </p>
            <div className="mt-6 pt-4 border-t border-slate-800/80">
              <Link
                href="/manager"
                className="text-xs font-bold uppercase tracking-wider text-amber-400 hover:text-amber-300 flex items-center gap-1.5"
              >
                <span>Experimentar Draft</span>
                <span>→</span>
              </Link>
            </div>
          </div>

          {/* Card 2: Engine de Simulação */}
          <div className="relative rounded-2xl bg-slate-900/80 backdrop-blur border border-slate-800 hover:border-cyan-500/40 p-6 sm:p-8 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl group">
            <div className="w-12 h-12 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400 mb-5 group-hover:scale-110 transition-transform">
              <svg
                className="w-6 h-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 14 14" />
              </svg>
            </div>
            <h2 className="text-xl font-bold text-white mb-2 group-hover:text-cyan-300 transition-colors">
              Engine de Simulação LoL
            </h2>
            <p className="text-sm text-slate-400 leading-relaxed">
              Simulações dinâmicas calculando bola de neve (snowball), momentum de
              fases (early, mid e late game) e o impacto real do entrosamento
              coletivo e liderança de rota.
            </p>
            <div className="mt-6 pt-4 border-t border-slate-800/80">
              <Link
                href="/simulation"
                className="text-xs font-bold uppercase tracking-wider text-cyan-400 hover:text-cyan-300 flex items-center gap-1.5"
              >
                <span>Simular Partida</span>
                <span>→</span>
              </Link>
            </div>
          </div>

          {/* Card 3: Ligas Regionais */}
          <div className="relative rounded-2xl bg-slate-900/80 backdrop-blur border border-slate-800 hover:border-purple-500/40 p-6 sm:p-8 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl group">
            <div className="w-12 h-12 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center text-purple-400 mb-5 group-hover:scale-110 transition-transform">
              <svg
                className="w-6 h-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                <circle cx="9" cy="7" r="4" />
                <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
                <path d="M16 3.13a4 4 0 0 1 0 7.75" />
              </svg>
            </div>
            <h2 className="text-xl font-bold text-white mb-2 group-hover:text-purple-300 transition-colors">
              Ligas Regionais & Torneios
            </h2>
            <p className="text-sm text-slate-400 leading-relaxed">
              Acompanhe splits competitivos de CBLOL, LCK, LPL, LEC e LCS.
              Tabelas de classificação com critérios de desempate oficiais e
              chaveamento de playoffs com dupla eliminação.
            </p>
            <div className="mt-6 pt-4 border-t border-slate-800/80">
              <Link
                href="/leagues"
                className="text-xs font-bold uppercase tracking-wider text-purple-400 hover:text-purple-300 flex items-center gap-1.5"
              >
                <span>Explorar Ligas</span>
                <span>→</span>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Bottom Callout Banner */}
      <section className="border-t border-slate-800/80 bg-slate-950/60 py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto rounded-3xl border border-amber-500/30 bg-gradient-to-r from-amber-950/20 via-slate-900 to-cyan-950/20 p-8 sm:p-10 flex flex-col sm:flex-row items-center justify-between gap-6 shadow-2xl">
          <div className="space-y-1 text-center sm:text-left">
            <h3 className="text-xl sm:text-2xl font-black text-white">
              Pronto para montar sua dinastia?
            </h3>
            <p className="text-sm text-slate-400">
              Inicie um novo draft agora mesmo e conquiste o Summoner&apos;s Rift.
            </p>
          </div>
          <Link
            href="/manager"
            className="px-6 py-3 rounded-xl font-bold text-sm uppercase tracking-wider bg-amber-400 hover:bg-amber-300 text-slate-950 transition-all shadow-[0_0_15px_rgba(200,170,110,0.3)] active:scale-[0.98] whitespace-nowrap"
          >
            Iniciar Draft Agora
          </Link>
        </div>
      </section>
    </div>
  );
}
