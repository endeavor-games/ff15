# Rating v2 Recalibration (Âncora 65 e Descompressão do Topo) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Recalibrar o algoritmo de Rating v2 para ancorar a performance média dos titulares em 65.0 e descomprimir a cauda superior de z-scores, permitindo que os melhores jogadores do mundo (LCK e LPL) atinjam naturalmente o tier Desafiante (91-100) enquanto os tetos regionais do ocidente são rigorosamente preservados.

**Architecture:** Modificação no domínio de rating (`OverallCalculatorV2`), normalizando o $Z_{weighted}$ pelo desvio efetivo $\sigma_{eff} = 0.65$, reancorando a conversão probabilística em 65.0 com dispersão 70.0, e ancorando a modulação por força de liga também em 65.0. Em seguida, recálculo de todas as cartas no banco via CLI.

**Tech Stack:** Python 3.14, SciPy (`scipy.stats.norm`), SQLAlchemy 2.0, PostgreSQL, Pytest.

---

### Task 1: Recalibrar `OverallCalculatorV2` no Domínio e Atualizar Testes Unitários

**Files:**
- Modify: `backend/src/rating/domain/calculator_v2.py`
- Modify: `backend/tests/rating/domain/test_calculator_v2.py`

- [ ] **Step 1: Atualizar testes em `test_calculator_v2.py` para a nova calibração**

Modificar `backend/tests/rating/domain/test_calculator_v2.py`:
```python
import pytest
from src.rating.domain.calculator_v2 import OverallCalculatorV2, ANCHOR_OVR
from src.rating.domain.value_objects import AccoladeType
from src.shared_kernel.value_objects import Role


def _perfect_metrics():
    return {
        "kda": 6.5,
        "cs_per_min": 10.5,
        "gold_share": 0.28,
        "kill_participation": 0.85,
        "damage_share": 0.35,
        "vision_score_per_min": 2.5,
        "consistency_score": 95.0,
    }


def _average_metrics():
    return {
        "kda": 3.2,
        "cs_per_min": 7.8,
        "gold_share": 0.21,
        "kill_participation": 0.62,
        "damage_share": 0.22,
        "vision_score_per_min": 1.1,
        "consistency_score": 70.0,
    }


def _cohort_metrics():
    return {
        "kda": [1.5, 2.5, 3.2, 4.0, 5.0],
        "cs_per_min": [6.0, 7.0, 7.8, 8.5, 9.5],
        "gold_share": [0.17, 0.19, 0.21, 0.23, 0.25],
        "kill_participation": [0.50, 0.55, 0.62, 0.70, 0.75],
        "damage_share": [0.16, 0.19, 0.22, 0.25, 0.28],
        "vision_score_per_min": [0.7, 0.9, 1.1, 1.3, 1.6],
        "consistency_score": [50.0, 60.0, 70.0, 80.0, 90.0],
    }


def test_average_player_gets_anchor_overall():
    calc = OverallCalculatorV2()
    res = calc.compute(Role.MID, _average_metrics(), _cohort_metrics(), region_code="LCK")
    assert abs(res.overall - ANCHOR_OVR) <= 3.0
    assert 62.0 <= res.overall <= 68.0


def test_elite_asian_pro_reaches_challenger():
    calc = OverallCalculatorV2()
    # Atuação dominante na LCK com título e MVP deve alcançar tier Desafiante (>= 91.0)
    res = calc.compute(
        Role.ADC,
        _perfect_metrics(),
        _cohort_metrics(),
        region_code="LCK",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION],
    )
    assert res.overall >= 91.0, f"Destaque da LCK deveria atingir Desafiante, obteve {res.overall}"


def test_regional_ceilings_strictly_enforced_against_90s():
    calc = OverallCalculatorV2()
    accolades_max = [
        AccoladeType.SPLIT_MVP,
        AccoladeType.FINALS_MVP,
        AccoladeType.ALL_PRO_1,
        AccoladeType.CHAMPION,
    ]

    # LEC não pode ultrapassar 89.0
    lec_res = calc.compute(
        Role.MID, _perfect_metrics(), _cohort_metrics(), region_code="LEC", accolades=accolades_max
    )
    assert lec_res.overall <= 89.0

    # LCS não pode ultrapassar 84.0
    lcs_res = calc.compute(
        Role.TOP, _perfect_metrics(), _cohort_metrics(), region_code="LCS", accolades=accolades_max
    )
    assert lcs_res.overall <= 84.0

    # CBLOL não pode ultrapassar 80.0
    cblol_res = calc.compute(
        Role.ADC, _perfect_metrics(), _cohort_metrics(), region_code="CBLOL", accolades=accolades_max
    )
    assert cblol_res.overall <= 80.0


def test_accolade_bonus_capped_at_4_5():
    calc = OverallCalculatorV2()
    accolades = [
        AccoladeType.SPLIT_MVP,   # 2.0
        AccoladeType.FINALS_MVP,  # 1.0
        AccoladeType.ALL_PRO_1,   # 1.5
        AccoladeType.CHAMPION,    # 1.5
    ]
    res = calc.compute(
        Role.MID, _average_metrics(), _cohort_metrics(), region_code="LCK", accolades=accolades
    )
    assert res.awards_bonus == 4.5
```

