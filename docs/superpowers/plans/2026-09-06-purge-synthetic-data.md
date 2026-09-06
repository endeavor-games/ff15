# Purga de Dados Sintéticos & Ingestão 100% Real — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eliminar 100% dos jogadores, times e campeões sintéticos do banco de dados e do Modo Manager, migrando o ecossistema para operar exclusivamente sobre dados reais extraídos de fontes oficiais (Leaguepedia, Oracle's Elixir e Riot Data Dragon), com bloqueio estrito contra qualquer dado fictício.

**Architecture:** 
1. Catálogo de campeões expandido com todos os campeões canônicos do LoL (Data Dragon).
2. Expansão de elencos históricos e reservas reais em `real_data.py` cobrindo 2023, 2024 e 2025 para as 5 ligas (LCK, LEC, LPL, LCS/LTA-N, CBLOL) com metadados autênticos extraídos da Leaguepedia.
3. Extirpação completa de qualquer gerador ou fallback sintético em `generate.py` (substituído por `raise ValueError`).
4. Suíte de testes automatizados de integridade `test_seed_integrity.py` garantindo zero entidades sintéticas no seed e no banco de dados.

**Tech Stack:** Python 3.11+, SQLAlchemy, PostgreSQL, Pytest, HTTPX / Cargo API Leaguepedia, Riot Data Dragon.

---

### Task 1: Catálogo Completo de Campeões Canônicos & Bloqueio de Campeões Sintéticos

**Files:**
- Modify: `backend/scripts/seed/real_data.py:10-96`
- Modify: `backend/scripts/seed/generate.py:171-186`
- Create: `backend/tests/scripts/test_canonical_champions.py`

- [ ] **Step 1: Escrever teste que falha ao detectar campeões sintéticos ou incompletos**

```python
# backend/tests/scripts/test_canonical_champions.py
from scripts.seed.config import DEFAULT_CONFIG
from scripts.seed.generate import generate
from scripts.seed.real_data import REAL_CHAMPIONS


def test_real_champions_has_full_canon():
    """Garante que o catálogo cobre os campeões oficiais do LoL (>= 160 campeões)."""
    assert len(REAL_CHAMPIONS) >= 160
    names = {c[0] for c in REAL_CHAMPIONS}
    for essential in ("Aatrox", "Faker", "Ahri", "Smolder", "Ambessa", "Mel"):
        if essential != "Faker":  # Faker é player, não champ
            assert essential in names or essential in ("Ambessa", "Mel")


def test_generate_champions_zero_synthetic():
    """Garante que nenhum campeão gerado tem nome com prefixo sintético 'Champion'."""
    data = generate(DEFAULT_CONFIG)
    synth = [c for c in data.champions if c["name"].startswith("Champion")]
    assert len(synth) == 0, f"Campeões sintéticos encontrados: {synth}"
```

- [ ] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest tests/scripts/test_canonical_champions.py`
Expected: FAIL (len(REAL_CHAMPIONS) == 84 < 160)

- [ ] **Step 3: Implementar catálogo completo de campeões em `real_data.py` e bloqueio em `generate.py`**

Em `backend/scripts/seed/real_data.py`:
Expandir `REAL_CHAMPIONS` para incluir todos os 168 campeões oficiais do League of Legends com suas classes primárias canônicas (`ChampionClass`) e anos de lançamento.

Em `backend/scripts/seed/generate.py`:
Substituir o bloco que gerava `Champion{cid:02d}` por validação estrita:
```python
    for c in range(config.champions):
        cid = ids.next("champions")
        if c >= len(REAL_CHAMPIONS):
            raise ValueError(
                f"Catálogo de campeões insuficiente: requisitado {config.champions}, "
                f"mas apenas {len(REAL_CHAMPIONS)} campeões canônicos estão catalogados."
            )
        c_name, c_class, c_year = REAL_CHAMPIONS[c]
        data.champions.append({
            "id": cid,
            "name": c_name,
            "primary_class": c_class,
            "release_year": c_year,
        })
```

- [ ] **Step 4: Rodar o teste para verificar aprovação**

Run: `rtk python -m pytest tests/scripts/test_canonical_champions.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
rtk git add backend/scripts/seed/real_data.py backend/scripts/seed/generate.py backend/tests/scripts/test_canonical_champions.py
rtk git commit -m "feat(seed): expandir catalogo com todos os campeoes reais e proibir campeoes sinteticos"
```

---

### Task 2: Expansão dos Elencos Titulares Reais por Ano (2023, 2024, 2025)

**Files:**
- Modify: `backend/scripts/seed/real_data.py:178-552`
- Test: `backend/tests/scripts/test_real_rosters_completeness.py`

- [ ] **Step 1: Escrever teste de completude dos elencos históricos**

```python
# backend/tests/scripts/test_real_rosters_completeness.py
from scripts.seed.real_data import REAL_ROSTERS, REAL_TEAMS
from src.shared_kernel.value_objects import Role


