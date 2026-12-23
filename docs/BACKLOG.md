# FF15 — Backlog & Histórico

Planejamento de alto nível. Débito técnico fino fica em `docs/TECH_DEBT.md`;
specs e planos de execução em `docs/superpowers/`.

Última atualização: 2026-12-23.

---

## Histórico de sub-projetos

Os sub-projetos foram nomeados por letra (A→E) antes do Modo Manager; M1→M4
foram desenvolvidos depois / em paralelo. Cada um teve spec + plano +
execução SDD própria.

| Label | Nome | Status | Spec / Plano (`docs/superpowers/`) |
|---|---|---|---|
| **A** | Persistência + seed sintético | ✅ | `*-persistencia-seed-sintetico` |
| **B** | Pipeline de rating (`OverallCalculator`, `RatingService`, `team_season_overall`) | ✅ | `*-pipeline-rating` |
| **B'** | Orquestração de partida (`MatchSimulator`, narrative log, `matches`/`games`) | ✅ | `*-orquestracao-partida` |
| **C** | Card overalls (`player_season_overall`, `CardRatingService`) | ✅ | `*-card-overalls` |
| **D-a** | Liga completa (fase de grupos + playoff, `LeagueOrchestrator`, `league_runs`) | ✅ | `*-liga-completa` |
| **D-b** | **Torneio internacional / cross-região (Time Machine cheio)** | ⏳ **postergado p/ final** | — (fora de escopo no D-a §8; ver abaixo) |
| **E1** | ETL Oracle's Elixir (CSV real → `player_seasons`) | ✅ | `*-etl-oracles-elixir` |
| **E2** | ETL Riot API (solo queue → `player_soloq_snapshots` / pool) | ✅ | `*-etl-riot-soloq` |
| **E3a** | ETL Leaguepedia/Cargo — bio (`country`, `home_region_id`, `birth_year`, `real_name`) | ✅ | `*-etl-leaguepedia-bio` |
| **E3b** | ETL Leaguepedia/Cargo — prêmios individuais (MVP/All-Pro) + colocação real de playoff | ✅ | `*-etl-leaguepedia-awards` |
| **M1** | Overall por carta (Modo Manager) | ✅ | `*-card-overalls` (parte) / `*-manager-*` |
| **M2** | Run & draft backend + adiantamento de frontend | ✅ | `*-manager-run-draft`, `*-frontend-manager-draft` |
| **M3** | Torneio da run (Mundial dos Campeões: grupos MD1 + playoff MD3/MD5) | ✅ | `*-manager-tournament` |
| **UI** | **Reformulação Visual Hextech & Identidade LoL (9 Elos, PlayerCard híbrido, NavBar LoL Client)** | ✅ | `*-hextech-ui-redesign` |
| **Rating v2** | **Algoritmo Rating v2 (Âncora 65, descompressão z-score, 9 Elos, bônus de honrarias, tetos regionais)** | ✅ | `*-rating-v2-recalibration` |
| **OVR-Team** | **Team Overall v2 (Média Ponderada por Protagonismo) & Sorteio Ponderado por Raridade no Draft** | ✅ | `*-team-overall-v2-and-draft-rarity` |
| **M4** | Sala de troféus / histórico de carreira / polimentos pós-torneio | ⏳ **postergado p/ final** | — |

### D-b — o que ficou pendente

