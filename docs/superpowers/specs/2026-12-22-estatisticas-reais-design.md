# Estatísticas reais — design

## Por quê

Jogadores, times e elencos do site são reais, mas os números de cada temporada não são. O seed (`scripts/seed/generate.py`, `_metrics_row`) sorteia as 7 estatísticas em torno de um rótulo ("carry", "mediano", "fraco") dado à mão. O overall de uma carta reflete esse rótulo e a sorte, não o que o jogador fez. O objetivo é que cada carta saia das partidas oficiais.

A importação da Oracle's Elixir foi testada numa cópia do banco em 2026-12-22. Ela criou um universo paralelo ao seed: ligas com outro nome, splits diferentes, jogadores reais e inventados no mesmo cohort, nicks repetidos com maiúsculas diferentes, a LLA misturada ao CBLOL e nada da LPL. O Leaguepedia tem a súmula de cada jogo das cinco ligas, LPL inclusive, com o mesmo volume de linhas da Oracle's Elixir.

## Metas

- O banco do site é montado do zero só com dados reais: LCK, LPL, LEC, LCS e CBLOL, de 2023 a 2025.
- Uma carta por jogador, por time e por ano. Os splits do ano se juntam; quem trocou de time no ano tem uma carta por time.
- Uma fonte só para as estatísticas: o Leaguepedia (Cargo, `ScoreboardGames` + `ScoreboardPlayers`), o mesmo de bio, prêmios, fotos e logos.
- Um comando monta o banco inteiro na ordem certa.

## Fora do escopo

