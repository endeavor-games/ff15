# Português e inglês no site: design

## Por quê

O site só existe em português: `lang="pt-BR"` é fixo e os textos estão escritos direto nas telas. Quem abre com o navegador em inglês vê o mesmo que um brasileiro. O objetivo é que essa pessoa consiga jogar e ler tudo em inglês sem configurar nada.

## Metas

- Todas as telas e páginas de texto em português e em inglês, menos o admin.
- O idioma certo já na primeira visita, pelo navegador, e um jeito de trocar que fica salvo.
- Cada idioma com o seu endereço, para compartilhar e aparecer em busca.
- Faltar uma tradução quebra o build, em vez de aparecer em português no meio do inglês.
- Entrar um terceiro idioma pede um dicionário novo e as páginas de texto, sem mexer nas telas.

## Fora do escopo

- Outros idiomas agora (espanhol e coreano são os candidatos).
- O painel de admin e as mensagens que o servidor manda junto com os erros. O site já escolhe o texto do erro pelo código (404, 409, 422), então elas não aparecem fora do admin.
- Escolher idioma pelo país. Um brasileiro nos EUA continua em português.
- Traduzir nomes de jogador, time e liga, e as partidas já salvas.
- Avisar os buscadores de que as duas versões são a mesma página (`hreflang`). Isso exige o endereço público definitivo, que ainda não existe. Até lá eles chegam ao inglês pelo link do rodapé.

## O que não pode acontecer

- Mudar os endereços em português que já existem.
- Quem escolheu um idioma ser mandado de volta para o outro.
- Mandar sozinho para o inglês uma pessoa que ainda encontraria textos em português.
- A mesma frase da partida escrita no servidor e no site, com risco de ficarem diferentes.

## Abordagens consideradas

**Textos**

- **A. Dicionários próprios em TypeScript.** Um arquivo por idioma, com o mesmo formato; o compilador acusa o que faltar. Frases com número ou nome são funções. Escolhida: são dois idiomas, os módulos de `lib/` continuam sem React e testáveis com `node --test`, e não entra dependência.
- **B. Biblioteca `next-intl`.** Traz plural, datas e rotas prontos. É mais uma dependência, com formato próprio de mensagem, para resolver pouco mais do que dois arquivos e o `Intl` do navegador resolvem. Vale rever se um dia houver muitos idiomas ou tradutores de fora.
- **C. Deixar para a tradução do navegador.** Custo zero, mas erra os termos do jogo, não alcança o texto desenhado no mapa e depende de a pessoa aceitar.

**Resumo da partida**

- **A. O servidor manda os fatos e o site escreve a frase.** Escolhida.
- **B. O servidor escreve nos dois idiomas.** Dobra o texto salvo de cada Mundial, e cada idioma novo mexe no servidor.
- **C. O site calcula tudo pelos lances (`timeline`).** Não serve para as partidas dos outros times, que são salvas sem lances.

## Como funciona

### Endereços e escolha do idioma

O português fica como está (`/manager`). O inglês ganha `/en` na frente (`/en/manager`), com o mesmo nome de página: `/en/como-jogar`, não `/en/how-to-play`.

| Situação | O que a pessoa vê |
|---|---|
| Endereço com `/en` | Inglês, sempre |
| Endereço sem `/en`, com escolha salva | O idioma escolhido |
| Endereço sem `/en`, sem escolha, navegador prefere português (`pt`, `pt-BR`, `pt-PT`) | Português |
| Endereço sem `/en`, sem escolha, navegador prefere outro idioma | Vai para `/en`, mesma página |
| Endereço sem `/en` e navegador que não informa idioma (caso comum dos buscadores) | Português |

Entre português e inglês vale o que vier primeiro na lista do navegador; se nenhum dos dois estiver nela, inglês. A ida para `/en` é temporária (307), mantém o que vier depois do `?` e não pode ser guardada em cache.

O rodapé ganha "English" nas páginas em português e "Português" nas em inglês: o link leva à mesma página no outro idioma e salva a escolha no cookie `ff15_lang`, por um ano. O cookie só nasce desse clique. A página de Privacidade, que hoje fala só do armazenamento do navegador, passa a citá-lo.

Trocar de idioma no meio de um draft não perde nada, porque o draft vive no servidor. Uma partida ao vivo em andamento na tela é interrompida.

`/admin` não muda de idioma, e `/en/admin` leva a `/admin`.

### Organização no código

- As páginas passam para `app/[lang]/`. O `middleware.ts` faz o endereço sem prefixo mostrar a versão `pt`, decide a ida para `/en` e ignora `/api`, `/_next` e arquivos. As páginas continuam geradas no build.
- A decisão de idioma é uma função pura em `lib/i18n/`, que recebe endereço, cookie e lista do navegador, para ser testada sem servidor.
- `lib/i18n/pt.ts` define o formato do dicionário e `lib/i18n/en.ts` é obrigado a segui-lo.
- As telas leem o dicionário por um contexto criado no layout. Os módulos de `lib/` (`bracket`, `match`, `roster`, `live`, `tiers`, `roles`) recebem o dicionário por parâmetro.
- As seis páginas de texto têm um arquivo de conteúdo por idioma, em vez de frases soltas no dicionário.
- Todo link interno usa um componente só, que põe o `/en` quando preciso.
- Título, descrição da aba e `lang` do HTML seguem o idioma.