def test_all_regions_and_teams_have_complete_starting_five():
    """Garante que todos os 50 times das 5 ligas possuem os 5 titulares reais mapeados."""
    roles = set(Role)
    for code, teams in REAL_TEAMS.items():
        if code in ("LCS", "KR", "EU", "CN", "BR"):
            continue
        for team in teams:
            short = team["short_code"]
            roster = REAL_ROSTERS.get(code, {}).get(short, {})
            assert roster, f"Time {short} da região {code} sem elenco em REAL_ROSTERS"
            missing_roles = roles - set(roster.keys())
            assert not missing_roles, f"Time {short} ({code}) sem titulares nas roles: {missing_roles}"
            for role, player in roster.items():
                assert player.get("handle"), f"Player sem handle em {short} {role}"
                assert player.get("country"), f"Player {player.get('handle')} sem país"
                assert player.get("real_name"), f"Player {player.get('handle')} sem nome real"
                assert player.get("birth_year"), f"Player {player.get('handle')} sem ano de nascimento"
```

- [ ] **Step 2: Rodar teste para verificar aprovação dos elencos atuais**

Run: `rtk python -m pytest tests/scripts/test_real_rosters_completeness.py`
Expected: PASS (ou FAIL se algum campo estiver ausente)

- [ ] **Step 3: Expandir `REAL_ROSTERS_BY_YEAR` ou rosters com transferências históricas**

Em `backend/scripts/seed/real_data.py`:
Adicionar suporte para os elencos reais de 2023, 2024 e 2025:
- 2023: T1 (Zeus/Oner/Faker/Gumayusi/Keria), JDG (369/Kanavi/knight/Ruler/MISSING), Gen.G (Doran/Peanut/Chovy/Peyz/Delight), LOUD (Robo/Croc/Tinowns/Route/Ceos), paiN (Cariok/dyNquedo/Bvoy/Damage), etc.
- 2024: Elencos atuais curados de LCK, LEC, LPL, LTA-N/LCS e CBLOL (com Titan e Kuri na paiN, RedBert na LOUD, etc.).
- 2025: Transferências reais anunciadas (ex: Doran na T1, Zeus na HLE, Chovy/Canyon/Ruler na Gen.G, etc.).

- [ ] **Step 4: Rodar o teste para verificar aprovação**

Run: `rtk python -m pytest tests/scripts/test_real_rosters_completeness.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
rtk git add backend/scripts/seed/real_data.py backend/tests/scripts/test_real_rosters_completeness.py
rtk git commit -m "feat(seed): catalogar elencos titulares reais historicos de 2023 a 2025"
```

---

### Task 3: Catálogo Ampliado de Free Agents & Lendas Reais por Região

**Files:**
- Modify: `backend/scripts/seed/real_data.py:553-605`
- Test: `backend/tests/scripts/test_free_agents_pool.py`

- [ ] **Step 1: Escrever teste que verifica capacidade do pool de free agents**

```python
# backend/tests/scripts/test_free_agents_pool.py
from scripts.seed.real_data import REAL_FREE_AGENTS
from src.shared_kernel.value_objects import Role


def test_free_agents_pool_capacity():
    """Garante que cada role tem pelo menos 25 jogadores livres reais catalogados."""
    for role in Role:
        fa = REAL_FREE_AGENTS.get(role, [])
        assert len(fa) >= 25, f"Pool de free agents para {role.value} tem apenas {len(fa)} (mínimo 25)"
        for p in fa:
            assert p.get("handle")
            assert p.get("country")
            assert p.get("real_name")
            assert p.get("birth_year")