- Solo queue. O seed sorteava snapshots de solo queue; o banco real fica sem eles até o ETL da Riot rodar. O overall não usa solo queue.
- Torneios internacionais (MSI, Mundial), ligas de base (LCK CL, LDL, Academy), qualificatórias e 2026.
- Mudar a fórmula do overall. Se a distribuição com dados reais ficar quebrada (ver Critérios), recalibrar vira outro projeto.
- Trocar os jogos que os lances da partida ao vivo copiam (`game_shapes.json`, que vem da Oracle's Elixir e continua igual).

## O que não pode acontecer

- Números reais e inventados no mesmo banco do site.
- O mesmo jogador em dois cadastros.
- Rodar sobre o banco `ff15` do usuário sem ele confirmar a troca (apaga as runs do Manager).

## Abordagens consideradas

- **A. Oracle's Elixir para quatro ligas e Leaguepedia só para a LPL.** Aproveita a importação existente, mas são duas importações com identidades diferentes de jogador e time. Exigiria corrigir nicks repetidos, LLA no CBLOL e a temporada "nan", e casar os nomes da Oracle's Elixir com os do Leaguepedia usados por bio, prêmios e fotos.
- **B. Leaguepedia para as cinco ligas.** Escolhida pelo usuário. Uma importação, as mesmas contas em todas as ligas, um nome oficial por jogador (o mesmo de bio, prêmios e fotos). Custo: o Leaguepedia limita a velocidade, então a primeira carga é lenta e as respostas ficam guardadas em disco.
- Descartada: manter a LPL estimada com aviso. Era a escolha antes de saber que o Leaguepedia tem a LPL.

## Como funciona

### Importação

Nova importação em `src/performance/infrastructure/etl/leaguepedia/` (junto de bio e prêmios), chamada por `python -m scripts.etl_leaguepedia_stats`.

1. **Torneios.** Para cada liga e ano, pegar os torneios da própria liga (splits e playoffs) pela tabela `Tournaments` do Cargo. Ligas no Leaguepedia: LCK, LPL, LEC, LCS (2023–2024) e LTA North (2025) para a LCS do site, CBLOL (2023–2024) e LTA South (2025) para o CBLOL do site. *Decisão minha:* em 2025 a LTA North e a LTA South continuam aparecendo no site como LCS e CBLOL, porque é a região que o jogador reconhece; a LTA South de 2025 traz times latino-americanos de verdade, e isso fica. O jogo cross-conference da LTA (split 2 de 2025) fica de fora. O filtro exato de torneio (campo de liga, nível "Primary", exclusão de qualificatórias) fica com quem constrói, e precisa conferir as contagens contra a tabela da seção "Critérios".
2. **Jogos.** `ScoreboardPlayers` junto com `ScoreboardGames` desses torneios, em páginas. Respostas guardadas em `backend/data/leaguepedia_cache/` (fora do git), para a segunda passada não ir à rede. Pedidos espaçados e repetidos quando o Leaguepedia responder "ratelimited".
3. **Converter em `GameRow`** (`src/performance/domain/etl.py`) e reaproveitar `aggregate`, que já calcula as 7 estatísticas e a consistência. Mapeamento:
   - jogador: `Link` (nome da página, único) como id; o nick mostrado é o `Link` sem o "(…)" de desambiguação;
   - time: nome do time no Leaguepedia (o mesmo dos logos);
   - `split`: um valor fixo por ano, para a carta ser anual;
   - farm: `CS` inteiro em `minionkills`, `monsterkills` = 0;
   - parcela de ouro e de dano: ouro e dano do jogador sobre a soma dos cinco do time no mesmo jogo. O Leaguepedia dá ouro total, não o "earned gold" da Oracle's Elixir; a diferença é aceita;
   - abates do time: soma dos abates dos cinco;
   - jogo com algum desses campos vazio é descartado e contado no relatório.
4. **Gravar** com a mesma lógica do `OracleElixirLoader`: uma temporada por liga e ano, `external_identity` com fonte `LEAGUEPEDIA` e o `Link` como id, temporada do jogador atualizada no lugar (corrigido no commit `7bc7263`). `source` da temporada do jogador = `LEAGUEPEDIA`.
5. **Campo vazio.** Jogo com algum campo do mapeamento vazio é descartado e contado no relatório, por liga e ano. Na LPL, a conferência de 2026-12-22 achou 1 linha sem visão em 8.170 (2025). *Decisão minha:* se mais de 2% das linhas de uma liga e ano forem descartadas, a importação para e avisa, em vez de gravar uma temporada furada.
6. **Mínimo de jogos.** *Decisão minha:* a temporada do jogador só é gravada com pelo menos 5 jogos no ano por aquele time. Abaixo disso (reserva que jogou 1 ou 2 partidas) não vira carta nem entra no cohort, e conta no relatório. O titular do time segue a regra que já existe (`select_starters`, mais jogos por posição).
7. **Nick repetido.** `players.handle` é único. Dois jogadores diferentes com o mesmo nick mostrado (ex.: dois "Envy") ficam com o nick mais o "(…)" do Leaguepedia no segundo; nunca um sufixo numérico inventado.

### Montar o banco

Novo comando `python -m scripts.build_real_db`, que só roda sobre um banco vazio (com migrations aplicadas) e recusa um banco que já tenha jogadores. Ordem:

1. Regiões e ligas (as cinco do site).
2. Estatísticas (importação acima), que cria temporadas, times, jogadores e campeões.
3. Bio do Leaguepedia (`etl_leaguepedia_bio --all`): país, região de origem, ano de nascimento, nome real.
4. Prêmios e colocação final (`etl_leaguepedia_awards --all`). O casamento de torneio com temporada hoje exige o nome do split no título do evento (`awards_parser.py`, `match_tournament_to_season`); com uma temporada por ano ele passa a casar por liga e ano, contando LTA North/South de 2025 como LCS/CBLOL. *Decisões minhas:* todos os prêmios do ano contam para a carta daquele ano (o bônus já tem teto, `max_accolade_bonus`); a colocação final do time no ano é a melhor colocação de playoff dele entre os splits do ano.
5. Overall das cartas e dos times (`recompute_card_overalls`, depois `recompute_ratings`).

Fotos e logos (`etl_leaguepedia_images --all`) rodam depois, à parte, porque precisam dos arquivos baixados à mão. Fotos são casadas pelo nick em minúsculas; nicks que mudarem perdem a foto até essa etapa rodar.

### Seed

Continua igual e continua sendo o banco dos testes. Não alimenta mais o banco do site. O CLAUDE.md passa a mostrar `build_real_db` como o jeito de montar o banco local.

### Troca no banco do usuário

Só existe o banco local; o deploy ainda não começou (ver `docs/BACKLOG.md`).

Feita por último e só com confirmação: montar em `ff15_real`, comparar com o `ff15`, mostrar a comparação, e só então trocar (o `ff15` atual vira backup renomeado, não é apagado). As 15 runs do Manager do banco atual não passam para o novo.

### Site

- `/sobre` e `/faq`: tirar qualquer frase de que as estatísticas são estimadas; dizer que vêm das partidas oficiais, com crédito ao Leaguepedia (já creditado em `/creditos`).
- Página inicial: as três cartas fixas (Faker, Chovy, Caps) trazem overall e `player_season_id` escritos no código; atualizar para os valores do banco real.

## Critérios de pronto

- Nenhuma temporada de jogador no banco real com fonte diferente de `LEAGUEPEDIA`.
- Nenhum nick repetido ignorando maiúsculas.
- Linhas importadas por liga e ano dentro de 5% das contagens da Oracle's Elixir onde ela tem a liga (LCK 2023: 4.880; LEC 2024: 2.940; LCS 2023: 2.640; CBLOL 2024: 2.630). Diferença maior bloqueia a troca até o relatório explicar a causa.
- LPL, que não tem referência na Oracle's Elixir: linhas importadas iguais a 10 vezes o número de jogos dos torneios escolhidos (`ScoreboardGames`), menos as descartadas; e cada time da LPL com pelo menos 5 jogadores no ano.
- Comparação mostrada ao usuário antes da troca: os 20 maiores overalls antes e depois, e quantas cartas caem em cada elo. Se mais da metade das cartas cair num elo só, parar e avisar.
- Testes do backend e do frontend passando, com testes novos para a conversão de súmula em `GameRow` (incluindo jogo com campo vazio e jogador com "(…)" no nome) e para a recusa de banco não vazio.

## Fica com quem constrói

- O filtro exato de torneios no Cargo e o tamanho das páginas.
- Formato e organização do cache em disco.
- O valor fixo de `split` e as datas/patches da temporada anual (do primeiro ao último jogo do ano).
- Se `build_real_db` chama os outros scripts como funções ou como subprocessos.
