import type { Metadata } from "next";
import { TextPage } from "@/components/TextPage";

export const metadata: Metadata = { title: "Perguntas | FF15" };

const QUESTIONS = [
  {
    q: "Como a nota é calculada?",
    a: "Sete estatísticas entram na conta, como abates, ouro, dano e visão, com peso diferente para cada posição. O resultado é comparado com o dos jogadores da mesma posição, ajustado pela força da liga e recebe um bônus pequeno por títulos e prêmios. As estatísticas ainda são estimadas a partir do perfil do jogador, e não copiadas das partidas oficiais.",
  },
  {
    q: "O que o entrosamento muda?",
    a: "Ele aumenta ou diminui a força do time em até 5%. Contam jogadores do mesmo país, da mesma região de origem ou que já jogaram juntos na mesma equipe.",
  },
  {
    q: "Um time com nota menor pode vencer?",
    a: "Pode. A nota define a chance de cada time, e o vencedor é sorteado com essa chance. A zebra é mais comum em MD1, porque uma partida só decide.",
  },
  {
    q: "O que é o modo Desafiante?",
    a: "É o draft sem nota e sem elo nas cartas até o time ficar completo. As cartas mais fortes saem menos, e os adversários do Mundial jogam mais forte.",
  },
  {
    q: "O FF15 é gratuito?",
    a: "Sim. Não há compras nem anúncios, e o código é público.",
  },
];

export default function FaqPage() {
  return (
    <TextPage title="Perguntas">
      {QUESTIONS.map(({ q, a }) => (
        <section key={q}>
          <h2>{q}</h2>
          <p>{a}</p>
        </section>
      ))}
    </TextPage>
  );
}
