# Redesign visual do FF15

**Data:** 2026-12-21
**Status:** aprovado em 2026-12-21
**Substitui, no visual:** `2026-09-05-hextech-ui-redesign-design.md`

O que tem **[aprovado]** foi decidido vendo o protótipo. O que tem **[proposta]** ainda não foi visto e vale a partir da aprovação deste documento.

Protótipos em `docs/mockups/direcao-visual/`: `draft.html` (tela de draft, jogável) e `cartas-4.html` (cartas, bordas e ícones). Em caso de dúvida entre este texto e o protótipo, vale o protótipo.

## 1. Por que mudar

O site parece feito por gerador: selos em todo canto, setas e ícones dentro dos botões, brilho em tudo, frases de propaganda e um logo genérico. A base de League of Legends é boa e fica. O objetivo é parecer uma tela do cliente do LoL, com a carta do jogador como peça que a pessoa lembra.

**Pronto quando:**

- todas as rotas públicas usam a mesma linguagem e nenhuma tela antiga aparece no caminho;
- a pessoa faz o draft, joga o Mundial e chega ao resultado, no computador e no celular;
- nenhuma informação na tela é inventada pelo frontend.

**Fora do escopo:** regras do jogo, cálculo de nota, simulação, novas funções, animações de abertura de carta, `/admin` (só herda cores e fonte) e os ícones facetados (backlog).

**Não pode acontecer:** voltar a ter selo, brilho ou enfeite para preencher espaço; mostrar rosto de uma pessoa em carta de outra; revelar a nota no modo às cegas.

## 2. Caminhos considerados

| Caminho | Vantagem | Problema |
|---|---|---|
| Trocar só cores, fonte e botões das telas atuais | Rápido | Mantém os selos e a distribuição que motivaram a mudança |
| Refazer tudo e entregar de uma vez | Nunca há mistura de visual | Revisão enorme, erro aparece tarde |
| **Base primeiro, depois tela por tela em uma branch só** | Você revisa cada etapa no site real; o público só vê o conjunto pronto | A branch vive mais tempo e precisa acompanhar a `main` |

**[proposta]** Terceiro caminho. A direção visual (D), entre quatro testadas, está **[aprovada]**.

## 3. Linguagem visual

### Marca **[aprovado]**

Bandeira com o "F" recortado e, ao lado, "FF15" em Cinzel dourado. O mesmo desenho vira favicon. O cristal atual sai.

### Cores e letras **[aprovado]**

| Uso | Valor |
|---|---|
| Fundo | `#010a13` |
| Dourado (marca, contorno de botão) | `#c8aa6e` |
| Dourado escuro (linhas) | `#785a28` |
| Texto claro | `#f0e6d2` |
| Texto comum | `#b9b4a0` |
| Ciano (só foco e posição em destaque) | `#0ac8b9` |

- Cinzel em títulos, nomes, notas, menu e botões. Source Sans 3 no resto. As duas por `next/font`; sai o `@import` do Google.
- Fundo: paisagem de Runeterra escurecida, no topo da página. Nas páginas de texto, só o fundo liso.
- Cor de elo aparece apenas na carta. Vitória e derrota usam palavra e peso, nunca só cor.

### Regras de componente

- **Botão [aprovado]:** só texto, contorno dourado, fundo `#1e2328`. Sem ícone, seta ou brilho. Um botão principal por tela; ações menores viram link.
- **Lista [aprovado]:** linhas finas separando itens. Sem caixa dentro de caixa.
- **Aviso de erro [proposta]:** faixa no topo do conteúdo dizendo o que falhou e o que fazer, com "Tentar de novo" quando fizer sentido.
- **Carregando [proposta]:** o próprio esqueleto da tela, parado. O botão usado muda o texto ("Jogando…") e fica desativado.
- Não usar: selos, linha pequena acima do título, "•" juntando informações, emoji, maiúsculas em texto corrido, "OVR".

### Textos **[proposta]**

Verbo direto e frase curta: "Trocar cartas", "Jogar rodada", "Começar o Mundial". As posições são Topo, Selva, Meio, Atirador e Suporte. "Nota" no lugar de "Overall". "Draft" fica.

