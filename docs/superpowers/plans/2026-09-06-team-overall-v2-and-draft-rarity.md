# Plano de Implementação — Team Overall v2 & Sorteio Ponderado no Draft

**Data:** 2026-09-06  
**Spec:** [`docs/superpowers/specs/2026-09-06-team-overall-v2-and-draft-rarity-design.md`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/docs/superpowers/specs/2026-09-06-team-overall-v2-and-draft-rarity-design.md)  
**Status:** Pronto para Execução  

---

## Task 1: Média Ponderada por Protagonismo em `TeamOverall`

**Arquivos:**
- Modificar: `backend/src/rating/domain/value_objects.py`
- Modificar: `backend/tests/rating/domain/test_team_overall.py`

### Passos:
1. Escrever testes em `test_team_overall.py` cobrindo:
   - 5 roles com notas ordenadas decrescentes [95, 92, 65, 65, 65] -> 79.3.
   - 5 notas idênticas -> mesma nota.
   - Menos de 5 roles (ex: 3 roles) -> fallback para média simples.
2. Atualizar `TeamOverall.from_role_overalls` em `value_objects.py`:
   - Ordenar `vals = sorted((o.value for o in role_overalls.values()), reverse=True)`.
   - Se `len(vals) == 5`: aplicar $0.25 \times v_1 + 0.25 \times v_2 + \frac{0.5}{3} \times (v_3 + v_4 + v_5)$.
   - Caso contrário: média simples.
3. Rodar `rtk python -m pytest tests/rating/domain/test_team_overall.py`.
4. Commitar: `feat(rating): media ponderada por protagonismo para overall de time`.

---

## Task 2: Migração do `RatingService` para Rating v2

**Arquivos:**
- Modificar: `backend/src/rating/application/rating_service.py`
- Modificar: `backend/tests/rating/application/test_rating_service.py`
- Modificar: `backend/src/manager/application/tournament_service.py`

### Passos:
1. Em `rating_service.py`:
   - Atualizar `RatingService` para suportar `version=2` (default 2) ou usar `OverallCalculatorV2` com `region_code` e `accolades`.
   - Obter os overalls v2 dos titulares diretamente de `CardOverallCacheRepo` (`player_season_overall`) quando disponíveis, ou computar via `OverallCalculatorV2`.
2. Em `tournament_service.py`:
   - Garantir que tanto o time do usuário quanto os times adversários calculem a nota do time usando a fórmula ponderada de `TeamOverall`.
3. Rodar testes de `rating_service`: `rtk python -m pytest tests/rating/application/test_rating_service.py`.
4. Commitar: `feat(rating): alinhar overall dos times com rating v2 e honrarias regionais`.

---

## Task 3: Sorteio Ponderado por Raridade no Draft

**Arquivos:**
- Modificar: `backend/src/manager/domain/draft.py`
- Modificar: `backend/tests/manager/domain/test_draft.py`
- Modificar: `backend/src/manager/application/run_service.py`

### Passos:
1. Em `draft.py`:
   - Criar dataclass `DraftRarityConfig`:
     - `weight_below_70: float = 100.0`
     - `weight_70_to_78: float = 40.0`
     - `weight_79_to_89: float = 6.5`
     - `weight_90_plus: float = 1.0`
   - Função pura `card_rarity_weight(ovr: float, config: DraftRarityConfig) -> float`.
   - Atualizar `_one_hand` e `draft_pack` para sortear candidatos usando vetor de probabilidades normalizado `p=weights/total_weight`.
   - Aceitar `rarity_config: DraftRarityConfig | None = None`.
2. Em `test_draft.py`:
   - Testar que a distribuição de 500 mãos com a nova raridade reduz cartas 79+ para ~15-20% e 90+ para ~2-4%.
   - Testar determinismo estrito com `seed`.
   - Testar parametrização customizada de pesos.
3. Rodar testes: `rtk python -m pytest tests/manager/domain/test_draft.py`.
4. Commitar: `feat(manager): sorteio ponderado de cartas por raridade de overall no draft`.

---

## Task 4: Recálculo dos Times e Verificação Completa

**Arquivos:**
- Script CLI: `backend/scripts/recompute_ratings/__main__.py`
- Validação: script de inspeção de times

### Passos:
1. Executar `$env:PYTHONPATH="."; rtk python -m scripts.recompute_ratings`.
2. Verificar no banco que os times da LCK/LPL dominam o topo mundial (90+) e que times do CBLOL ficam no tier Mestre/Esmeralda (< 80).
3. Executar toda a suíte de testes do backend: `rtk python -m pytest`.
4. Executar testes e linter do frontend: `npm test` e `rtk npx tsc --noEmit`.
5. Commitar quaisquer ajustes residuais.
