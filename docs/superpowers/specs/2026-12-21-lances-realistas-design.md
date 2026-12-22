# Lances realistas: design

Data: 2026-12-21. Continua `2026-12-21-partida-ao-vivo-design.md`, que segue valendo em tudo que este documento não muda.

## Por quê

Na partida ao vivo, o jogo não parece LoL de verdade:

- **Faltam estruturas.** Cada rota tem só três torres. Não há inibidores nem as duas torres do Nexus, então o jogo pula da torre da base para o Nexus.
- **O fim é apressado.** As torres que faltam caem uma a cada 15 segundos de jogo, e o Nexus cai logo depois.
- **Os tempos são incoerentes.** A primeira torre pode cair por volta dos 5 minutos, e o Barão quase sempre sai aos 21.
- **As quantidades ficam abaixo do real.** O vencedor derruba de 4 a 6 torres, quando o comum é 9, e há poucos abates.

O usuário quer que a ordem das estruturas seja a do jogo e que tempos e quantidades venham de estatísticas reais, levando em conta a diferença de força entre os dois times. O horário em que cada objetivo nasce pode ser fixo; o que acontece em volta dele, não.

## Metas

- **Estruturas em ordem, sempre:**
  - em cada rota, torre externa, depois a interna, depois a da base, depois o inibidor;
  - as duas torres do Nexus só depois de algum inibidor caído;
  - o Nexus só depois das duas torres dele.
- **Objetivos no horário do jogo:**
  - dragão a partir dos 5:00, e o próximo 5 minutos depois do anterior;
  - quem fizer o quarto dragão ganha a alma; 6 minutos depois nasce o Dragão Ancião, e o seguinte 6 minutos depois dele;
  - Arauto a partir dos 14:00;
  - Barão a partir dos 20:00, e o próximo 6 minutos depois de cada um;
  - inibidor derrubado volta 5 minutos depois.
- **Nenhuma torre externa antes dos 11:00.** As placas protegem a torre até os 14:00, e a primeira torre real cai, em média, perto disso.
- **Cada jogo copia o formato de um jogo real parecido.** Duração, torres, inibidores, dragões, barões, Arauto, abates e o ritmo dos abates aos 10, 15, 20 e 25 minutos saem de um jogo real da Oracle's Elixir. Esse jogo é escolhido por semelhança: quem estava na frente aos 15 minutos e o quanto a partida era desequilibrada.
- **A força dos times pesa.** Partida desequilibrada tende a ser curta e com vantagem grande. Partida parelha tende a ser longa.

## Fora do escopo

- **Larvas do Vazio e Atakhan:** mudaram de um ano para outro e pedem desenho novo no mapa.
- **Placas de torre:** entram só na regra dos 11 minutos, não como lance.
- **Separar números por liga:** a média de duração vai de 30,5 a 33,4 minutos entre as ligas, diferença pequena demais para justificar.
- **Outras regras da partida ao vivo:** ritmo de tela, controles, cores e layout, que já existem.

## O que não pode acontecer

- **Mudar o vencedor.** O vencedor de cada jogo continua o mesmo para a mesma semente; os lances seguem com sorteio próprio (`default_rng([seed, n, 1])`).
- **Estrutura fora de ordem** ou objetivo antes do horário em que nasce.
- **Partida antiga quebrada.** Partidas salvas com lances antigos continuam abrindo.
- **Placar diferente do resumo.** Placar e textos do resumo continuam saindo da lista de lances, como hoje.

## Os dados

Fonte: CSVs da Oracle's Elixir de 2023, 2024 e 2025, das linhas de time com `datacompleteness == "complete"`. Entram as ligas LCK, LPL, LEC, LCS, CBLOL, PCS, VCS, LJL, LTA, LTA N, LTA S, FST, WLDs e MSI: 6.798 jogos. Os arquivos ficam em `backend/data/oracles_elixir/`, fora do git.

