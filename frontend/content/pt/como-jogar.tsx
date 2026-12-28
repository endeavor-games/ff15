import { LocalLink } from "@/components/I18n";
import { TierList } from "@/components/TierList";

export const title = "Como jogar";

export default function HowToPlay() {
  return (
    <>
      <section id="draft">
        <h2>Draft</h2>
        <p>
          O draft tem cinco rodadas. Em cada uma você recebe cinco cartas e escolhe uma, que ocupa a posição dela no
          time: Topo, Selva, Meio, Atirador ou Suporte.
        </p>
        <p>
          Se nenhuma carta agradar, troque a mão inteira por outra. São três trocas para o draft todo, e as que sobram
          de uma rodada valem na próxima.
        </p>
      </section>
      <section id="desafiante">
        <h2>Modo Desafiante</h2>
        <p>
          As cartas aparecem sem nota e sem elo até o time ficar completo: você escolhe pelo nome, pela equipe e pela
          temporada. As cartas mais fortes também saem menos, e os adversários do Mundial jogam mais forte.
        </p>
      </section>
      <section id="entrosamento">
        <h2>Entrosamento</h2>
        <p>
          Jogadores do mesmo país, da mesma região de origem ou que já jogaram juntos na mesma equipe se entendem
          melhor. O entrosamento aumenta ou diminui um pouco a força do time em cada partida.
        </p>
      </section>
      <section id="mundial">
        <h2>Mundial</h2>
        <p>
          São oito times, o seu e sete reais, em dois grupos de quatro. Na fase de grupos todos se enfrentam em
          partidas únicas (MD1). Os oito avançam: a colocação no grupo define quem pega quem nas quartas.
        </p>
        <p>
          Quartas e semifinais são em melhor de três (MD3). A final é em melhor de cinco (MD5).
        </p>
        <p>Cada partida sua passa ao vivo, jogo a jogo. Você pode assistir até o fim ou pular direto para o resultado.</p>
      </section>
      <section id="elos">
        <h2>Notas e elos</h2>
        <p>A nota vai de 0 a 100. A borda da carta mostra o elo dela.</p>
        <TierList />
      </section>
      <p className="!mt-12">
        <LocalLink href="/manager" className="btn inline-block">
          Começar draft
        </LocalLink>
      </p>
    </>
  );
}
