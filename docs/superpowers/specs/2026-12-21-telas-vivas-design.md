# Telas vivas: o Manager com a energia da partida

Data: 2026-12-21. Continua `2026-12-21-redesign-visual-design.md` e muda uma decisão dele (ver "O que muda no redesenho").

## Por que

A partida ao vivo ficou viva: mapa, azul e vermelho dos times, movimento. O resto do site ficou parado: texto, fundo do LoL e cartas que não respondem. O draft é onde mais falta. A pessoa passa a maior parte do tempo no Manager, e é ali que ela precisa sentir a mesma emoção da partida.

## Objetivo

Toda ação da pessoa tem uma resposta visível, e todo resultado chega como acontecimento, não como texto trocado.

**Não é objetivo:** som, novas funções, mudar regras ou a API, mexer em `/admin` ou nas páginas de texto.

**Seria fracasso mesmo funcionando:**
- voltar o brilho, o selo ou o enfeite que o redesenho tirou;
- movimento que se repete sozinho sem a pessoa fazer nada;
- animação que atrasa um clique ou a chamada à API;
- tela que fica esperando a animação acabar para aceitar a próxima ação.

## Caminhos considerados

| Caminho | Ganho | Custo |
|---|---|---|
| Só transições CSS nos estados que já existem | Pouco código | Não dá a carta voando até o mapa nem a mão chegando carta a carta |
| **Movimento por momento, com CSS e animações da Web, sem biblioteca** (escolhido) | Cada momento do jogo ganha sua cena; nada novo no `package.json` | Cada cena precisa de teste no navegador |
| Biblioteca de animação (Framer Motion) | Menos código por cena | Dependência nova, e o site ainda não usa nenhuma |

Escolhido o do meio, porque o site já tem tudo o que precisa: `element.animate()` e CSS.

## Regras para todo movimento

- **Uma chave só:** "Reduzir efeitos" (`lib/effects.ts`, `ff15_effects`) vale para o site inteiro. Desligada, cada cena pula direto para o estado final. Ela segue o "reduzir movimento" do sistema até a pessoa escolher. O link "Reduzir efeitos" aparece no draft e no Mundial, como já aparece na partida.
- **Duração:** de 150 a 600 ms. A exceção é o momento de campeão, que tem até 2,5 s e pode ser pulado com clique ou Esc.
- **Nada espera a animação:** o clique chama a API na hora. Se a resposta chegar antes do fim da cena, a cena termina no estado novo.
- **Cores:** as da partida. O seu time é azul `#3fc1e0` e o adversário é vermelho `#e8574f`. O dourado continua sendo moldura e texto. A cor de elo continua só na carta.
- **Movimento parado não existe:** nenhuma pulsação, rotação ou brilho que se repita sozinho.

## Draft

1. **A mão chega:** as cartas entram uma a uma, a cada 90 ms, viradas de costas com a borda neutra, e viram de frente. No modo às cegas, a nota continua escondida depois de virar.
2. **Mirar:** com o mouse ou o foco numa carta, ela sobe 6 px. A posição dela no mapa e na lista "Seu time" acende em azul (hoje é turquesa `#0ac8b9`, que passa a ser o azul do time).
3. **Escolher:** a carta escolhida encolhe e voa até a posição dela no mapa, virando a foto redonda. As outras caem e somem. A linha da posição em "Seu time" se preenche com o nome. Na tela estreita, onde o mapa fica abaixo, a carta sobe só até a lista.
4. **Trocar cartas:** a mão atual desce e some, e a nova chega como no passo 1.
5. **Time completo:** as cinco posições do mapa acendem em azul, uma após a outra, do Topo ao Suporte. A nota do time e o entrosamento contam de 0 até o valor em 600 ms.

## Mundial

1. **Depois de cada rodada,** ao voltar da partida:
   - a tabela de grupos reordena as linhas deslizando para a posição nova;
   - o placar novo aparece com um destaque curto.
2. **Mata-mata:** quem vence fica destacado no confronto. A linha até a rodada seguinte se desenha, e o nome entra na vaga de lá subindo.
3. **Seu time** é sempre azul nas tabelas e na chave. Hoje ele é só dourado mais forte.
4. **Campeão:**
   - ao vencer a final, o mapa ocupa a área do Mundial, os cinco jogadores do seu time aparecem nele em azul e o título "Campeão do Mundial" entra;
   - ao cair, a chave mostra onde você parou, sem cena.

## Início e Ligas

- **Início:** as três cartas chegam viradas e viram, como no draft. Isso acontece uma vez, ao abrir a página. O fundo do topo passa a ser o mapa escurecido, com azul de um lado e vermelho do outro.
- **Ligas:** a chave usa a mesma linha e a mesma entrada de nome do Mundial. A tabela de grupos fica parada, porque ninguém joga ali.

## O que muda no redesenho

O redesenho deixou de fora as "animações de abertura de carta". Este documento as traz para dentro, com as regras acima. O resto continua valendo: sem selo, sem brilho de enfeite, sem seta e sem "OVR".

## Como saber que está certo

- **Testes:** o que é conta fica em `lib/` sem React e ganha teste (`node --test`):
  - o tempo de entrada de cada carta;
  - a contagem de 0 até a nota;
  - a ordem das linhas antes e depois de uma rodada;
  - "efeitos desligados pula para o fim".
- O teste de textos (`copy.test.mjs`) continua passando.
- **No navegador, em 360 e 1280 px, com efeitos ligados e desligados:**
  - draft inteiro (mão, mirar, escolher, trocar, time completo);
  - uma rodada do Mundial;
  - a final;
  - o início;
  - uma liga.
- Clicar rápido em duas cartas seguidas, ou trocar durante a chegada da mão, não quebra a tela nem escolhe duas vezes.
- Leitor de tela: os textos e a ordem de foco não mudam. O que se move é só o desenho (`aria-hidden` onde já é).

## Fica a cargo de quem constrói

- As curvas de cada movimento.
- Como medir o ponto de partida e de chegada da carta voando.
- Onde guardar cada cena: no componente da tela ou num arquivo ao lado.
