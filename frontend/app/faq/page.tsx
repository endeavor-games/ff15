export default function FaqPage() {
  const faqs = [
    {
      q: "Como o Overall dos pro-players é calculado?",
      a: "O Overall é calculado pelo motor Rating V2. Ele extrai dezenas de métricas oficiais de desempenho por jogo (KDA, DPM, Gold/Min, CS/Min, visão, participação em abates) e calcula um z-score bayesiano contra todos os atletas da mesma rota. Esse valor é ancorado em 70.0, ajustado pelo multiplicador de força da liga (ex: LCK e LPL possuem multiplicadores elevados) e recebe bônus moderados por honrarias e títulos oficiais.",
    },
    {
      q: "Como o entrosamento afeta o resultado das partidas?",
      a: "O entrosamento reflete a comunicação e o histórico compartilhado. Quando você escala jogadores do mesmo país ou que defenderam a mesma organização, o entrosamento do elenco aumenta, fornecendo bônus em momentos decisivos de teamfights, controle de objetivos neutros (Dragões e Barão) e consistência no mid-game.",
    },
    {
      q: "Um time de menor Overall pode vencer uma equipe favorita?",
      a: "Sim! O motor de simulação não decide partidas por soma simples de pontos. Ele simula as fases de early game, transição e lutas em torno de objetivos com variância estocástica. Embora um elenco com Overall maior tenha probabilidade estatística superior de vitória, zebras (upsets) acontecem regularmente, especialmente em séries MD1.",
    },
    {
      q: "O que é o Modo Desafiante às Cegas (Blind Draft)?",
      a: "É o modo para os verdadeiros conhecedores do cenário competitivo mundial. Ao iniciar uma run no modo Desafiante, o Overall numérico e as insígnias de elo das cartas ficam completamente ocultos durante todo o processo de seleção. Você precisará confiar no seu conhecimento dos nomes, equipes e nacionalidades dos atletas para montar a melhor equipe.",
    },
    {
      q: "O FF15 é gratuito?",
      a: "Sim, o FF15 é 100% gratuito, de código aberto e sem qualquer monetização ou microtransação. Trata-se de um projeto feito por e para a comunidade de esports de League of Legends.",
    },
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 space-y-10">
      {/* Header */}
      <div className="space-y-3 text-center sm:text-left">
        <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
          Tire suas dúvidas
        </div>
        <h1 className="text-3xl sm:text-4xl font-cinzel font-bold tracking-wider text-lol-gold-100">
          Perguntas Frequentes (FAQ)
        </h1>
        <p className="text-sm sm:text-base text-lol-stone-300">
          Entenda os bastidores matemáticos, regras de simulação e funcionamento do FF15.
        </p>
      </div>

      {/* Lista de Perguntas */}
      <div className="space-y-4">
        {faqs.map((faq, i) => (
          <div
            key={i}
            className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 space-y-2 hover:border-lol-gold-500/40 transition-colors"
          >
            <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
              {faq.q}
            </h2>
            <p className="text-xs sm:text-sm text-lol-stone-300 leading-relaxed">
              {faq.a}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