O que esses jogos mostram:

| | Vencedor | Perdedor |
|---|---|---|
| Duração | média 31,9 min (10% abaixo de 25,5, 10% acima de 39,6) | |
| Torres, contando as do Nexus | 9,2 (de 7 a 11) | 2,7 (de 1 a 5) |
| Inibidores | 1,7 (51% derrubam um só) | quase nunca (6% derrubam algum) |
| Dragões | 3,1 | 1,4 |
| Barões | 1,1 | 0,2 |
| Abates | 19 | 9 |

- **Ritmo dos abates:** 14% dos abates do jogo saem até os 10 minutos, 26% até os 15, 41% até os 20 e 57% até os 25.
- **Quem faz o objetivo primeiro vence:** primeiro abate 60%, primeiro dragão 59%, primeira torre 69%, primeira torre do meio 74% e primeiro Barão 85%.
- **Duração pela diferença de ouro aos 15 minutos:**

| Diferença de ouro aos 15 min | Duração média |
|---|---|
| até 1 mil | 33,6 min |
| de 1 a 3 mil | 32,5 min |
| de 3 a 6 mil | 29,2 min |
| mais de 6 mil | 24,4 min |

O CSV não traz o minuto de cada torre nem de cada dragão. Os minutos saem das regras de horário acima, mais o ritmo dos abates do jogo copiado.

## Abordagens

1. **Médias fixas, iguais para todos os jogos.** Rápido de fazer, mas todo jogo fica com o mesmo formato, a repetição que o usuário quer evitar. Descartada.
2. **Sortear cada número separado de uma distribuição.** Mais variado, mas gera combinações que não acontecem no jogo real, como 11 torres com 1 dragão e 22 minutos. Descartada.
3. **Copiar o formato de um jogo real parecido.** Os números chegam juntos e coerentes entre si, e a variedade é a do jogo real. **Escolhida.**

## O desenho

### Tabela de jogos reais

- **O script.** `python -m scripts.oe_game_shapes` lê os CSVs e grava `backend/src/simulation/domain/game_shapes.json`. Fica commitado, por volta de 300 KB, com o crédito à Oracle's Elixir no topo.
- **O que cada linha guarda,** sempre do ponto de vista do vencedor:
  - duração;
  - abates do vencedor e do perdedor aos 10, 15, 20 e 25 minutos e no total;
  - torres, inibidores, dragões, Anciões, Arautos e barões de cada lado;
  - quem fez o primeiro abate, o primeiro dragão, a primeira torre e o primeiro Barão;
  - diferença de ouro aos 15 minutos.
- **Jogo encerrado por rendição.** Se o vencedor tem menos que o mínimo para chegar ao Nexus (5 torres e 1 inibidor), a linha sobe até esse mínimo. Na simulação, o Nexus sempre cai.

### Escolha do jogo real

- **Faixa de desequilíbrio.** A diferença de ouro aos 15 minutos, em módulo, é dividida nas quatro faixas da tabela acima. A faixa vem do quanto a luta final era desequilibrada (`abs(2 * probs[2] - 1)`, o mesmo número que o código atual usa para a duração). Quanto mais desequilíbrio, mais alta a faixa, por quantil: a mesma fração de jogos simulados cai em cada faixa que nos jogos reais.
- **Quem estava na frente aos 15.** Vem do sorteio de rotas e objetivos que já existe, feito com as chances do `CarryOverEngine`. O jogo copiado precisa ter a mesma pessoa na frente, o vencedor ou o perdedor.
- **O sorteio.** Escolhe-se, com o sorteio dos lances, uma linha que bata nas duas condições. Se não houver nenhuma, vale só a faixa.

### Montagem dos lances