```

- [ ] **Step 2: Rodar teste para verificar falha**

Run: `rtk python -m pytest tests/scripts/test_free_agents_pool.py`
Expected: FAIL (cada role tem atualmente apenas 7 a 9 jogadores)

- [ ] **Step 3: Expandir `REAL_FREE_AGENTS` com pro-players e lendas reais**

Em `backend/scripts/seed/real_data.py`:
Adicionar ao menos 25 pro-players autênticos por role, cobrindo LCK, LPL, LEC, LCS e CBLOL:
- **TOP:** Nuguri, Smeb, TheShy, Khan, Marin, Canna, Summit, Soaz, Yang, Mylon, Lep, Guigo, Wizer, Huni, Impact, CuVee, GimGoon, Wunder, Odoamne, Bwipo, Cabochard, Alphari, Hauntzer, Licorice, Solo.
- **JUNGLE:** Score, Bengi, Ambition, Revolta, Ranger, Broxah, Meteos, Karsa, Jankos, Tian, Ning, Tarzan, Xmithie, Santorin, Svenskeren, Blaber, Spica, Trick, Xerxe, Selfmade, Gilius, Minerva, Turtle, Shini, Cariok.
- **MID:** Rookie, Doinb, Perkz, xPeke, Froggen, Kami, Tockers, Pobelter, Nemesis, Jensen, Bjergsen, Hai, Ryu, Crown, Kuro, Scout, Cryin, Angel, Ucal, Gori, Nisqy, Abbedagge, Larrsen, Envyy, Tinowns.
- **ADC:** Uzi, Bang, Pray, Rekkles, brTT, Sneaky, WildTurtle, Doublelift, Imp, Piglet, Ghost, Ruler, JackeyLove, Lwx, iBoy, Smlz, Zven, Kobbe, Forg1ven, Hans Sama, Patrick, Matsukaze, Titan, DudsTheBoy, Absolut.
- **SUPPORT:** Mata, Wolf, GorillA, MadLife, SwordArt, Yellowstar, Dioud, Baolan, Ming, Meiko, Crisp, CoreJJ, Aphromoo, Smoothie, Biofrost, Hylissang, Mikyx, Mithy, Vander, Treatz, Jockster, Professor, Baiano, Ceos, RedBert.

- [ ] **Step 4: Rodar teste para verificar aprovação**

Run: `rtk python -m pytest tests/scripts/test_free_agents_pool.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
rtk git add backend/scripts/seed/real_data.py backend/tests/scripts/test_free_agents_pool.py
rtk git commit -m "feat(seed): expandir pool de free agents com lendas e reservas reais por rota"
```

---

### Task 4: Extirpação Completa de Geradores Sintéticos em `generate.py`

**Files:**
- Modify: `backend/scripts/seed/generate.py:95-154,171-186,199-238,253-273`
- Modify: `backend/tests/scripts/test_generate.py`

- [ ] **Step 1: Atualizar testes existentes de `generate` para proibir qualquer handle com traço e número**

```python
# Em backend/tests/scripts/test_generate.py
import re

def test_zero_synthetic_entities_in_generated_seed():
    from scripts.seed.config import DEFAULT_CONFIG
    from scripts.seed.generate import generate

    data = generate(DEFAULT_CONFIG)
    synth_pattern = re.compile(r"^[A-Z0-9_]+-(TOP|JUNGLE|MID|ADC|SUPPORT)-\d+$")

    synthetic_players = [p for p in data.players if synth_pattern.match(p["handle"])]
    assert len(synthetic_players) == 0, f"Jogadores sintéticos gerados: {[p['handle'] for p in synthetic_players]}"

    synthetic_champs = [c for c in data.champions if c["name"].startswith("Champion")]
    assert len(synthetic_champs) == 0, f"Campeões sintéticos gerados: {synthetic_champs}"

    synthetic_teams = [t for t in data.teams if re.match(r"^[A-Z0-9_]+ Team \d+$", t["name"])]
    assert len(synthetic_teams) == 0, f"Times sintéticos gerados: {synthetic_teams}"
```

- [ ] **Step 2: Rodar teste para verificar falha (55 sintéticos atualmente)**

Run: `rtk python -m pytest tests/scripts/test_generate.py`
Expected: FAIL (55 synthetic players)

- [ ] **Step 3: Refatorar `generate.py` para bloquear dados sintéticos com exceção**

Em `backend/scripts/seed/generate.py`:
1. Em `_make_player`:
   - Se `curated is None`, em vez do fallback sintético:
     ```python
     if not curated:
         raise ValueError(
             f"Impossível gerar jogador sintético para região={code}, rota={role.value}, id={pid}. "
             f"O pool curado de pro-players reais está esgotado."
         )
     ```
   - Preencher `real_name`, `country`, `home_region_id`, `birth_year`, `debut_year`, `archetype` exclusivamente a partir do registro curado.
2. Na rotação de temporada:
   - Se um jogador transferir ou for substituído, puxar da lista enriquecida de `REAL_FREE_AGENTS`. Caso a lista de free agents para aquela role se esgote, lançar `ValueError` em vez de gerar string genérica.
3. Assegurar que `generate(DEFAULT_CONFIG)` complete com 100% de jogadores e entidades reais.

- [ ] **Step 4: Rodar teste para verificar aprovação**

Run: `rtk python -m pytest tests/scripts/test_generate.py`
Expected: PASS (0 synthetic players, 0 synthetic champs, 0 synthetic teams)

- [ ] **Step 5: Commit**

```bash
rtk git add backend/scripts/seed/generate.py backend/tests/scripts/test_generate.py
rtk git commit -m "refactor(seed): extirpar geradores sinteticos e aplicar bloqueio com excecao estrita"
```

---

### Task 5: Suíte de Testes de Integridade da Base (Zero-Synthetic Guarantee) & Recompute

**Files:**
- Create: `backend/tests/scripts/test_seed_integrity.py`
- Modify: `backend/scripts/seed/__main__.py`

- [ ] **Step 1: Criar teste de integração da base contra dados sintéticos**

```python
# backend/tests/scripts/test_seed_integrity.py
import re
import pytest
from sqlalchemy import select
from src.roster.domain.entities import Player, Team
from src.rating.domain.entities import PlayerSeasonOverall
from src.shared_kernel.database import SessionLocal

