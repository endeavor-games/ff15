# Design Specification — Team Overall v2 & Sorteio Ponderado no Draft

**Data:** 2026-09-06  
**Status:** Aprovado  
**Contexto:** Modo Manager, Rating Service e Simulação de Torneios  

---

## 1. Objetivos

1. **Eliminar a discrepância regional nos times:** Atualizar o cálculo de overall dos times (`RatingService`, `team_season_overall` e `SqlAlchemyTeamStrengthSource`) para utilizar as notas **Rating v2** (âncora 65, descompressão e modulação regional LCK/LPL > LEC > LCS > CBLOL), corrigindo o bug em que times do CBLOL (ex: LOUD 81.4) superavam times asiáticos de elite (ex: T1 77.4) por estarem usando o algoritmo v1 puramente intra-liga.
2. **Implementar Média Ponderada por Protagonismo:** Substituir a média aritmética simples (20% por player) por uma ponderação onde os dois maiores destaques do time possuem peso de 25% cada e os outros três titulares possuem peso de ~16.7% cada, valorizando carregadores e superestrelas sem anular o elenco de apoio.
3. **Dificultar o Roll de Cartas 79+ de Forma Parametrizável:** Substituir o sorteio 100% uniforme de cartas no draft por uma amostragem probabilística ponderada baseada na raridade do Overall, calibrada para que cartas 79–89 (Grão-Mestre) apareçam em ~15–20% das mãos e cartas 90+ (Desafiante) em ~2–4%, com configuração flexível e parametrizável via `DraftRarityConfig`.

---

## 2. Arquitetura e Modelagem

### 2.1 Média Ponderada por Protagonismo (`TeamOverall`)

Em `backend/src/rating/domain/value_objects.py`:

Quando um time possui 5 titulares com notas ordenadas decrescentes $v_1 \ge v_2 \ge v_3 \ge v_4 \ge v_5$:
$$\text{OVR}_{\text{time}} = 0.25 \cdot v_1 + 0.25 \cdot v_2 + \frac{0.50}{3} \cdot (v_3 + v_4 + v_5)$$

**Propriedades:**
- $\sum w_i = 0.25 + 0.25 + 3 \times 0.1667 = 1.00$.
- Se todos os titulares tiverem a mesma nota $X$, a nota do time é exatamente $X$.
- Se um time tiver 2 estrelas mundiais (ex: 95 e 92) e 3 titulares medianos (ex: 65, 65, 65):
  - Na média simples: $(95 + 92 + 65 + 65 + 65) / 5 = \mathbf{76.4}$.
  - Na média ponderada: $95 \times 0.25 + 92 \times 0.25 + 195 \times (0.5/3) = 23.75 + 23.0 + 32.5 = \mathbf{79.25} \to \mathbf{79.3}$.
  - O impacto positivo das estrelas é reconhecido sem mascarar a fraqueza dos demais.
- Caso o time tenha menos de 5 notas (ex: mocks em testes unitários legados), recua com segurança para média aritmética simples.

### 2.2 Migração do `RatingService` para Rating v2

Em `backend/src/rating/application/rating_service.py`:
- `RatingService.compute(team_season_id: int)`:
  - Identifica os 5 titulares via `select_starters(...)`.
  - Resolve a região e season do time via `_directory.resolve(team_season_id)`.
  - Para cada titular, obtém seu overall v2:
    - Se a carta já estiver computada em `CardOverallCacheRepo` (`player_season_overall`), consome diretamente o cache para consistência absoluta entre cartas do Manager e notas do time.
    - Se não estiver em cache, computa via `OverallCalculatorV2` com `region_code` e `accolades`.
  - Agrega os 5 role overalls via `TeamOverall.from_role_overalls(...)`.
- Em `tournament_service.py`:
  - Utilizar a mesma ponderação de protagonismo para o time do usuário e para os 7 adversários sorteados.
- `team_season_overall` é atualizado via script CLI `scripts.recompute_ratings`.

### 2.3 Sorteio Ponderado por Raridade no Draft (`DraftRarityConfig`)

Em `backend/src/manager/domain/draft.py`:

```python
@dataclass(frozen=True)
class DraftRarityConfig:
    weight_below_70: float = 100.0   # Ferro a Esmeralda (< 70)
    weight_70_to_78: float = 40.0    # Mestre (70 a 78)
    weight_79_to_89: float = 6.5     # Grão-Mestre (79 a 89) -> ~15-20% por mão de 5
    weight_90_plus: float = 1.0      # Desafiante (90+) -> ~2-4% por mão de 5
```

**Mecanismo de Sorteio em `_one_hand` e `draft_pack`:**
Para um conjunto de candidatos disponíveis:
1. Para cada carta candidata $c_i$, calcula $w_i = \text{weight}(c_i.\text{overall})$.
2. Normaliza o vetor de probabilidades: $p_i = w_i / \sum_{j} w_j$.
3. Executa `rng.choice(len(candidates), p=probabilities)`.
4. O processo é 100% determinístico a partir do `seed`.

---

## 3. Impacto e Compatibilidade

1. **Torneio do Manager:** Os adversários sorteados no Mundial agora refletirão a força real da sua liga (times da LCK/LPL fortes e temíveis, times de ligas menores acessíveis).
2. **Draft do Manager:** A sensação de progressão do jogo melhora drasticamente. O jogador começará montando seu time com bases sólidas (60–75) e comemorará efusivamente quando conseguir rolar um Grão-Mestre (80–89) ou um Desafiante lendário (90+).
3. **Simulador Rápido e Ligas Oficiais:** Usam `SqlAlchemyTeamStrengthSource`, beneficiando-se imediatamente do alinhamento v2.

---

## 4. Estratégia de Testes

1. **Unitários de `TeamOverall`:**
   - Testar que 5 notas idênticas geram a mesma nota.
   - Testar a ponderação 25/25/16.7/16.7/16.7 com valores conhecidos.
   - Testar fallback gracioso para < 5 roles.
2. **Unitários e Integração de `RatingService`:**
   - Testar que time da LCK com titulares de elite atinge nota $\ge 90.0$.
   - Testar que time do CBLOL fica abaixo de $80.0$.
   - Testar que a hierarquia LCK > LPL > LEC > LCS > CBLOL é rigorosamente respeitada.
3. **Unitários de `draft.py`:**
   - Testar que `draft_round_hand` com a configuração padrão produz cartas 79+ e 90+ com a frequência calibrada (amostragem em 500 mãos).
   - Testar que a parametrização permite alterar os pesos.
   - Testar determinismo com `seed`.
