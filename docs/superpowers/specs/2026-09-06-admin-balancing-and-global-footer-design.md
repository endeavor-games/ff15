# Design Doc: Portal Administrativo (Shell & Balanceamento) e Footer Global

**Data:** 2026-09-06  
**Status:** Aprovado  
**Escopo:** Sub-projeto 1 do Portal Admin (Shell Admin + Módulo de Balanceamento de Draft e Rating V2) & Componente de Footer Global (com métricas do acervo e páginas institucionais descritas no `BACKLOG.md`).

---

## 1. Contexto e Motivação

Com a implementação recente do **Rating V2** e da **Curva de Raridade do Draft em 6 Faixas de Elo** (persistida na tabela `draft_rarity_configs`), o sistema passou a suportar calibração probabilística e matemática fina. No entanto, para ajustar parâmetros de simulação ou balancear as chances de cartas de elos altos/baixos, ainda era necessário rodar scripts manuais ou alterar código.

Além disso, conforme especificado em [`docs/BACKLOG.md`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/docs/BACKLOG.md#L90-L98), a aplicação requer:
1. Um **Footer Global Informativo** (inspirado no modelo do 7a0.com.br) que exiba as métricas autênticas do acervo de dados, links institucionais e o aviso legal da Riot Games (*Legal Jibber Jabber*).
2. Páginas informativas dedicadas: `/como-jogar`, `/sobre`, `/faq`, `/termos` e `/privacidade`.
3. Um ponto de entrada discreto no rodapé para o **Console Administrativo** (`/admin`).

Para atender a essas necessidades mantendo o desenvolvimento ágil, o Portal Admin completo foi decomposto em 3 sub-projetos:
- **Sub-projeto 1 (Este Design):** Shell Admin + Módulo de Balanceamento/Draft/Rating V2 + Footer Global e Páginas Institucionais.
- **Sub-projeto 2:** Gestão e Edição de Entidades (Jogadores, Times e Ligas).
- **Sub-projeto 3:** Operações de ETL (Leaguepedia/Oracle's Elixir/Riot SoloQ) e Logs de Execução.

---

## 2. Arquitetura da Solução

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                    Frontend (Next.js)                   │
                    │                                                         │
                    │  ┌──────────────┐   ┌─────────────┐   ┌──────────────┐  │
                    │  │ / (Manager)  │   │ /simulation │   │   /leagues   │  │
                    │  └──────┬───────┘   └──────┬──────┘   └──────┬───────┘  │
                    │         └──────────────────┼─────────────────┘          │
                    │                            │ (Layout Global)            │
                    │                            ▼                            │
                    │       ┌──────────────────────────────────────────┐      │
                    │       │         Global Footer (Footer.tsx)       │      │
                    │       │  [Métricas] [Links Institucionais] [Admin]│      │
                    │       └────────────────────┬─────────────────────┘      │
                    │                            │                            │
                    │                            ▼ (Clique [⚙️ Painel Admin])  │
                    │             ┌─────────────────────────────┐             │
                    │             │    /admin (Shell Admin)     │             │
                    │             │ [Balanceamento] [Jogadores] │             │
                    │             └──────────────┬──────────────┘             │
                    └────────────────────────────┼────────────────────────────┘
                                                 │ Header: X-Admin-Token
                                                 ▼
                    ┌─────────────────────────────────────────────────────────┐
                    │                   Backend (FastAPI)                     │
                    │                                                         │
                    │           interfaces/api/routers/admin.py               │
                    │           (Dependência: require_admin_token)            │
                    │                                                         │
                    │    GET/PUT /admin/config/rarity/{difficulty}            │
                    │    GET/PUT /admin/config/rating                         │
                    │    POST    /admin/config/reset                          │
                    │    POST    /admin/recompute/cards                       │
                    │    POST    /admin/recompute/ratings                     │
                    └────────────────────────────┬────────────────────────────┘
                                                 │
                                                 ▼
                    ┌─────────────────────────────────────────────────────────┐
                    │                  PostgreSQL Database                    │
                    │                                                         │
                    │  draft_rarity_configs         rating_v2_configs         │
                    │  (normal, challenger)         (anchor, mults, bonus)    │
                    └─────────────────────────────────────────────────────────┘
```

---

## 3. Especificação do Footer Global e Páginas Institucionais

### 3.1. Componente `Footer.tsx`
Localização: `frontend/components/Footer.tsx`, inserido em `frontend/app/layout.tsx`.
Estilo: Hextech LoL Client (`bg-lol-stone-900/95`, borda superior `border-t border-lol-gold-500/30`).

Estrutura visual:
1. **Barra de Métricas do Acervo:**
   - 4 blocos de destaque com contadores em dourado e labels em pedra polida:
     - `5 Ligas Oficiais` (LCK, LPL, LEC, LCS, CBLOL)
     - `50 Equipes Reais`
     - `261+ Pro-Players Autênticos`
     - `173 Campeões Canônicos`
2. **Quatro Colunas de Navegação:**
   - **Coluna 1 (Identidade & Legal):**
     - Logo FF15 com insígnia `v2.0`
     - Texto de proposta de valor: simulação com 100% de dados e pro-players reais.
     - Disclaimer legal obrigatório: *"FF15 isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games..."*
   - **Coluna 2 (Guia do Jogo):**
     - Link para `/como-jogar`
     - Destaque para o ciclo em 3 passos (*Drafte*, *Entrose*, *Conquiste*) e os 9 elos.
   - **Coluna 3 (Sobre o Projeto):**
     - Link para `/sobre` (a proposta "7a0 do LoL")
     - Link para `/faq` (dúvidas frequentes de ratings e simulação)
     - Link para `/termos` (uso recreativo sem fins comerciais)
     - Link para `/privacidade` (compromisso de zero rastreamento)
   - **Coluna 4 (Fontes & Acesso Admin):**
     - Links externos de atribuição para Leaguepedia e Oracle's Elixir.
     - Botão discreto `[ ⚙️ Painel Admin ]` estilizado com borda dourada direcionando para `/admin`.
3. **Barra Inferior de Rodapé:**
   - Copyright 2026 FF15, indicação de dados reais de 2024 e badge `Hextech Engine v2`.

### 3.2. Páginas Institucionais Dedicadas
Criadas sob `frontend/app/`:
- **`frontend/app/como-jogar/page.tsx`**:
  - Explicação das 3 fases: *01 Drafte* (picks por rota, rerolls limitados, blind draft no desafiante), *02 Entrose* (bônus por nacionalidade e mesma equipe), *03 Conquiste* (Mundial com Fase Suíça e Playoffs MD1/MD3/MD5).
  - Tabela visual dos 9 elos de Overall (Ferro até Desafiante com badges e faixas numéricas).
- **`frontend/app/sobre/page.tsx`**:
  - Manifesto da solução: autenticidade de dados reais, valor para a comunidade de esports de LoL, histórico e tecnologias.
- **`frontend/app/faq/page.tsx`**:
  - Accordion interativo abordando: como funciona o Rating V2, como o entrosamento impacta a simulação, como ocorrem as zebras/upsets e confirmação de gratuidade do jogo.
- **`frontend/app/termos/page.tsx`**:
  - Termos de uso recreativo e conduta amigável.
- **`frontend/app/privacidade/page.tsx`**:
  - Política de privacidade transparente: sem anúncios, sem rastreadores, sem dados sensíveis de usuários coletados.

---

## 4. Modelo de Dados e Persistência

### 4.1. Migration Alembic: `0014_rating_v2_configs.py`
Cria a tabela `rating_v2_configs` no PostgreSQL:

```sql
CREATE TABLE rating_v2_configs (
    id SERIAL PRIMARY KEY,
    anchor_ovr NUMERIC(5, 2) NOT NULL DEFAULT 70.00,
    spread_scale NUMERIC(5, 2) NOT NULL DEFAULT 60.00,
    lck_multiplier NUMERIC(4, 2) NOT NULL DEFAULT 1.05,
    lpl_multiplier NUMERIC(4, 2) NOT NULL DEFAULT 0.98,
    lec_multiplier NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    lcs_multiplier NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    cblol_multiplier NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    max_accolade_bonus NUMERIC(4, 2) NOT NULL DEFAULT 2.50,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```
Seed inicial automático na migration com `id=1` e os valores padrão calibrados.

### 4.2. Entidades e Dataclasses
- **Entidade SQLAlchemy:** `RatingV2ConfigModel` em [`backend/src/rating/domain/entities.py`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/backend/src/rating/domain/entities.py).
- **Dataclass de Domínio:** `RatingV2Config` em [`backend/src/rating/domain/calculator_v2.py`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/backend/src/rating/domain/calculator_v2.py), contendo `DEFAULT_RATING_V2_CONFIG`.
- **Repositório de Rating:** Implementar `get_rating_v2_config(session) -> RatingV2Config` e `save_rating_v2_config(session, config) -> None` com fallback para `DEFAULT_RATING_V2_CONFIG`.
- **Repositório de Card Pool:** Implementar `save_rarity_config(session, difficulty: str, config: DraftRarityConfig) -> None` em `SqlAlchemyCardPoolRepo`.

---

## 5. Endpoints da API Administrativa (`backend/interfaces/api/routers/admin.py`)

Todos os endpoints são protegidos pela dependência `require_admin_token`:
- Header esperado: `X-Admin-Token` ou `Authorization: Bearer <token>`.
- Token configurável em variável de ambiente `ADMIN_TOKEN` (padrão em dev: `ff15-admin-dev`).
- Se ausente ou inválido: HTTP `401 Unauthorized`.

### 5.1. Endpoints de Balanceamento
1. `GET /admin/config/rarity`:
   - Retorna os pesos e a distribuição percentual calculada para `normal` e `challenger`.
2. `PUT /admin/config/rarity/{difficulty}`:
   - Recebe os 6 pesos (`weight_horrivel`, `weight_ruim`, `weight_mediano`, `weight_bom`, `weight_muito_bom`, `weight_lendario`) e atualiza a tabela `draft_rarity_configs`.
3. `GET /admin/config/rating`:
   - Retorna as constantes ativas do Rating V2 (`anchor_ovr`, `spread_scale`, multiplicadores por liga, `max_accolade_bonus`).
4. `PUT /admin/config/rating`:
   - Recebe os valores matemáticos atualizados e persiste na tabela `rating_v2_configs`.
5. `POST /admin/config/reset`:
   - Restaura as duas tabelas para os valores padrão calibrados de fábrica.

### 5.2. Endpoints Operacionais (Triggers de Recomputação)
1. `POST /admin/recompute/cards`:
   - Executa `recompute_card_overalls(db_session, version=2)` usando a configuração ativa do banco.
   - Retorna: `{"status": "success", "entity": "cards", "recomputed": 750, "duration_ms": 1350}`.
2. `POST /admin/recompute/ratings`:
   - Executa `recompute_ratings(db_session, version=2)`.
   - Retorna: `{"status": "success", "entity": "teams", "recomputed": 150, "duration_ms": 420}`.

---

## 6. Interface do Usuário: Shell Admin (`frontend/app/admin/page.tsx`)

### 6.1. Autenticação na Tela
- Ao abrir `/admin`, verifica se existe token no `localStorage` (`ff15_admin_token`).
- Se não houver, exibe o modal Hextech com input de senha e botão "Acessar Console".
- Ao submeter, valida o token fazendo uma chamada leve a `GET /admin/config/rarity`. Se `401`, exibe erro de credencial inválida; se sucesso, armazena no `localStorage` e desbloqueia o painel.
- Botão "Desconectar" no cabeçalho permite limpar o token armazenado.

### 6.2. Abas de Navegação Superior
- `⚖️ Balanceamento & Draft` (ativa)
- `👥 Jogadores & Times` (com badge de status "Em breve • Sub-projeto 2")
- `⚙️ Operações ETL & Seed` (com badge de status "Em breve • Sub-projeto 3")

### 6.3. Painel de Balanceamento (Aba Ativa)
- **Seletor de Dificuldade:** Alternância entre `Normal` e `Desafiante (Blind)`.
- **Cards dos 6 Tiers de Elo:**
  - Badges coloridas conforme a paleta oficial de elos do LoL.
  - Inputs numéricos com limites e validação.
  - Exibição da probabilidade percentual calculada ao vivo (`peso / soma_pesos * 100`).
- **Barra de Distribuição Visual da Mão:**
  - Gráfico horizontal segmentado proporcional com tooltip indicando a probabilidade de cada tier por rodada de draft.
- **Bloco de Constantes do Rating V2:**
  - Inputs com labels claras para Âncora, Escala e Multiplicadores (LCK, LPL, LEC, LCS, CBLOL).
- **Barra de Ações e Recomputação:**
  - Botão *"Salvar Alterações"* com feedback imediato de sucesso.
  - Botão *"Restaurar Padrões"* com modal de confirmação.
  - Botões de ação rápida *"Recomputar Cartas (750)"* e *"Recomputar Times (150)"* com spinner de loading e toast de sucesso.

---

## 7. Estratégia de Testes

1. **Testes de Backend:**
   - Teste de migration Alembic `0014_rating_v2_configs` em `backend/tests/test_migrations.py`.
   - Testes unitários do repositório de rating e persistência de raridade com fallback gracioso.
   - Testes de integração da API em `backend/tests/interfaces/test_admin_api.py`:
     - Validação de 401 sem token ou com token incorreto.
     - Leitura e atualização de raridades do draft.
     - Leitura e atualização de parâmetros do Rating V2.
     - Endpoint de reset restaurando os padrões.
     - Execução dos endpoints de recomputação de cartas e ratings.
2. **Testes de Frontend:**
   - Validação de tipagem TypeScript (`rtk npx tsc --noEmit`).
   - Validação de ESLint (`rtk npm run lint`).
   - Testes unitários para utilitários ou componentes com `node --test`.
   - Build do Next.js verificado com sucesso (`rtk npm run build`).