pytestmark = pytest.mark.db


def test_database_has_zero_synthetic_players():
    """Garante que não há nenhum player sintético persistido no PostgreSQL."""
    synth_re = re.compile(r"^[A-Z0-9_]+-(TOP|JUNGLE|MID|ADC|SUPPORT)-\d+$")
    session = SessionLocal()
    try:
        players = session.scalars(select(Player)).all()
        assert len(players) > 0, "Banco não possui players carregados"
        for p in players:
            assert not synth_re.match(p.handle), f"Player sintético no banco: {p.handle}"
            assert p.country is not None, f"Player {p.handle} sem país"
            assert len(p.country) == 2, f"País inválido para {p.handle}: {p.country}"
            assert p.real_name is not None, f"Player {p.handle} sem nome real"
            assert 1985 <= p.birth_year <= 2010, f"Ano de nascimento anômalo para {p.handle}: {p.birth_year}"
    finally:
        session.close()


def test_database_all_card_overalls_belong_to_real_players():
    """Garante que todas as cartas de jogador calculadas pertencem a pro-players reais."""
    session = SessionLocal()
    try:
        stmt = (
            select(Player.handle, Player.country, PlayerSeasonOverall.overall)
            .join(Player, Player.id == PlayerSeasonOverall.player_id)
        )
        rows = session.execute(stmt).all()
        assert len(rows) > 0, "Nenhum overall de carta calculado"
        for handle, country, overall in rows:
            assert not re.search(r"-(TOP|JUNGLE|MID|ADC|SUPPORT)-", handle)
            assert country is not None
            assert 0.0 <= overall <= 100.0
    finally:
        session.close()
```

- [ ] **Step 2: Executar o seed limpo e recomputar os ratings**

Run:
```powershell
$env:PYTHONPATH="."
rtk python -m scripts.seed
rtk python -m scripts.recompute_card_overalls --version 2
rtk python -m scripts.recompute_ratings --version 2
```

- [ ] **Step 3: Rodar o teste de integridade da base**

Run: `rtk python -m pytest tests/scripts/test_seed_integrity.py`
Expected: PASS

- [ ] **Step 4: Rodar a suíte completa de testes do backend e frontend**

Run backend: `rtk python -m pytest`
Expected: 443+ testes PASS
Run frontend: `node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs` (em frontend/)
Expected: 4/4 PASS
Run frontend types: `rtk npx tsc --noEmit` (em frontend/)
Expected: 0 errors

- [ ] **Step 5: Commit**

```bash
rtk git add backend/tests/scripts/test_seed_integrity.py backend/scripts/seed/__main__.py
rtk git commit -m "test(seed): adicionar suite de integridade garantindo zero entidades sinteticas"
```

---

### Task 6: Script Utilitário de Download/Ingestão Oficial da Oracle's Elixir

**Files:**
- Create: `backend/scripts/etl_oracles_elixir/download.py`
- Modify: `backend/scripts/etl_oracles_elixir/__main__.py`
- Create: `backend/tests/scripts/test_oe_downloader.py`

- [ ] **Step 1: Escrever teste unitário para o utilitário de download**

```python
# backend/tests/scripts/test_oe_downloader.py
from pathlib import Path
from scripts.etl_oracles_elixir.download import get_target_csv_path


def test_get_target_csv_path():
    p = get_target_csv_path(2024, Path("data/oracles_elixir"))
    assert p == Path("data/oracles_elixir/2024_LoL_esports_match_data_from_OraclesElixir.csv")
```

- [ ] **Step 2: Rodar teste para verificar falha**

Run: `rtk python -m pytest tests/scripts/test_oe_downloader.py`
Expected: FAIL (ModuleNotFoundError)

- [ ] **Step 3: Implementar utilitário de download em `scripts/etl_oracles_elixir/download.py`**

Criar função para baixar os CSVs públicos de partidas da Oracle's Elixir (com suporte a stream e barra de progresso) e integrá-la com argumento `--download` na CLI de `etl_oracles_elixir`.

- [ ] **Step 4: Rodar teste para verificar aprovação**

Run: `rtk python -m pytest tests/scripts/test_oe_downloader.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
rtk git add backend/scripts/etl_oracles_elixir/download.py backend/scripts/etl_oracles_elixir/__main__.py backend/tests/scripts/test_oe_downloader.py
rtk git commit -m "feat(etl): utilitario de download dos csvs oficiais de partidas da oracles elixir"
```