## 4. A carta

**[aprovado]** Proporção 2:3, formato em coluna. À esquerda, de cima para baixo: nota, ícone da posição, bandeira. Embaixo: nome, equipe e "LCK, 2024". Foto à direita, sem escudo de equipe e sem nome da posição escrito.

### Bordas **[aprovado]**

Uma arte por elo, gerada por `bordas.cjs` (20 a 55 KB cada). As faixas são as de `frontend/lib/tiers.ts`, sem mudança: Ferro 0–19, Bronze 20–29, Prata 30–39, Ouro 40–49, Platina 50–59, Esmeralda 60–69, Mestre 70–79, Grão-Mestre 80–89, Desafiante 90–100.

### Ícones de posição **[aprovado]**

SVG chapado, uma cor só, igual em todos os elos. São os de `carta.js`, com o Suporte novo.

### Fotos

- **[aprovado]** Jogador com foto mostra a foto. Sem foto, mostra o anônimo de frente na sombra, com a luz na cor do elo.
- **[proposta]** As imagens ficam em `frontend/public/fotos/` (WebP, 600 px de altura). Um arquivo `frontend/lib/fotos.ts` liga cada nome de jogador, em minúsculas, à imagem, ao enquadramento (centro do rosto e zoom) e ao crédito.
- **[proposta]** Nome sem registro nesse arquivo sempre cai no anônimo. A foto só entra quando a página de origem diz quem é a pessoa; ninguém é identificado pelo rosto.
- **[proposta]** Enquadramento padrão: rosto inteiro, olhos na mesma altura, sem passar por baixo da nota. A da Keria está fechada demais e precisa de outra foto ou de outro corte.
- A foto é apenas recortada. Não se altera rosto, corpo nem cenário.
- A primeira entrega sai com as quatro que temos (Faker, Chovy, Caps, Keria). São 261 jogadores; aumentar o acervo é trabalho separado.

### Bandeiras **[proposta]**

SVG no lugar do emoji, que no Windows aparece como duas letras. As cartas de hoje usam 20 países: KR, BR, CN, US, FR, CA, ES, PL, DK, SE, CZ, BE, DE, AU, NL, GR, RO, BG, SI, TW. País sem desenho mostra a sigla em texto.

### Modo às cegas **[proposta]**

No modo Desafiante o servidor não envia a nota durante o draft. A carta usa uma décima borda, de metal cinza liso e sem ornamentos, "?" no lugar da nota e luz neutra no anônimo. A borda nunca pode sugerir um elo. Ao fechar o time, notas e bordas aparecem.

## 5. Telas

### Topo e rodapé

- **Topo [aprovado]:** marca, Manager, Partida rápida, Ligas. **[proposta]** No celular, um botão "Menu" abre os três links.
- **Rodapé [proposta]:** links (Como jogar, Sobre, Perguntas, Termos, Privacidade, Créditos, Admin), fontes de dados, Endeavor Games e aviso da Riot. Sai a barra de números.

### Início `/` **[proposta]**

Título "Monte seu time e jogue o Mundial", uma frase, o botão "Começar draft" e três cartas reais, todas sobre a paisagem. Abaixo, uma linha para Partida rápida e outra para Ligas. Saem os três blocos com ícone e a chamada repetida no fim.

### Manager, entrada **[proposta]**

```
Novo draft
( ) Normal       Você vê a nota de cada carta.
( ) Desafiante   As notas só aparecem com o time fechado.
[ Começar draft ]

Seus drafts
21/12, 09:44     Desafiante     Time completo      Abrir
```

Se houver draft ou Mundial em andamento, o site abre direto nele, como hoje. "Sair do draft" volta para esta tela. Começar outro draft encerra o que estiver aberto; nesse caso o site pede confirmação.

### Draft **[aprovado]**

Como em `draft.html`: time à esquerda, mapa no centro, rodada e "Trocar cartas" à direita, cinco cartas embaixo. Um clique escolhe. Passar o mouse ou focar uma carta destaca a posição em ciano. No celular: rodada, cartas em faixa lateral, mapa, time.

