import Link from "next/link";

export default function SobrePage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 space-y-10">
      {/* Header */}
      <div className="space-y-3">
        <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
          Sobre o FF15
        </div>
        <h1 className="text-3xl sm:text-4xl font-cinzel font-bold tracking-wider text-lol-gold-100">
          O &ldquo;7a0 do LoL&rdquo; — Autenticidade e Dados Reais
        </h1>
        <p className="text-sm sm:text-base text-lol-stone-300 leading-relaxed">
          Nascido da paixão pelo League of Legends competitivo e pela precisão estatística, o FF15 é um projeto independente que transforma dados reais em uma experiência estratégica imersiva de Manager e Simulação.
        </p>
      </div>

      {/* Pilares */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 space-y-3">
          <h2 className="text-lg font-cinzel font-bold text-lol-gold-200">
            📊 Zero Dados Sintéticos
          </h2>
          <p className="text-xs text-lol-stone-300 leading-relaxed">
            Diferente de outros jogos que utilizam nomes fictícios ou números arbitrários, o FF15 indexa 261+ pro-players e 50 organizações reais de 2024 através do ecossistema de APIs da Riot Games, Leaguepedia e Oracle&apos;s Elixir.
          </p>
        </div>

        <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 space-y-3">
          <h2 className="text-lg font-cinzel font-bold text-lol-gold-200">
            ⚖️ Motor de Rating V2
          </h2>
          <p className="text-xs text-lol-stone-300 leading-relaxed">
            As notas de Overall não são palpites: derivam de z-scores bayesianos normalizados por rota (Top, Jungle, Mid, ADC, Sup), corrigidos pela força competitiva de cada liga e premiados por títulos reais conquistados.
          </p>
        </div>

        <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 space-y-3">
          <h2 className="text-lg font-cinzel font-bold text-lol-gold-200">
            🛡️ Química e Entrosamento
          </h2>
          <p className="text-xs text-lol-stone-300 leading-relaxed">
            A sinergia entre jogadores é calculada examinando histórico de lineups e nacionalidades. Juntar atletas compatíveis multiplica o potencial do time na decisão de playoffs.
          </p>
        </div>

        <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 space-y-3">
          <h2 className="text-lg font-cinzel font-bold text-lol-gold-200">
            🎲 Simulação Dinâmica de Partidas
          </h2>
          <p className="text-xs text-lol-stone-300 leading-relaxed">
            A vitória nunca é 100% garantida: o motor de simulação avalia força por rota, momentos do jogo (early game, mid game, team fights de Barão e Ancião) e permite zebras históricas emocionantes.
          </p>
        </div>
      </div>

      {/* Manifesto */}
      <div className="bg-lol-stone-950/80 border-l-4 border-lol-gold-400 p-6 rounded-r-lg space-y-3">
        <h3 className="font-cinzel text-base font-bold text-lol-gold-100">
          Compromisso com a Comunidade
        </h3>
        <p className="text-xs text-lol-stone-300 leading-relaxed">
          O FF15 é gratuito, livre de anúncios invasivos e projetado para fãs de esports, criadores de conteúdo e analistas que gostam de teorizar escalações e testar hipóteses do tipo: <em>&ldquo;Como o Faker de 2024 jogaria com a rota inferior da G2?&rdquo;</em>.
        </p>
        <div className="pt-2">
          <Link
            href="/como-jogar"
            className="text-xs text-lol-gold-400 font-semibold hover:text-lol-gold-200 transition-colors"
          >
            Descubra as regras e mecânicas no Guia do Jogo →
          </Link>
        </div>
      </div>
    </div>
  );
}
