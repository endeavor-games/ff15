export default function TermosPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 space-y-8">
      {/* Header */}
      <div className="space-y-2">
        <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
          Termos e Condições
        </div>
        <h1 className="text-3xl sm:text-4xl font-cinzel font-bold tracking-wider text-lol-gold-100">
          Termos de Uso
        </h1>
        <p className="text-xs text-lol-stone-400">
          Última atualização: Setembro de 2026
        </p>
      </div>

      <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 sm:p-8 space-y-6 text-xs sm:text-sm text-lol-stone-300 leading-relaxed">
        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            1. Natureza do Projeto e Uso Recreativo
          </h2>
          <p>
            O FF15 é um projeto independente, sem fins lucrativos, desenvolvido por e para entusiastas do cenário competitivo de esports de League of Legends. A utilização do simulador destina-se exclusivamente a fins recreativos, educacionais e analíticos.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            2. Propriedade Intelectual da Riot Games
          </h2>
          <p>
            O FF15 adere estritamente à política <em>&ldquo;Legal Jibber Jabber&rdquo;</em> da Riot Games. League of Legends, marcas, artes, nomes de campeões e elementos associados são marcas registradas e propriedade exclusiva da Riot Games, Inc. O FF15 não é endossado, aprovado ou patrocinado oficialmente pela Riot Games.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            3. Fontes de Dados e Atribuição
          </h2>
          <p>
            As estatísticas de jogadores, resultados de campeonatos e informações de equipes são coletadas de fontes públicas da comunidade competitiva, incluindo o Leaguepedia (Fandom) e o portal analítico Oracle&apos;s Elixir. O projeto agradece e reconhece o trabalho inestimável dessas iniciativas comunitárias.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            4. Isenção de Garantias
          </h2>
          <p>
            O serviço é fornecido &ldquo;como está&rdquo; (as is), sem garantias de disponibilidade ininterrupta. Modificações no motor matemático ou ajustes nas probabilidades de simulação podem ocorrer a qualquer momento para fins de melhoria de balanceamento do jogo.
          </p>
        </section>
      </div>
    </div>
  );
}
