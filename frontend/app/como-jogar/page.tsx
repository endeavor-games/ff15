import Link from "next/link";
import { RANKED_TIERS } from "@/lib/tiers";

export default function ComoJogarPage() {
  const tiersList = Object.values(RANKED_TIERS);

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-12 space-y-12">
      {/* Header */}
      <div className="text-center space-y-3">
        <h1 className="text-3xl sm:text-4xl font-cinzel font-bold tracking-wider text-lol-gold-100">
          Como Jogar o FF15
        </h1>
        <p className="text-sm sm:text-base text-lol-stone-300 max-w-2xl mx-auto">
          Monte sua escalação dos sonhos, gerencie a sinergia entre os pro-players e conquiste o troféu mundial em um simulador 100% autêntico.
        </p>
      </div>

      {/* 3 Passos Fundamentais */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Passo 1 */}
        <div className="bg-lol-stone-900/80 border border-lol-gold-500/30 rounded-lg p-6 relative overflow-hidden flex flex-col justify-between">
          <div className="absolute top-0 right-0 w-24 h-24 bg-lol-gold-500/5 rounded-full blur-2xl -mr-8 -mt-8 pointer-events-none" />
          <div className="space-y-3">
            <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
              Passo 01
            </div>
            <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
              Drafte no Rift
            </h2>
            <p className="text-xs text-lol-stone-300 leading-relaxed">
              Em cada uma das 5 rodadas, escolha uma carta para preencher uma rota em aberto (TOP, JUNGLE, MID, ADC ou SUPPORT). Use seus 3 re-rolls com sabedoria para buscar jogadores de maior prestígio.
            </p>
            <div className="pt-2 text-xs text-lol-cyan-400 font-semibold">
              Desafio às Cegas: no modo Desafiante, os Overalls ficam ocultos até o trancamento do elenco!
            </div>
          </div>
        </div>

        {/* Passo 2 */}
        <div className="bg-lol-stone-900/80 border border-lol-gold-500/30 rounded-lg p-6 relative overflow-hidden flex flex-col justify-between">
          <div className="absolute top-0 right-0 w-24 h-24 bg-lol-gold-500/5 rounded-full blur-2xl -mr-8 -mt-8 pointer-events-none" />
          <div className="space-y-3">
            <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
              Passo 02
            </div>
            <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
              Entrose seu Time
            </h2>
            <p className="text-xs text-lol-stone-300 leading-relaxed">
              O poder do seu elenco não depende apenas de estrelas individuais. Jogadores que dividem a mesma nacionalidade ou que jogam na mesma equipe e liga real recebem multiplicadores de química essenciais para decisões apertadas.
            </p>
          </div>
        </div>

        {/* Passo 3 */}
        <div className="bg-lol-stone-900/80 border border-lol-gold-500/30 rounded-lg p-6 relative overflow-hidden flex flex-col justify-between">
          <div className="absolute top-0 right-0 w-24 h-24 bg-lol-gold-500/5 rounded-full blur-2xl -mr-8 -mt-8 pointer-events-none" />
          <div className="space-y-3">
            <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
              Passo 03
            </div>
            <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
              Conquiste o Mundial
            </h2>
            <p className="text-xs text-lol-stone-300 leading-relaxed">
              Dispute a Fase Suíça com 8 equipes (você + 7 rivais de calibre mundial). Avance para as semifinais e grande final disputadas em séries MD3 e MD5 com narrativa de jogo detalhada!
            </p>
          </div>
        </div>
      </div>

      {/* Tabela dos 9 Elos de Overall */}
      <div className="bg-lol-stone-900/60 border border-lol-gold-500/30 rounded-lg p-6 space-y-6">
        <div>
          <h2 className="text-xl font-cinzel font-bold text-lol-gold-100">
            Escala Oficial dos 9 Elos de Rating
          </h2>
          <p className="text-xs text-lol-stone-300 mt-1">
            Cada carta reflete o desempenho real do atleta na temporada de 2024, calibrada pela âncora 70 do Rating V2.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {tiersList.map((tier) => (
            <div
              key={tier.id}
              className={`p-3 rounded border ${tier.cardBorder} bg-lol-stone-950/60 flex items-center justify-between`}
            >
              <div className="flex items-center gap-2.5">
                <span
                  className="w-3 h-3 rounded-full"
                  style={{ backgroundColor: tier.color }}
                />
                <span className="font-cinzel text-sm font-bold text-lol-gold-100">
                  {tier.label}
                </span>
              </div>
              <span className="text-xs font-mono font-semibold px-2 py-0.5 rounded bg-lol-stone-800 text-lol-stone-300 border border-lol-stone-700">
                {tier.minOverall} - {tier.maxOverall} OVR
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* CTA Final */}
      <div className="text-center pt-4">
        <Link
          href="/manager"
          className="inline-flex items-center gap-2 px-8 py-3 rounded border border-lol-gold-400 bg-gradient-to-b from-lol-gold-500 to-lol-gold-600 text-lol-stone-950 font-cinzel font-bold tracking-wider hover:brightness-110 shadow-[0_0_20px_rgba(200,170,110,0.3)] transition-all"
        >
          Iniciar Novo Draft no Rift
        </Link>
      </div>
    </div>
  );
}