### Casos que pedem cuidado

- **Países:** em português o nome já vem com a preposição ("da Coreia do Sul"). Em inglês sai do `Intl.DisplayNames`, com "the" nos poucos que pedem ("the United States").
- **Datas e números:** `pt-BR` e `en-US`.
- **Créditos:** autor e licença vêm prontos do gerador de fotos ("autor não informado", "direitos reservados, uso justo", "direitos da Riot Games"). O site traduz esses textos fixos ao mostrar; o arquivo gerado não muda.
- **Colocação no Mundial:** o servidor manda códigos em português (`VICE-CAMPEÃO`). O site já os usa só como código.
- **Endereço do redirecionamento:** dentro do Docker o Next escuta em `0.0.0.0:3000`. Conferir na imagem, atrás do proxy, que a ida para `/en` usa o endereço público.

### Resumo da partida

Cada jogo ganha `facts`, sem nenhuma frase:

| Campo | Conteúdo |
|---|---|
| `winner` | lado que venceu, `a` ou `b` |
| `early` | abates de cada lado nas rotas e quem saiu na frente no ouro (`a`, `b` ou ninguém) |
| `dragons` | dragões de cada lado |
| `objectives` | Arauto, Barão e Dragão Ancião: qual, lado, minuto e se foi roubado |
| `last_fight` | abates de cada lado na última luta |
| `comeback` | se o vencedor virou no ouro |

Os limites (o que conta como "saiu na frente" ou "virada") continuam no servidor. As frases de rotas, objetivos e luta final passam para o dicionário do site, com os testes atuais delas, e o português fica idêntico ao de hoje. As frases usam só o nome do time, sem liga nem ano, como hoje; quando o mesmo time joga contra si em outro ano, o ano entra para diferenciar os dois. O servidor deixa de gerar `acts`. O `narrative_log` continua sendo gravado, em português, como registro; o site só o mostra em partidas sem detalhes por jogo.

Partida salva antes disso não tem `facts`: o site mostra o texto gravado, em português, nos dois idiomas. Não precisa de migração.

### Vocabulário em inglês

| Português | Inglês |
|---|---|
| Partida rápida, Ligas, Mundial | Quick match, Leagues, Worlds |
| nota, entrosamento, troca (de cartas) | rating, chemistry, reroll |
| Topo, Selva, Meio, Atirador, Suporte | Top, Jungle, Mid, Bot, Support |
| Ferro, Prata, Ouro, Platina, Esmeralda, Mestre, Grão-Mestre, Desafiante | Iron, Silver, Gold, Platinum, Emerald, Master, Grandmaster, Challenger |
| Arauto, Barão, Dragão Ancião, abate | Herald, Baron, Elder Dragon, kill |
| MD1, MD3, MD5 | Bo1, Bo3, Bo5 |

Valem as mesmas regras de texto do site: frases simples, sem selos, setas, emoji nem "OVR".

## Etapas

1. **Telas e páginas.** Endereços, dicionários, seletor e as páginas de texto. O inglês funciona em `/en` e pelo rodapé, mas ninguém é levado para lá sozinho, porque o resumo da partida ainda está em português.
2. **Resumo da partida e idioma automático.** `facts` no servidor, frases no site e, só então, a ida automática para `/en`.

Cada etapa é um PR. Os Termos e a Privacidade em inglês entram na etapa 1, depois que o responsável pelo projeto ler. As duas versões dizem que, em caso de diferença, vale a em português.

## Critérios de pronto

- Endereços em português mostram o mesmo texto de hoje; os testes atuais das frases passam sem mudar o texto esperado. As exceções são o seletor no rodapé, o cookie na Privacidade, a regra de prevalência nos Termos e na Privacidade e o ano quando um time joga contra si mesmo.
- Um draft, um Mundial, uma partida rápida e uma liga jogados em `/en`, no computador e no celular, sem texto em português nem texto cortado (fora partidas antigas).
- Testes cobrem a tabela de escolha do idioma, incluindo `?teamA=` mantido e `/api` ignorado.
- `copy.test.mjs` passa a conferir também os dicionários e as páginas de conteúdo.
- Um teste procura letras acentuadas e palavras comuns do português no dicionário inglês.
- Na imagem Docker, atrás do proxy, a ida para `/en` cai no endereço público.
- `CLAUDE.md` diz onde ficam os textos e que toda frase nova entra nos dois idiomas.

## Decisões minhas para conferir

- Os nomes de página ficam em português também no inglês (`/en/como-jogar`). Traduzi-los pediria uma tabela de endereços para ganhar só aparência.
- A ida automática para o inglês só liga na etapa 2.
- "Mundial" vira "Worlds", como os jogadores chamam em inglês.
- Um brasileiro que abre um link `/en` vê inglês, porque o endereço é explícito; o rodapé leva ao português.
- A versão em português dos Termos prevalece.
