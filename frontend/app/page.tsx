import Link from "next/link";

export default function HomePage() {
  return (
    <div className="relative overflow-hidden">
      {/* Background Decorative Glow Elements */}
      <div className="absolute -top-40 left-1/2 -translate-x-1/2 w-[700px] h-[700px] bg-gradient-to-b from-lol-gold-500/20 via-lol-cyan-500/10 to-transparent rounded-full blur-3xl pointer-events-none" />
      <div className="absolute top-1/3 -left-40 w-96 h-96 bg-lol-cyan-500/15 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute top-2/3 -right-40 w-96 h-96 bg-lol-gold-500/15 rounded-full blur-3xl pointer-events-none" />

      {/* Hero Section */}
      <section className="relative pt-16 pb-20 sm:pt-28 sm:pb-32 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto text-center">
        {/* Top Badge */}
        <div className="inline-flex items-center space-x-2.5 px-4 py-1.5 rounded-full text-xs font-cinzel font-bold uppercase tracking-widest bg-lol-gold-500/20 text-lol-gold-200 border border-lol-gold-400/50 mb-8 shadow-[0_0_15px_rgba(200,170,110,0.3)]">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-lol-gold-300 opacity-75" />
            <span className="relative inline-flex rounded-full h-2 w-2 bg-lol-gold-400" />
          </span>
          <span>Temporada Competitiva • Modo Manager</span>
        </div>

        {/* Main Hero Headline */}
        <h1 className="text-4xl sm:text-6xl lg:text-7xl font-cinzel font-black tracking-widest text-lol-gold max-w-5xl mx-auto leading-tight sm:leading-none uppercase drop-shadow-[0_4px_12px_rgba(0,0,0,0.9)]">
          Escale seu Quinteto no League of Legends
        </h1>

        {/* Hero Subtitle */}
        <p className="mt-6 text-base sm:text-xl font-cinzel text-lol-gold-200/80 max-w-3xl mx-auto leading-relaxed tracking-wide">
          Participe do draft tático por rodadas diretamente no Summoner&apos;s Rift.
          Selecione lendas mundiais (LCK, LPL, LEC, LCS e CBLOL), otimize sinergias
          de equipe e forme a escalação suprema.
        </p>

        {/* Call to Action Group */}
        <div className="mt-10 flex items-center justify-center gap-4 max-w-md mx-auto">
          {/* Primary CTA: Modo Manager */}
          <Link
            href="/manager"
            className="w-full sm:w-auto px-10 py-4 rounded-xl font-cinzel font-bold text-base tracking-widest uppercase transition-all duration-200 lol-btn-gold active:scale-[0.98] flex items-center justify-center space-x-3 shadow-[0_0_30px_rgba(200,170,110,0.5)] group"
          >
            <svg
              className="w-5 h-5 text-lol-stone-950 group-hover:scale-110 transition-transform"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polygon points="5 3 19 12 5 21 5 3" />
            </svg>
            <span>Entrar no Modo Manager</span>
          </Link>
        </div>

        {/* Feature Highlights Grid */}
        <div className="mt-20 sm:mt-28 grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8 text-left">
          {/* Card 1: Draft Tático no Rift */}
          <div className="relative rounded-2xl lol-frame border-2 border-lol-gold-500/60 p-6 sm:p-8 transition-all duration-300 hover:-translate-y-1 hover:border-lol-gold-300 hover:shadow-[0_0_25px_rgba(200,170,110,0.3)] group overflow-hidden">
            <div className="lol-corner-tl" />
            <div className="lol-corner-tr" />
            <div className="lol-corner-bl" />
            <div className="lol-corner-br" />

            <div className="w-12 h-12 rounded-xl bg-lol-gold-500/20 border border-lol-gold-400/50 flex items-center justify-center text-lol-gold-300 mb-5 group-hover:scale-110 transition-transform shadow-[0_0_12px_rgba(200,170,110,0.3)]">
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
            <h2 className="text-xl font-cinzel font-bold text-lol-gold mb-2 uppercase tracking-wide">
              Draft Tático no Rift
            </h2>
            <p className="text-sm font-cinzel text-lol-gold-300/75 leading-relaxed">
              Posicione Top, Jungle, Mid, ADC e Support nas rotas canônicas do Summoner&apos;s
              Rift. Gerencie re-rolls táticos globais e feche seu quinteto titular em 5 rodadas.
            </p>
            <div className="mt-6 pt-4 border-t border-lol-gold-500/30">
              <Link
                href="/manager"
                className="text-xs font-cinzel font-bold uppercase tracking-widest text-lol-gold-200 hover:text-white flex items-center gap-1.5"
              >
                <span>Jogar Draft</span>
                <span>→</span>
              </Link>
            </div>
          </div>

          {/* Card 2: 344 Pro-Players Autênticos */}
          <div className="relative rounded-2xl lol-frame border-2 border-lol-gold-500/60 p-6 sm:p-8 transition-all duration-300 hover:-translate-y-1 hover:border-lol-cyan-300 hover:shadow-[0_0_25px_rgba(10,200,185,0.3)] group overflow-hidden">
            <div className="lol-corner-tl" />
            <div className="lol-corner-tr" />
            <div className="lol-corner-bl" />
            <div className="lol-corner-br" />

            <div className="w-12 h-12 rounded-xl bg-lol-cyan-900/60 border border-lol-cyan-400/50 flex items-center justify-center text-lol-cyan-300 mb-5 group-hover:scale-110 transition-transform shadow-[0_0_12px_rgba(10,200,185,0.3)]">
              <svg
                className="w-6 h-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                <circle cx="9" cy="7" r="4" />
                <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                <path d="M16 3.13a4 4 0 0 1 0 7.75" />
              </svg>
            </div>
            <h2 className="text-xl font-cinzel font-bold text-lol-cyan mb-2 uppercase tracking-wide">
              344 Pro-Players Reais
            </h2>
            <p className="text-sm font-cinzel text-lol-gold-300/75 leading-relaxed">
              Faker, Chovy, Caps, Gumayusi, Robo, TitaN e as estrelas mundiais do cenário
              competitivo com notas de overall de 50 a 99 calibradas por estatísticas oficiais.
            </p>
            <div className="mt-6 pt-4 border-t border-lol-gold-500/30">
              <Link
                href="/manager"
                className="text-xs font-cinzel font-bold uppercase tracking-widest text-lol-cyan-200 hover:text-white flex items-center gap-1.5"
              >
                <span>Ver Jogadores</span>
                <span>→</span>
              </Link>
            </div>
          </div>

          {/* Card 3: Química e Sinergia */}
          <div className="relative rounded-2xl lol-frame border-2 border-lol-gold-500/60 p-6 sm:p-8 transition-all duration-300 hover:-translate-y-1 hover:border-lol-gold-300 hover:shadow-[0_0_25px_rgba(200,170,110,0.3)] group overflow-hidden">
            <div className="lol-corner-tl" />
            <div className="lol-corner-tr" />
            <div className="lol-corner-bl" />
            <div className="lol-corner-br" />

            <div className="w-12 h-12 rounded-xl bg-purple-950/60 border border-purple-500/50 flex items-center justify-center text-purple-300 mb-5 group-hover:scale-110 transition-transform shadow-[0_0_12px_rgba(168,85,247,0.3)]">
              <svg
                className="w-6 h-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" />
              </svg>
            </div>
            <h2 className="text-xl font-cinzel font-bold text-lol-gold mb-2 uppercase tracking-wide">
              Química de Equipe
            </h2>
            <p className="text-sm font-cinzel text-lol-gold-300/75 leading-relaxed">
              Combine jogadores da mesma organização ou nacionalidade para desbloquear
              bônus de entrosamento em combate e elevar o desempenho do seu quinteto.
            </p>
            <div className="mt-6 pt-4 border-t border-lol-gold-500/30">
              <Link
                href="/manager"
                className="text-xs font-cinzel font-bold uppercase tracking-widest text-lol-gold-200 hover:text-white flex items-center gap-1.5"
              >
                <span>Explorar Sinergias</span>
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
