# Partida ao vivo

**Data:** 2026-12-21
**Status:** aprovado em 2026-12-21
**Depende de:** `2026-12-21-redesign-visual-design.md` (cores, fontes, vocabulário e regras de texto)

O que tem **[aprovado]** foi decidido vendo o protótipo. O que tem **[proposta]** vale a partir da aprovação deste documento.

Protótipo: `docs/mockups/partida-ao-vivo/index.html`. Para ritmo, movimento e aparência, em caso de dúvida vale o protótipo. O roteiro dele é inventado; os dados vêm do que está descrito aqui.

## 1. Por que mudar

Hoje a pessoa monta o time, clica em jogar e recebe um texto. A partida, que é a recompensa do draft, não acontece na tela. O jogo ficou parado, e o LoL não é assim.

**Pronto quando:**

- a pessoa assiste à própria partida no Mundial e na Partida rápida, jogo a jogo, com os dez jogadores reais no mapa;
- o que se vê, o placar, os textos e o vencedor contam a mesma história;
- dois jogos da mesma série são diferentes entre si;
- quem não quer assistir chega ao resultado em um clique.

**Fora do escopo:** decisões durante a partida, som, campeões e itens, partidas das Ligas, partidas entre outros times do Mundial, animações do draft, inglês e cartão de compartilhar.

**Não pode acontecer:** o resultado aparecer antes de a pessoa assistir; a animação mudar quem ganha; o servidor dizer uma coisa e a tela mostrar outra.

## 2. Caminhos considerados

| Caminho | Vantagem | Problema |
|---|---|---|
| A tela inventa os lances a partir do placar | Não mexe no servidor | Rever a partida mostra outra história, e o frontend inventa informação |
| O servidor simula cada segundo e transmite | Permite decisões durante o jogo no futuro | Servidor e conexão muito mais complexos para algo que hoje só se assiste |
| **O servidor cria a lista de lances e a tela encena** | Uma história só, repetível e testável; a tela cuida do movimento | A lista ocupa espaço no registro do Mundial |

**[proposta]** Terceiro caminho.

## 3. O que a pessoa vive

### No Mundial **[proposta]**

1. Clica em jogar. A partida abre em tela cheia, sem mostrar antes o placar, a tabela ou o chaveamento atualizados.
2. Assiste ao jogo 1. No fim aparecem "Vitória" ou "Derrota", o placar da série e "Próximo jogo".
3. Depois do último jogo, "Ver resultado" abre o resumo que já existe (`MatchResult`). "Continuar" volta ao Mundial atualizado.
4. Em "Ver partida", nas partidas da pessoa, o resumo ganha "Assistir de novo".

Se a pessoa recarregar a página no meio, o Mundial aparece já atualizado e a partida continua disponível em "Assistir de novo". Nada é jogado duas vezes.

### Na Partida rápida **[proposta]**

"Jogar partida" abre a mesma tela e termina no mesmo resumo, também com "Assistir de novo". O primeiro time ocupa o lado azul, e o título do fim é "T1, LCK 2024 venceu" em vez de "Vitória".

### Controles

- **[aprovado]** Pausar, Acelerar (2,5 vezes), Pular para o fim (do jogo atual) e Reduzir efeitos.
- **[proposta]** Ver resultado: pula a série inteira. Uma final MD5 pode passar de dois minutos.
- **[proposta]** Se a aba do navegador fica escondida, a partida pausa sozinha.

## 4. A tela **[aprovado]**

- Placar no topo com times, abates, torres, dragões, relógio e situação da série. Abaixo, a barra de vantagem de ouro.
- Mapa no centro. Times dos dois lados, com foto, nome, posição ou origem e abates/mortes/assistências. Gráfico de ouro e lista de lances embaixo.
- No celular as listas dos times somem; mapa, controles, ouro e lances ficam em uma coluna.
- Seu time é sempre azul e começa embaixo à esquerda. A troca de lado do motor não aparece na tela.
- Quem não tem foto usa o jogador anônimo, como nas cartas.

### Movimento

- Jogadores andam perto da sua rota, tropas avançam conforme a vantagem, a selva circula.
- **O rio é o caminho dos objetivos.** Os dois times entram por ele para disputar dragão e Barão, a água tem correnteza e quem está nela deixa ondas. Quem perde a disputa recua. *(Pedido na aprovação; já está no protótipo.)*
- A câmera se aproxima em lutas e objetivos e volta depois.
- Anúncio grande só para primeiro abate, primeiro dragão de cada time, Barão, equipe eliminada e fim. Um lance novo troca o anúncio anterior.
- Um jogo dura de 25 a 40 segundos na velocidade normal.

### Efeitos e acessibilidade **[proposta]**