**[proposta]** Enquanto a escolha é salva, a mão fica desativada. Se falhar, a mão volta igual e o aviso aparece.

### Time completo

**[aprovado]** Mesma tela do draft, com as cinco cartas escolhidas no lugar da mão.

**[proposta]**

- À direita: "Time completo", a nota do time, o entrosamento (de 0 a 100), os fatos que o explicam e o botão "Começar o Mundial". "Fazer outro draft" vira link.
- Os fatos são contagens simples: "3 jogadores da Coreia do Sul", "2 da T1". Sem repetição: "Nenhum jogador em comum de país ou equipe".
- Nota e entrosamento passam a vir do servidor. Hoje a tela faz a própria conta: média simples, enquanto o Mundial dá peso maior aos dois melhores, e um rótulo ("Excelente", "Boa", "Básica") com regra diferente da do jogo. Por isso o número muda de uma tela para a outra.

### Mundial **[proposta]**

```
Mundial                                        [ Jogar rodada 2 ]
Fase de grupos, rodada 2 de 3

Grupo A           Nota   V  D  Saldo Grupo B           Nota   V  D  Saldo
1 Seu time          82   1  0   +1   1 Gen.G, 2024       91   1  0   +1
2 T1, 2023          90   1  0   +1   2 G2 Esports, 2025  84   1  0   +1

Rodada 1     Rodada 2     Rodada 3
Seu time   1 x 0   Fnatic, 2023            Ver partida
T1, 2023   1 x 0   100 Thieves, 2024
```

- Uma tela só, com o botão sempre no mesmo lugar: "Jogar rodada 2", "Jogar quartas", "Jogar semifinal", "Jogar final". No celular ele fica preso embaixo.
- Duas abas: "Grupos" e "Mata-mata". A segunda abre sozinha quando os grupos acabam. Todos os oito times passam; os grupos definem os confrontos.
- O mata-mata é uma chave de três colunas com linhas finas. No celular, as fases ficam uma abaixo da outra.
- Adversários aparecem com nome e ano ("Gen.G, 2024"), obtidos da lista de times que a API já oferece. O Mundial envia só a sigla. Os textos dos jogos continuam com a sigla.
- Seu time aparece como "Seu time", em texto claro e com linha dourada à esquerda.
- Eliminado, você ainda pode avançar as rodadas até sair o campeão.
- No fim, o topo diz "Você é campeão mundial" ou "[Time] é campeão. Você parou na semifinal." Abaixo, suas cinco cartas e "Fazer outro draft".

### Resultado da partida **[proposta]**

Abre sobre o Mundial depois de cada rodada em que você joga, e ao clicar em "Ver partida".

```
Vitória
Seu time  2 x 1  T1, 2023
nota 82, entrosamento 54         nota 90, entrosamento 88

Jogo 1   Seu time venceu em 31 min, abates 22 x 14
         Rotas       …
         Objetivos   …
         Luta final  …
Jogo 2   …
[ Continuar ]
```

- O primeiro jogo vem aberto; os outros abrem ao clicar. Em MD1 não há lista.
- Os textos dos três momentos vêm da API. Os títulos são os nossos, escolhidos pela fase.
- Não mostra destaque da partida: o campo existe, mas o servidor nunca o preenche.
- Fecha com Esc e devolve o foco para onde estava.

### Partida rápida `/simulation` **[proposta]**

Dois campos de busca de time ("T1, LCK 2024") lado a lado, o formato (MD1, MD3, MD5) e "Jogar partida". O resultado usa o mesmo componente do Mundial, na própria página, com "Jogar de novo" e "Trocar times". Aqui a API envia o entrosamento como efeito na força, então o texto é "entrosamento: +2,1% na força", para não confundir com a escala de 0 a 100 do Mundial. Links com `?teamA=` e `?teamB=` continuam funcionando. Saem "Primeiro pick" e "Contra-pick", que não existem na simulação.

### Ligas `/leagues` **[proposta]**

