import type { Metadata } from "next";
import { TextPage } from "@/components/TextPage";

export const metadata: Metadata = { title: "Privacidade | FF15" };

export default function PrivacidadePage() {
  return (
    <TextPage title="Política de privacidade" updated="dezembro de 2026">
      <section>
        <h2>1. Nenhuma coleta de dados pessoais</h2>
        <p>
          O FF15 respeita profundamente sua privacidade. Não exigimos cadastro de e-mail, nome ou criação
          de conta para jogar. Nenhuma informação pessoal identificável (PII) é coletada, transmitida ou
          comercializada por nossos servidores.
        </p>
      </section>
      <section>
        <h2>2. Sem anúncios ou rastreadores de terceiros</h2>
        <p>
          Nossa plataforma não contém redes de anúncios (AdSense, etc.), cookies de rastreamento
          comportamental de terceiros, pixels de redes sociais ou ferramentas invasivas de telemetria.
          Sua navegação e simulação são livres de publicidade.
        </p>
      </section>
      <section>
        <h2>3. Armazenamento local (Local Storage)</h2>
        <p>
          Utilizamos o armazenamento local do seu próprio navegador (<em>localStorage</em>) apenas para
          finalidades operacionais estritas da aplicação, como guardar a chave administrativa, se você
          for um administrador autenticado, e um identificador anônimo, gerado ao acaso no seu navegador.
          Esse identificador é enviado ao nosso servidor junto com as suas partidas do Modo Manager, para
          que só você possa vê-las e continuá-las. Ele não contém nome, e-mail nem outro dado seu. Se
          você limpar os dados do navegador, perde o acesso às partidas anteriores.
        </p>
      </section>
      <section>
        <h2>4. Código aberto e auditável</h2>
        <p>
          Todo o código-fonte do FF15 é auditável e transparente, permitindo que qualquer membro da
          comunidade inspecione exatamente como os dados são tratados do frontend até o banco de dados.
        </p>
      </section>
    </TextPage>
  );
}
