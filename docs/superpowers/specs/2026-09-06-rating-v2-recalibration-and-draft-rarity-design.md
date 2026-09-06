# Rating V2 Recalibration, Elo Rarity Curve & Parameterized DB Config — Design Spec

## 1. Context & Motivation

No modo Manager, a dificuldade **Desafiante** impõe o **Draft às Cegas** (`overall: null`), exigindo que o jogador utilize seu conhecimento real do ecossistema de League of Legends para recrutar atletas. No entanto, na calibração anterior do Rating V2:
1. **Ligas Asiáticas (LCK e LPL):** A média geral da LCK era de apenas **70.7** (Mestre baixo), muito próxima da LCS/LTA-N (**69.4**) e LEC (**68.8**). Times de elite como Gen.G ficavam com OVR ~88-89, virtualmente empatados com europeus como G2 (87.4). Além disso, a âncora fixa em 65 fazia com que um jogador mediano da LCK tivesse a mesma nota 65 que um mediano do CBLOL.
2. **Distribuição de Raridade do Draft Antiga:** Todo jogador com OVR `< 70` caía no mesmo balde genérico com peso máximo (100.0). Como existem 257 cartas fracas no banco, cartas de Ferro, Bronze e Prata apareciam em excesso na mão, poluindo o draft.
3. **Falta de Parametrização em Banco:** Os pesos de raridade eram constantes estáticas em código Python, impedindo que futuras telas administrativas ou balanceamentos ao vivo alterem a distribuição sem novo deploy.

---

## 2. Core Architecture & Changes

### 2.1. Recalibração do Rating V2 (`calculator_v2.py`)
* **Âncora Base (`ANCHOR_OVR`):** elevada de `65.0` para `70.0`.
* **Escala de Amplitude (`SPREAD_SCALE`):** calibrada de `70.0` para `60.0`, mantendo o espectro em `[40.0, 100.0]`.
* **Multiplicadores Regionais (`LEAGUE_FACTORS`):**
  * `LCK`: `1.00 → 1.05` (Teto mantido em `99.0` — Desafiante absoluto).
  * `LPL`: `0.94 → 0.98` (Teto ajustado de `97.0 → 98.0`).
  * `LEC`: `0.76` (Teto mantido em `89.0` — blindagem estrita `< 90`).
  * `LCS / LTA-N`: `0.65` (Teto mantido em `84.0`).
  * `CBLOL`: `0.56` (Teto mantido em `79.0`).
  * `DEFAULT`: `0.48` (Teto `75.0`).
* **Moderação dos Bônus de Honrarias (`ACCOLADE_BONUSES`):**
  * `MAX_ACCOLADE_BONUS`: reduzido de `4.5` para `2.5`.
  * `SPLIT_MVP`: `2.0 → 1.2`
  * `FINALS_MVP`: `1.0 → 0.6`
  * `ALL_PRO_1`: `1.5 → 0.8`
  * `ALL_PRO_2`: `0.8 → 0.5`
  * `ALL_PRO_3`: `0.4 → 0.25`
  * `ROOKIE`: `0.8 → 0.4`
  * `CHAMPION`: `1.5 → 0.8`
  * `RUNNER_UP`: `0.8 → 0.5`
  * `SEMIFINALIST`: `0.4 → 0.25`

### 2.2. Curva de Probabilidade por 6 Tiers de Elo (`draft.py`)
A amostragem por cartas passa a distinguir expressamente os 6 tiers competitivos:

