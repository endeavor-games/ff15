import type { Metadata } from "next";
import { LocalLink } from "@/components/I18n";
import { TextPage } from "@/components/TextPage";

export const metadata: Metadata = { title: "Sobre | FF15" };

export default function SobrePage() {
  return (
    <TextPage title="Sobre o FF15">
      <p>
        O FF15 é um jogo de montar times de League of Legends com jogadores profissionais. É um projeto independente e
        gratuito, sem anúncios, feito por fãs do cenário competitivo.
      </p>
      <section>
        <h2>Jogadores e times</h2>
        <p>
          Os jogadores, as equipes e as escalações são reais, das temporadas de 2023 a 2025 da LCK, LPL, LEC, LCS e
          CBLOL. As estatísticas de cada temporada vêm das partidas oficiais, pelas súmulas do Leaguepedia (CC BY-SA
          3.0).
        </p>
      </section>
      <section>
        <h2>Notas</h2>
        <p>
          A nota compara o jogador com os outros da mesma posição, considera a força da liga e soma um bônus pequeno
          por títulos e prêmios.
        </p>
      </section>
      <section>
        <h2>Partidas</h2>
        <p>
          A simulação leva em conta a força de cada posição, o entrosamento e a vantagem que passa de um momento do
          jogo para o outro. O favorito tem mais chance, mas pode perder.
        </p>
      </section>
      <p className="!mt-9">
        As regras completas estão em{" "}
        <LocalLink href="/como-jogar" className="text-link">
          Como jogar
        </LocalLink>
        .
      </p>
    </TextPage>
  );
}
