export default function PrivacidadePage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 space-y-8">
      {/* Header */}
      <div className="space-y-2">
        <div className="text-xs font-mono font-bold text-lol-gold-400 uppercase tracking-widest">
          Transparência e Respeito
        </div>
        <h1 className="text-3xl sm:text-4xl font-cinzel font-bold tracking-wider text-lol-gold-100">
          Política de Privacidade
        </h1>
        <p className="text-xs text-lol-stone-400">
          Última atualização: Dezembro de 2026
        </p>
      </div>

      <div className="bg-lol-stone-900/60 border border-lol-gold-500/20 rounded-lg p-6 sm:p-8 space-y-6 text-xs sm:text-sm text-lol-stone-300 leading-relaxed">
        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            1. Zero Coleta de Dados Pessoais
          </h2>
          <p>
            O FF15 respeita profundamente sua privacidade. Não exigimos cadastro de e-mail, nome ou criação de conta para jogar. Nenhuma informação pessoal identificável (PII) é coletada, transmitida ou comercializada por nossos servidores.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            2. Sem Anúncios ou Rastreadores de Terceiros
          </h2>
          <p>
            Nossa plataforma não contém redes de anúncios (AdSense, etc.), cookies de rastreamento comportamental de terceiros, pixels de redes sociais ou ferramentas invasivas de telemetria. Sua navegação e simulação são 100% livres de publicidade.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            3. Armazenamento Local (Local Storage)
          </h2>
          <p>
            Utilizamos o armazenamento local do seu próprio navegador (<em>localStorage</em>) apenas para finalidades operacionais estritas da aplicação, como guardar a chave administrativa, se você for um administrador autenticado, e um identificador anônimo, gerado ao acaso no seu navegador. Esse identificador é enviado ao nosso servidor junto com as suas partidas do Modo Manager, para que só você possa vê-las e continuá-las. Ele não contém nome, e-mail nem outro dado seu. Se você limpar os dados do navegador, perde o acesso às partidas anteriores.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-cinzel font-bold text-lol-gold-200">
            4. Código Aberto e Auditável
          </h2>
          <p>
            Todo o código-fonte do FF15 é auditável e transparente, permitindo que qualquer membro da comunidade inspecione exatamente como os dados são tratados do frontend até o banco de dados.
          </p>
        </section>
      </div>
    </div>
  );
}