| Tier Competitivo | Faixa de Overall | Peso Normal | Peso Desafiante | Frequência por Mão (Normal) |
| :--- | :---: | :---: | :---: | :---: |
| **Horrível** (Ferro / Bronze / Prata) | `0 a 39.9` (`< 40.0`) | **2.0** | **3.0** | ~0.01 carta (0.1%) |
| **Ruim** (Ouro / Platina) | `40.0 a 59.9` | **8.0** | **12.0** | ~0.4 cartas (8.7%) |
| **Mediano** (Esmeralda) | `60.0 a 69.9` | **35.0** | **45.0** | ~0.7 cartas (13.6%) |
| **Bom** (Mestre) | `70.0 a 79.9` | **65.0** | **60.0** | ~2.0 cartas (40.4%) |
| **Muito Bom** (Grão-Mestre) | `80.0 a 89.9` | **45.0** | **28.0** | ~1.4 cartas (27.4%) |
| **Lendário** (Desafiante) | `90.0 a 100.0` (`>= 90.0`) | **25.0** | **14.0** | ~0.5 cartas (9.8%) |

### 2.3. Persistência Parametrizada no Banco de Dados
Criação da tabela `draft_rarity_configs` no PostgreSQL gerenciada pelo Alembic:

```sql
CREATE TABLE draft_rarity_configs (
    difficulty VARCHAR(32) PRIMARY KEY,
    weight_horrivel NUMERIC(6, 2) NOT NULL,
    weight_ruim NUMERIC(6, 2) NOT NULL,
    weight_mediano NUMERIC(6, 2) NOT NULL,
    weight_bom NUMERIC(6, 2) NOT NULL,
    weight_muito_bom NUMERIC(6, 2) NOT NULL,
    weight_lendario NUMERIC(6, 2) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

* **Repositório e Cache:** `SqlAlchemyCardPoolRepo` carrega a configuração da tabela por `difficulty`. Caso o banco esteja inacessível ou sem o registro, faz fallback gracioso para os dataclasses default em memória.
* **Pronto para Telas Admin:** Atualizações via SQL ou endpoints de administração (`PUT /admin/draft-configs/{difficulty}`) passam a ter efeito imediato nas próximas mãos de draft sem necessidade de rebuild ou restart do servidor.

---

## 3. Data Flow & Execution Sequence

```mermaid
sequenceDiagram
    participant Admin as Admin / API / CLI
    participant DB as PostgreSQL (draft_rarity_configs)
    participant Repo as CardPoolRepo
    participant Draft as DraftMachine
    participant Rating as RatingService (V2)

    Admin->>Rating: python -m scripts.recompute_card_overalls --version 2
    Rating->>Rating: OverallCalculatorV2 (Anchor 70, LCK 1.05, LPL 0.98, Max Awards 2.5)
    Rating->>DB: Upsert player_season_overall & team_season_overall

    Note over Repo,DB: Durante a execução de um Draft
    Repo->>DB: SELECT * FROM draft_rarity_configs WHERE difficulty = :difficulty
    DB-->>Repo: Row (weights horrivel..lendario)
    Repo->>Draft: draft_round_hand(..., rarity_config)
    Draft-->>Repo: 5 cartas sorteadas com a curva balanceada
```

---

## 4. Verification & Validation Plan

1. **Testes de Domínio:**
   - Testar `OverallCalculatorV2` com a âncora 70.0 e novos fatores regionais em `test_calculator_v2.py`.
   - Testar `DraftRarityConfig` com 6 faixas de elo e seleção ponderada em `test_draft.py`.
2. **Testes de Integração e Migração:**
   - Migração Alembic `0013_draft_rarity_configs.py` testada via `tests/test_migrations.py`.
   - Testar leitura da tabela `draft_rarity_configs` no `test_card_pool_repo.py`.
3. **Recomputação Real de Banco:**
   - Executar `python -m scripts.recompute_card_overalls --version 2`.
   - Executar `python -m scripts.recompute_ratings --version 2`.
   - Validar que a média da LCK subiu para ~75 e os times asiáticos lideram o ranking global (93-97 OVR).
4. **Regressão Global:**
   - Executar suite completa do backend (`rtk python -m pytest`).
   - Executar suite do frontend (`rtk npx tsc --noEmit` e `node --test`).