- [ ] **Step 2: Rodar o teste para verificar falha**

Run:
`rtk python -m pytest tests/rating/domain/test_calculator_v2.py`
(Working Directory: `backend`)
Expected: FAIL (`test_average_player_gets_anchor_overall` falha pois a âncora antiga é 50.0).

- [ ] **Step 3: Implementar a nova fórmula em `backend/src/rating/domain/calculator_v2.py`**

Modificar `backend/src/rating/domain/calculator_v2.py`:
```python
"""OverallCalculatorV2 — Cálculo do Rating v2 do FF15 com Âncora 65 e Descompressão do Topo."""
from __future__ import annotations

from dataclasses import dataclass, field
from scipy.stats import norm

from src.rating.domain.services import (
    METRICS,
    ROLE_WEIGHTS,
    OverallCalculator,
)
from src.rating.domain.value_objects import AccoladeType, OverallV2
from src.shared_kernel.value_objects import Role

ANCHOR_OVR: float = 65.0
Z_SCALE_STD: float = 0.65
SPREAD_SCALE: float = 70.0

LEAGUE_FACTORS: dict[str, float] = {
    "LCK": 1.00,
    "LPL": 0.94,
    "LEC": 0.76,
    "LCS": 0.65,
    "LTA-N": 0.65,
    "CBLOL": 0.56,
}

DEFAULT_LEAGUE_FACTOR: float = 0.48

REGIONAL_OVR_CEILINGS: dict[str, float] = {
    "LCK": 99.0,
    "LPL": 97.0,
    "LEC": 89.0,
    "LCS": 84.0,
    "LTA-N": 84.0,
    "CBLOL": 80.0,
}

DEFAULT_OVR_CEILING: float = 76.0

ACCOLADE_BONUSES: dict[AccoladeType, float] = {
    AccoladeType.SPLIT_MVP: 2.0,
    AccoladeType.FINALS_MVP: 1.0,
    AccoladeType.ALL_PRO_1: 1.5,
    AccoladeType.ALL_PRO_2: 0.8,
    AccoladeType.ALL_PRO_3: 0.4,
    AccoladeType.ROOKIE: 0.8,
    AccoladeType.CHAMPION: 1.5,
    AccoladeType.RUNNER_UP: 0.8,
    AccoladeType.SEMIFINALIST: 0.4,
}

MAX_ACCOLADE_BONUS: float = 4.5


@dataclass
class OverallCalculatorV2:
    base_calculator: OverallCalculator = field(default_factory=OverallCalculator)
    anchor_ovr: float = ANCHOR_OVR
    z_scale_std: float = Z_SCALE_STD
    spread_scale: float = SPREAD_SCALE
    default_league_factor: float = DEFAULT_LEAGUE_FACTOR
    default_ovr_ceiling: float = DEFAULT_OVR_CEILING

    def compute(
        self,
        role: Role,
        player_metrics: dict[str, float],
        cohort_metrics: dict[str, list[float]],
        region_code: str = "DEFAULT",
        accolades: list[AccoladeType] | None = None,
    ) -> OverallV2:
        """Calcula o Overall v2 descomprimindo z-scores, ancorando em 65 e modulando por liga."""
        weights = ROLE_WEIGHTS[role]
        weighted_z = 0.0
        for metric in METRICS:
            stats = self.base_calculator._shrunk_cohort_stats(
                metric, cohort_metrics.get(metric, [])
            )
            std = stats.std if stats.std > 0 else 1e-6
            z = (player_metrics[metric] - stats.mean) / std
            weighted_z += z * weights[metric]

        # 1. Descompressão do z-score composto
        z_comp = weighted_z / self.z_scale_std

        # 2. Base ancorada em 65.0
        prob = float(norm.cdf(z_comp))
        base_ovr = self.anchor_ovr + (prob - 0.5) * self.spread_scale

        # 3. Fator de força regional ancorado em 65.0
        reg = region_code.upper()
        factor = LEAGUE_FACTORS.get(reg, self.default_league_factor)
        ceiling = REGIONAL_OVR_CEILINGS.get(reg, self.default_ovr_ceiling)
        regional_ovr = self.anchor_ovr + (base_ovr - self.anchor_ovr) * factor

        # 4. Bônus de honrarias com trava anti-inflação
        raw_bonus = sum(ACCOLADE_BONUSES.get(acc, 0.0) for acc in (accolades or []))
        awards_bonus = min(MAX_ACCOLADE_BONUS, round(raw_bonus, 2))

        # 5. Clamp estrito [0.0, ceiling]
        final_ovr = min(ceiling, max(0.0, regional_ovr + awards_bonus))

        return OverallV2(
            overall=round(final_ovr, 1),
            base_overall=round(base_ovr, 1),
            regional_overall=round(regional_ovr, 1),
            awards_bonus=round(awards_bonus, 1),
            league_factor=factor,
        )
```