- A primeira visita segue a preferência do sistema. O botão "Ligar efeitos" ou "Reduzir efeitos" muda isso e fica salvo no navegador. Assim, quem desligou as animações do Windows ainda pode ligar as do FF15.
- Com efeitos reduzidos: sem câmera, partículas, correnteza, clarões e tremor. Os jogadores aparecem no lugar do lance, e placar e lista funcionam igual.
- Nenhum clarão pisca mais de três vezes por segundo. Os golpes seguidos do protótipo precisam obedecer a isso.
- O leitor de tela recebe os lances em texto, um por vez, e não os movimentos. Tudo funciona pelo teclado, e o foco vai para o botão principal no fim de cada jogo.

## 5. Os lances

### Como o servidor decide **[proposta]**

- O vencedor de cada jogo continua sorteado exatamente como hoje. A mesma semente dá os mesmos vencedores de antes.
- Os lances usam um sorteio separado, derivado da semente da partida e do número do jogo. A mesma semente repete os mesmos lances.
- Para cada jogo, sorteia-se quem sai na frente nas rotas e nos objetivos, com as chances que o motor já calcula para essas fases. A luta final é de quem venceu o jogo. Daí saem as viradas, os domínios e os jogos apertados.
- Quem abate é sorteado com peso pela nota do jogador e pela posição. Suporte abate menos e tem mais assistências.

### Regras que todo jogo obedece

1. Os lances vão em ordem de tempo, e o último é o Nexus, derrubado pelo vencedor.
2. O placar é a soma dos lances. Nada é informado à parte.
3. Ninguém abate ou morre enquanto está fora do mapa. O tempo de volta cresce com o relógio do jogo.
4. Torres caem de fora para dentro em cada rota. Antes do Nexus, uma rota inteira do perdedor caiu.
5. Primeiro dragão a partir dos 5 minutos e Barão a partir dos 20. No máximo um de cada por disputa.
6. Cada jogo tem de 10 a 16 lances e de 8 a 26 abates, e termina entre 24 e 40 minutos.
7. No último lance, o vencedor está à frente no ouro.

### Formato

Cada jogo em `games_narrative` ganha `timeline`, uma lista de:

| Campo | Conteúdo |
|---|---|
| `minute` | minuto do jogo, com decimais |
| `kind` | `fight`, `dragon`, `baron`, `tower` ou `nexus` |
| `side` | `a` ou `b`, quem ganhou o lance |
| `place` | `top`, `mid`, `bot`, `river` ou `base`; nas torres, a rota |
| `kills` | lista de `side`, `killer`, `victim` e `assists`, por posição |
| `stolen` | verdadeiro quando o objetivo foi roubado |
| `gold` | vantagem do lado A depois do lance |

A partida ganha `rosters`, com posição, nome, time e ano dos cinco jogadores de cada lado. Vêm das cartas escolhidas, no time da pessoa, e dos titulares reais, nos adversários.

`duration_min`, `kills_winner`, `kills_loser` e os três textos passam a ser calculados a partir dos lances. Os textos deixam de citar coisas que não aconteceram, como um Barão que ninguém fez.

### O que é guardado

- **Mundial:** lances e times só das partidas da pessoa, dentro do registro que já existe. Sem migração de banco.
- **Partida rápida:** os lances vão na resposta e não são guardados, porque não há tela que reabra essa partida.
- **Partidas antigas:** sem lances, abrem direto no resumo, sem "Assistir de novo".

## 6. Quando algo dá errado

- Falha ao jogar: o aviso que já existe, e a tela da partida não abre.
- Lances ausentes ou incompletos: abre o resumo.
- Foto que não carrega: jogador anônimo.
- Aparelho lento: o tempo da partida segue o relógio, e quadros são pulados em vez de a partida ficar lenta.

## 7. Como conferir

- **Servidor:** as sete regras testadas sobre centenas de sementes e com times iguais, muito fortes e muito fracos. Teste de que os vencedores não mudaram para sementes fixas e de que a mesma semente repete os lances.
- **Frontend:** a conversão de lances em placar e cena fica separada do desenho e é testada sem navegador. Pular para o fim e assistir até o fim chegam ao mesmo placar.
- **Na tela:** Mundial completo e Partida rápida em 1280, 820 e 360 px, com efeitos ligados e reduzidos, só com teclado e com a página recarregada no meio.

## 8. Ordem de construção

1. Lances e times no servidor, com os textos derivados deles.
2. Tela da partida, ligada à Partida rápida, que é o caminho mais curto para ver funcionando.
3. Mundial: tela cheia sem revelar o resultado e "Assistir de novo".

Cada etapa é revisável no site antes da seguinte, na mesma branch do redesign.

## 9. Fica com quem constrói

Nomes de arquivos e componentes, pesos dos sorteios, valores de ouro por lance e a técnica de desenho, sem biblioteca nova. Ajustes pequenos de ritmo são livres dentro das durações acima.

## 10. Antes de abrir ao público

O mapa e os ícones são da Riot, e a política dela para projetos de fãs restringe esse uso. Isso já vale para o draft atual, mas a partida ao vivo aumenta a dependência do mapa. A conversa com a Riot, ou um mapa próprio, precisa ser resolvida antes de divulgar. Por isso a imagem do mapa e as posições ficam em um lugar só, fáceis de trocar.
