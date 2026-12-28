import type { Metadata } from "next";
import { TextPage } from "@/components/TextPage";

export const metadata: Metadata = { title: "Termos de uso | FF15" };

export default function TermosPage() {
  return (
    <TextPage title="Termos de uso" updated="setembro de 2026">
      <section>
        <h2>1. Natureza do projeto e uso recreativo</h2>
        <p>
          O FF15 é um projeto independente, sem fins lucrativos, desenvolvido por e para entusiastas do
          cenário competitivo de esports de League of Legends. A utilização do simulador destina-se
          exclusivamente a fins recreativos, educacionais e analíticos.
        </p>
      </section>
      <section>
        <h2>2. Propriedade intelectual da Riot Games</h2>
        <p>
          O FF15 adere estritamente à política <em>&ldquo;Legal Jibber Jabber&rdquo;</em> da Riot Games.
          League of Legends, marcas, artes, nomes de campeões e elementos associados são marcas
          registradas e propriedade exclusiva da Riot Games, Inc. O FF15 não é endossado, aprovado ou
          patrocinado oficialmente pela Riot Games.
        </p>
      </section>
      <section>
        <h2>3. Fontes de dados e atribuição</h2>
        <p>
          As estatísticas de jogadores, resultados de campeonatos e informações de equipes são coletadas
          de fontes públicas da comunidade competitiva, incluindo o Leaguepedia (Fandom) e o portal
          analítico Oracle&apos;s Elixir. O projeto agradece e reconhece o trabalho inestimável dessas
          iniciativas comunitárias.
        </p>
      </section>
      <section>
        <h2>4. Isenção de garantias</h2>
        <p>
          O serviço é fornecido &ldquo;como está&rdquo; (as is), sem garantias de disponibilidade
          ininterrupta. Modificações no motor matemático ou ajustes nas probabilidades de simulação podem
          ocorrer a qualquer momento para fins de melhoria de balanceamento do jogo.
        </p>
      </section>
    </TextPage>
  );
}