- [ ] **Step 4: Rodar os testes unitários**

Run:
`rtk python -m pytest tests/rating/domain/test_calculator_v2.py`
(Working Directory: `backend`)
Expected: PASS (todos os testes verdes).

- [ ] **Step 5: Commit**

Run:
`rtk git add backend/src/rating/domain/calculator_v2.py backend/tests/rating/domain/test_calculator_v2.py`
`rtk git commit -m "feat(rating): recalibrar overall v2 com ancora 65 e descompressao de z-scores"`

---

### Task 2: Recalcular Base de Dados em Massa e Validar a Nova Distribuição

**Files:**
- Run CLI: `backend/scripts/recompute_card_overalls/__main__.py`

- [ ] **Step 1: Rodar a suíte completa de testes do backend para garantir integridade**

Run:
`rtk python -m pytest`
(Working Directory: `backend`)
Expected: PASS (434/434 testes verdes).

- [ ] **Step 2: Executar recálculo CLI das cartas com a nova calibração**

Run:
`$env:PYTHONPATH="."; rtk python -m scripts.recompute_card_overalls --version 2`
(Working Directory: `backend`)
Expected: `recomputed (v2): 750`.

- [ ] **Step 3: Inspecionar e confirmar a nova distribuição dos 9 elos**

Executar `check_v2_dist.py` e verificar que:
- Há jogadores da LCK e LPL na faixa **Desafiante (91-100)**.
- O topo da LEC fica entre 85 e 89 (Grão-Mestre).
- O topo do CBLOL fica entre 76 e 80 (Mestre).
- Nenhuma carta de LEC, LCS ou CBLOL ultrapassa 90.0.

- [ ] **Step 4: Commit de qualquer artefato ou script de migração/teste atualizado se houver**

Run:
`rtk git status`
Se houver alterações pendentes, commitá-las.