Seletor de temporada, abas "Classificação" e "Mata-mata", com as mesmas tabelas e a mesma chave do Mundial. Sem simulação: "Esta temporada ainda não foi simulada" e o botão "Simular temporada". "Simular de novo" vira link e pede confirmação, porque apaga o resultado atual.

### Páginas de texto **[proposta]**

Uma coluna de até 70 caracteres, títulos em Cinzel, sem caixas. "Como jogar" mostra os nove elos com as próprias bordas. Página nova `/creditos`, com autor e licença de cada foto.

Correções obrigatórias:

- "Como jogar" fala em fase suíça e ida direta à semifinal. O certo é dois grupos de quatro, quartas e semifinal em MD3 e final em MD5.
- O início fala em 344 jogadores com nota de 50 a 99. São 261 jogadores e 750 cartas, e a escala vai de 0 a 100.

## 6. O que muda por baixo

- **API, duas mudanças, sem mexer no banco:** a carta passa a trazer `league` (hoje vem só a região do time), e o draft com time completo passa a trazer a nota do time e o entrosamento, pelos mesmos cálculos que o Mundial já usa.
- **Componentes compartilhados:** carta, borda, ícone, bandeira, botão, tabela de grupo, chave e resultado. Mundial, Ligas e Partida rápida usam os mesmos.
- **O que sai:** classes `lol-*` de moldura e brilho em `globals.css`, os campos de estilo de `tiers.ts` que ninguém mais usa, `MatchViewer` e as tabelas duplicadas.
- **Imagens:** paisagem e mapa passam de JPG/PNG (1 MB e 1,4 MB) para WebP.
- Nenhuma dependência nova. `bordas.cjs` usa o `sharp` que já vem com o Next e só roda quando a arte muda.
- No repositório ficam `draft.html`, `cartas-4.html`, `icones-facetados.html` e os arquivos que eles usam. As versões descartadas não entram.

## 7. Qualidade mínima

- Funciona de 360 px a 1440 px sem rolagem lateral da página.
- Tudo dá para fazer pelo teclado, com foco visível. Contraste mínimo de 4,5:1 no texto.
- O nome acessível da carta traz jogador, posição, nota, elo e equipe. Às cegas, traz "nota oculta" e nenhum elo.
- Sem movimento quando o sistema pede para reduzir.
- Testes: faixas de elo (já existe), nome do jogador para foto com queda no anônimo, carta às cegas sem nota e sem elo, contagens de entrosamento `league` na resposta da API, e nota e entrosamento do time completo iguais aos do Mundial. O teste do rodapé muda junto, porque hoje exige a barra de números.

## 8. Ordem de construção

1. **Base:** cores, fontes, marca, topo, rodapé, botão, carta e as duas mudanças na API.
2. **Manager até o time completo:** entrada, draft, às cegas, time completo.
3. **Mundial e resultado.**
4. **Partida rápida e Ligas,** com as peças da etapa 3.
5. **Início, páginas de texto e limpeza** do estilo antigo.

Cada etapa termina com a tela no ar localmente para você ver antes da próxima. O merge é um só, no fim.

A branch `feat/multiplayer-ready` mexe em Ligas, Privacidade e nas chamadas à API, e deixa "Simular de novo" só para administradores. O melhor é ela entrar na `main` antes da etapa 4; se entrar, vale a regra dela.

## 9. Riscos conhecidos

- **Fotos:** as licenças cobrem o trabalho do fotógrafo, não o direito de imagem do jogador. Decidir isso antes de divulgar.
- **Riot:** os ícones de posição e o mapa são do próprio jogo (pedido em 21/12/2026; valem no lugar dos ícones do protótipo), e as bordas seguem de perto as formas do LoL. Conferir a política de projetos de fãs antes de divulgar.
- **Bordas:** Ferro, Bronze, Ouro e Platina foram desenhadas sem referência direta; a pintura é um pouco mais lisa que a original.
- **Peso no celular:** cinco cartas somam cerca de 800 KB nas imagens atuais. A meta é ficar abaixo de 400 KB com as fotos em WebP.

## 10. Livre para quem constrói

Nomes de componentes, divisão de arquivos, tempo das transições e ajustes de espaço, desde que o resultado bata com o protótipo.