- **Abates.** Os abates de cada lado se distribuem pelos intervalos 0–10, 10–15, 15–20, 20–25 e 25–fim, nas quantidades do jogo copiado. Dentro de cada intervalo, eles se juntam em lutas de 1 a 5 abates, com o rio, as rotas e a base como lugares possíveis.
- **Objetivos.** Seguem as regras de horário. Cada dragão do jogo copiado vai para o primeiro horário livre do lado certo, com uma folga sorteada. Quem fez o primeiro de cada objetivo vem do jogo copiado.
- **Estruturas.** Um avanço pela rota derruba as estruturas na ordem. O vencedor escolhe uma ou duas rotas para abrir. As torres do perdedor caem nas rotas de menor resistência e nunca passam da torre da base sem motivo.
- **O fim.** A última luta grande vem antes do último avanço: inibidor (se não estiver caído), as duas torres do Nexus e o Nexus, com intervalos de 20 a 40 segundos de jogo.
- **O ouro.** A vantagem de ouro continua calculada lance a lance, como hoje (`gold`). Só ganham os valores novos: inibidor, Arauto e Ancião.
- **O formato do lance** (`TimelineEvent`):
  - `kind` ganha `"inhibitor"`, `"herald"` e `"elder"`;
  - uma torre do Nexus tem `place = "base"`;
  - um inibidor tem `place` igual à rota dele;
  - nenhum campo novo; os campos atuais bastam.
- **O resumo** (`narrative.py`) continua com os três momentos. Em "Objetivos" passam a entrar o Arauto e o Ancião quando acontecem.

### Na tela

- **O mapa.** `lib/arena.ts` ganha a posição dos três inibidores e das duas torres do Nexus de cada lado.
- **A cena.** O desenho marca cada estrutura caída e mostra o inibidor voltando depois de 5 minutos de jogo. A cena leva os jogadores a cada novo tipo de lance: inibidor e torre do Nexus pela rota, Arauto no ninho do Barão antes dos 20 minutos.
- **As linhas de lance:**
  - "{time} derrubou o inibidor do topo / do meio / de baixo";
  - "{time} derrubou uma torre do Nexus";
  - "{time} abateu o Arauto";
  - "{time} abateu o Dragão Ancião".
- **O placar.** Continua "Torres N, dragões M". As torres do Nexus contam como torres, como na Oracle's Elixir.
- **A duração na tela.** Cada jogo continua durando de 25 a 40 segundos. Há mais lances, então as torres de um mesmo avanço passam encadeadas, como já acontece no último avanço, e a folga entre lances diminui o bastante para caber. Nenhum lance fica mais curto do que hoje. Se não couber, as lutas da mesma janela de minutos se juntam.
- **Partidas antigas.** As que não têm os tipos novos de lance continuam abrindo e desenhando como hoje.

### Script de download

`scripts/etl_oracles_elixir/download.py` aponta para um endereço que agora dá 404. Ele passa a usar a pasta do Google Drive linkada na página de downloads da Oracle's Elixir, com o id de cada ano dentro do script (2023 a 2025 conhecidos). Ano sem id: o script pede para baixar à mão e diz onde colocar o arquivo.

## Decisões deixadas para quem constrói

- Como agrupar os abates em lutas dentro de cada intervalo, respeitando os lugares e o placar do jogo copiado.
- A folga sorteada em volta do horário de cada objetivo.
- Os novos tempos de tela, desde que um jogo inteiro caiba em 25 a 40 segundos.

## Como saber que funcionou

- **Ordem.** Teste sobre 2.000 jogos gerados: nenhuma estrutura fora de ordem, nenhum objetivo antes do horário, nenhuma torre externa antes dos 11 minutos.
- **Fidelidade.** Nesses mesmos jogos, a média de duração, de torres e de abates do vencedor e do perdedor fica a até 10% da tabela real.
- **Vencedor.** Para as mesmas sementes, o vencedor de cada jogo é igual ao de antes da mudança.
- **Na tela.** Um jogo longo e um curto, com o placar final igual ao resumo; uma partida antiga abrindo normalmente; e de 25 a 40 segundos por jogo.