Referenciado só em `TD-2` ("Destrava em: ... D-b, torneio internacional,
muitos imports") e na spec do D-a §8 ("Fora de escopo: torneio internacional /
cross-região — precisa de tabela `tournaments`, modelagem cross-região e a
semântica de 'região' resolvida, ver TD-1").

O M3 (Mundial dos Campeões do Manager) entregou o **espírito** do D-b dentro de
uma run do Manager — chave fixa de 8 times contra adversários enlatados. Um
torneio geral cross-era / cross-região **fora** do Manager (montar um "Worlds"
com times de eras e regiões diferentes à escolha) nunca foi construído.
Dependências: tabela `tournaments`, TD-1 (semântica de região no cohort de
rating).

---

## Fila atual

Priorização atualizada em 2026-09-06 conforme direcionamento do usuário (M4 e D-b movidos para os últimos passos; foco imediato na integridade e limpeza dos dados reais).

1. **E3a** — ETL Leaguepedia bio. ✅ (concluído e integrado).
2. **E3b** — ETL Leaguepedia prêmios + colocação. ✅ (concluído e integrado).
3. **Polimentos do Torneio Manager (M3) + Mapa Rift + Reformulação Visual Hextech:** ✅ (concluído).
4. **Rating v2 & Team Overall v2 & Draft Rarity:** ✅ (concluído).
5. **Limpeza da Base de Dados / Purga de Dados Sintéticos:** ✅ (concluído: 100% campeões canônicos oficiais, elencos titulares históricos 2023-2025, pool ampliado de free agents e lendas reais, extirpação dos geradores sintéticos com bloqueio estrito, utilitário de download da Oracle's Elixir e suíte de integridade da base).
6. **M4** — sala de troféus / histórico de carreira / polimentos pós-torneio do Manager. (Fase final).
7. **D-b** — torneio internacional customizado ("Time Machine"). (Fase final).
8. **Deploy** — infraestrutura de nuvem na Azure (arquitetura híbrida serverless + VM mínima). ⏳ Arquitetura fechada, execução não iniciada. Ver seção dedicada abaixo.

---

## Infraestrutura & Deploy — Azure

Arquitetura de hospedagem fechada em 2026-09-17. Objetivo: caber dentro de
um crédito anual de ~$100 — nota importante se for crédito tipo *Azure for
Students*: é único/não recorrente, então vale replanejar quando acabar
(reavaliar tiers free vs. pagos, ou migrar pra outro provedor).

Arquitetura escolhida é híbrida: hospedagem 100% serverless da aplicação
(frontend + backend) combinada com um banco auto-hospedado mínimo — em vez
de (a) uma VM única carregando tudo, ou (b) Postgres como serviço PaaS
gerenciado.

### Componentes

| Componente | Serviço Azure | Detalhe |
|---|---|---|
| Frontend (Next.js) | Azure Static Web App | tier free |
| Backend (FastAPI) | Azure Container App | dentro da cota grátis de consumo |
| Banco (PostgreSQL) | Container Docker + volume persistente numa VM **B2pts_v2** | Arm64, 2 vCPU, 1GB RAM; **sem IP público** — Container App acessa por dentro da mesma VNet |
| DNS | Azure DNS zone | único item mantido fixo desde o início (base essencial, já confirmado) |

### FinOps estimado (preços Azure, jul/2026)

| Componente | Custo/mês |
|---|---|
| Static Web App | $0 |
| Container App | $0 |
| VM B2pts_v2 (banco) | $4,09 |
| Disco de dados (20GB) | ~$1,50 |
| Azure DNS zone | $0,50 |
| **Total** | **~$6,09/mês → ~$73/ano** |

### Alternativas descartadas (com números)

- **VM única com tudo dentro** (x64 B2s, 2vCPU/4GB) + IP público + DNS →
  ~$37/mês — mais caro que a arquitetura serverless pura, porque VM cobra
  24/7 mesmo ociosa.
- **2 VMs separadas** (app + banco, x64 B1ms cada) → ~$39/mês — overhead de
  disco duplicado não compensa nessa escala.
- **Banco como PaaS gerenciado** (Postgres Flexible Server B1ms) →
  $12–$26/mês sozinho, dependendo da região (Brasil South é a mais cara).

**Achado principal:** a alavanca de economia real não foi separar/juntar
VMs — foi trocar a família da instância de x64 pra **Arm64 (série
Bpsv2/Bpts_v2)**, mesma especificação por ~46% do preço. Exige imagens
Docker multi-arch, já padrão nas imagens oficiais de Python/Node/Postgres —
sem obstáculo real.

### Persistência e backup do banco (sem serviço gerenciado)

Volume Docker persistente separado do disco de SO. Backup via `pg_dump`
agendado (cron) pra Azure Blob Storage (armazém frio, centavos/GB) —
compensa a perda do backup automático que um PaaS daria.

### IaC: Terraform (não Bicep)

Escolha deliberada por portabilidade multi-cloud, caso o projeto precise
migrar ou expandir pra outro provedor no futuro.

### Fases de execução (planejamento, não iniciado)

1. **Fundação** — Azure DNS zone (mantida fixa) + resource group + VNet.
2. **Banco** — VM Arm64 B2pts_v2 sem IP público, disco de dados 20GB
   anexado, container Postgres com volume persistente dentro da VNet.
3. **Backend** — Azure Container App (FastAPI) na mesma VNet, acesso ao
   banco por rede interna, variáveis de ambiente / secrets (`ADMIN_TOKEN`,
   `RIOT_API_KEY` etc. via Container App secrets, não `.env` versionado).
4. **Frontend** — Azure Static Web App (Next.js), tier free, apontando pro
   backend do Container App.
5. **Backup & observabilidade** — cron `pg_dump` → Azure Blob Storage
   (tier frio); rotina de restore testada ao menos uma vez antes de
   considerar "pronto".
6. **DNS & TLS** — domínio apontado pra Static Web App + Container App,
   certificados gerenciados pela plataforma.
7. **IaC** — módulos Terraform cobrindo os passos 1–6; pipeline de CI/CD
   (GitHub Actions) pra `terraform plan`/`apply`.
8. **FinOps guard-rail** — budget alert configurado na assinatura Azure pra
   avisar antes de estourar o crédito anual.

Cada fase acima, quando priorizada pra execução, ganha spec + plano própria
em `docs/superpowers/` seguindo o mesmo processo dos sub-projetos de
aplicação (brainstorming → spec → plano → execução).

---

## Ideias / pontos de discussão (não priorizados)

Anotações do usuário pra discussão futura. Nada aqui tem spec ou compromisso
de fila.

### Estética & UX — visual League of Legends

- **Aprofundar o design LoL do site.** Referências: `hextech-css`, `Ui.League`, `league-of-legends`, `LOLdle`. ✅ (Entregue: botões chanfrados Hextech, filigranas, runic glows, topbar LoL Client com abas).
- **Bordas / molduras de elo por faixa de Overall** (player e time): ✅ (Entregue: `frontend/lib/tiers.ts` com os 9 Elos oficiais).
  | Elo | Faixa de Overall | Status |
  |---|---|---|
  | Ferro | 0–19 | ✅ Implementado |
  | Bronze | 20–29 | ✅ Implementado |
  | Prata | 30–39 | ✅ Implementado |
  | Ouro | 40–49 | ✅ Implementado |
  | Platina | 50–59 | ✅ Implementado |
  | Esmeralda | 60–69 | ✅ Implementado |
  | Mestre | 70–79 | ✅ Implementado |
  | Grandmaster | 80–89 | ✅ Implementado |
  | Challenger | 90–100 | ✅ Implementado |
- **PlayerCard Híbrido (Loading Screen + TCG Tático):** ✅ (Entregue: medalhão de OVR, gema/emblema central de lane com aura, bandeiras de país do jogador, filigranas LoL).
- **Navegação Global LoL Client:** ✅ (Entregue: abas unificadas conectando Modo Manager, Simulador Rápido e Ligas Oficiais, com remoção do indicador invasivo de API).
- **Melhorar o visual e a estrutura do mapa do Summoner's Rift** (`RiftBoard`): ✅ (Entregue: mapa em alta resolução 4K sem labels redundantes).
- **Fotos e Assets adicionais:** ⏳ (Bandeiras de país entregues via `flags.ts`; fotos de times/logos de ligas futuros).
- **Footer Informativo & Detalhes da Solução (Inspiração 7a0.com.br):** ✅ (Entregue: Footer global responsivo com métricas do acervo, links institucionais, `/como-jogar`, `/sobre`, `/faq`, `/termos`, `/privacidade`, disclaimer oficial Riot Games e atalho admin).
  Footer global integrado no layout com métricas do acervo e páginas dedicadas sucintas e objetivas:
  - **Métricas do Acervo:** `5 ligas oficiais · 50 equipes reais · 261+ pro-players autênticos · 173 campeões canônicos`.
  - **Como Jogar (`/como-jogar`):** Explicação do ciclo em 3 passos (*01 Drafte* nas 5 rotas, *02 Entrose* por região/sinergia, *03 Conquiste* no Mundial), regras das séries (MD1/MD3/MD5) e guia dos 9 elos de Overall.
  - **Sobre (`/sobre`):** A proposta de valor do FF15 (o "7a0 do LoL"), cruzando eras competitivas com 100% de dados reais e autenticidade histórica.
  - **FAQ (`/faq`):** Dúvidas frequentes sobre como o Overall v2 é calculado, entrosamento, zebras/upsets e gratuidade do jogo.
  - **Termos de Uso (`/termos`):** Uso recreativo sem fins comerciais, conduta e conformidade com a política *Legal Jibber Jabber* da Riot Games.
  - **Privacidade (`/privacidade`):** Compromisso de zero coleta de dados invasivos, sem anúncios e persistência puramente local/sessão da run.
- **Fotos dos demais jogadores** ✅ (Entregue em dezembro de 2026: fotos e logos do Leaguepedia, com crédito em `/creditos`; quem não tem foto usa a do jogador anônimo.) A licença da foto não cobre o direito de imagem da pessoa: conferir isso antes de divulgar o site ou de cobrar por algo.
- **Partida ao vivo** — a pessoa assiste à própria partida, jogo a jogo, no Mundial e na Partida rápida, e pode pular. ✅ (Entregue em dezembro de 2026: `components/live/`, lances criados no servidor por `simulation/domain/timeline.py`.) A imagem do mapa (`lib/arena.ts`) precisa ser conferida com a política da Riot antes de o site ficar público.
- **Draft animado** — a carta escolhida ir até a posição dela no mapa.
- **Mundial com ambiente** — abertura, transição entre fases e entrega da taça.
- **Inglês e cartão de compartilhar** — site em inglês e uma imagem do time e do resultado para postar.
- **Som** — na partida ao vivo e no draft, desligado por padrão.
- **Admin no estilo novo** — `/admin` ficou fora do redesign de dezembro de 2026.
- **Ícones de rota facetados** — versão em metal com gema na cor do elo, pronta em `docs/mockups/direcao-visual/icones-facetados.html` (a da Selva foi a que mais agradou). O padrão é o SVG chapado, uma cor só e igual em todos os elos; usar esta só se surgir um lugar de destaque para a rota.

### Dados

- **Retirar jogadores aleatórios da base** — limpar o dataset sintético / o que não é dado real. ✅ (Concluído: 100% de pro-players, campeões e elencos reais).
- **Estatísticas reais** ✅ (Entregue em dezembro de 2026: súmulas do Leaguepedia nas cinco ligas, `scripts/build_real_db`.)
- **Calibragem das notas com dados reais** ✅ (Entregue em dezembro de 2026: referência por posição, pesos novos e 99 para umas 3 cartas.)
- **Força das ligas e zebra com dados reais** ✅ (Entregue em dezembro de 2026: ponto de partida por liga e motor menos previsível, medidos em 342 jogos internacionais e 6.036 regionais.)
- **Mundial e MSI na nota** — a nota só vê os campeonatos regionais; dar bônus por título e MVP internacional (é o que falta para o Faker de 2023 a 2025).
- **Peso da Selva na partida** — `PHASE_WEIGHTS` dá só 10% à Selva na luta final, a fase que decide o jogo; rever com dados reais.
- **Adicionar mais ligas e mais jogadores** (depende de E1 expandido / E3).

### Modos & mecânicas

- **Visão administradora** — CRUDs, configurar variáveis, dados e ambientes pela UI. ⏳ (Sub-projeto 1 entregue: Shell `/admin` protegido por token, abas LoL Client, painel de balanceamento de raridades do draft normal/blind, calibrador de Rating V2 persistido via Alembic e recomputação em tempo real. Sub-projetos 2 e 3 futuros: Jogadores/Times e Operações ETL).
- **Níveis de dificuldade (Fácil / Médio / Difícil)** — uma ou mais variáveis que afetam:
  - o seed / a variância de "zebra" (upset) na simulação;
  - as chances de carta boa nos rolls do draft;
  - esconder o Overall e info do elo durante o draft;
  - ir aumentando a dificuldade (chances vitória) a cada avanço em fases e partidas playoffs
  - (várias formas de impacto possíveis — a definir).
- **Modo de simulação por Ligas** — montar um time focado na região e simular a liga no formato da competição. v1: formato genérico focado nos dados; depois evolui pro formato real de cada liga.
- **Modo rápido vs prolongado** — controla a quantidade de narrative logs e a velocidade da dinâmica. Redistribui o formato das séries: MD3 → MD1, MD5 → MD3 (exceto finais). "Prolongado" mantém/aumenta.

### Plataforma

- **Versão Online Multiplayer.**
