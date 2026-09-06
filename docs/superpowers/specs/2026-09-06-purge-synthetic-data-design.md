# Purga de Dados Sintéticos & Ingestão 100% Real — Design Spec

**Data:** 2026-09-06  
**Status:** Aprovado  
**Contexto:** Backlog Item 5 (Limpeza da Base de Dados / Purga de Dados Sintéticos)

---

## 1. Visão Geral e Objetivos

O sistema do FF15 utilizava um gerador sintético (`backend/scripts/seed/generate.py`) que, embora preenchesse 50 times reais de 5 ligas (LCK, LEC, LPL, LTA-N/LCS, CBLOL), gerava jogadores e campeões fictícios (`f"{code}-{role}-{pid}"`, ex: `LEC-SUPPORT-123`, `LPL-MID-166`, e `Champion01`) sempre que as rotações de temporada esgotavam os free agents curados. Além disso, as métricas estatísticas dos jogadores eram aproximadas por distribuições gaussianas com ruído sintético.

O objetivo deste projeto é **eliminar 100% de qualquer dado ou entidade sintética** do banco de dados e do Modo Manager, migrando o sistema para operar exclusivamente sobre **dados reais extraídos das fontes oficiais do projeto**:
1. **Oracle's Elixir:** Estatísticas oficiais de partidas reais de 2023 e 2024 para as 5 ligas principais.
2. **Leaguepedia (Cargo API):** Metadados biográficos autênticos (país/bandeira, nome civil, data de nascimento, ano de estreia) e prêmios (MVP, All-Pro, colocações de playoff).
3. **Riot Games Data Dragon:** Catálogo oficial completo de todos os campeões do jogo e suas classes canônicas.
4. **Tolerância Zero a Sintéticos:** Extirpar todos os fallbacks com geração de nomes falsos e implementar validações estritas (`raise ValueError`) e testes automatizados de integridade.

---

## 2. Fontes de Dados e Mecanismos de Extração

### 2.1 Oracle's Elixir (Estatísticas e Partidas)
* **Arquivos:** `2023_LoL_esports_match_data_from_OraclesElixir.csv` e `2024_LoL_esports_match_data_from_OraclesElixir.csv`.
* **Destino local:** `backend/data/oracles_elixir/`.
* **Script de Extração/Download:** Utilitário automatizado para baixar e disponibilizar os CSVs públicos oficiais de partidas da Oracle's Elixir no diretório esperado.
* **Pipeline de Ingestão:** `backend/scripts/etl_oracles_elixir`:
  - Processa os dados linha a linha via `reader.py` (valida colunas obrigatórias, splits e patches).
  - Agrega via `aggregate.py` as métricas canônicas de jogador por split/ano (KDA, DPM, CSPM, VSPM, Gold Share, Damage Share, Champion Pool real).
  - Persiste via `loader.py` em `players`, `player_seasons`, `team_seasons`, `games`, `matches` e `player_champion_pool_pro`.

### 2.2 Riot Games Data Dragon (Campeões Oficiais)
* **Fonte:** Endpoint público da Riot Games (`https://ddragon.leagueoflegends.com/cdn/{latest_version}/data/en_US/champion.json`).
* **Ingestão:** Carrega todos os 168+ campeões canônicos com nome oficial, chave numérica, classe primária (`FIGHTER`, `MAGE`, `MARKSMAN`, `ASSASSIN`, `TANK`, `SUPPORT`) e ano oficial de lançamento.
* **Resultado:** Tabela `champions` 100% preenchida com o roster real do League of Legends, sem placeholders genéricos (`Champion01`, `Champion02`).

### 2.3 Leaguepedia Cargo API (Bio & Prêmios)
* **Pipeline de Bio (`scripts/etl_leaguepedia_bio`):**
  - Consulta a tabela Cargo `Players` para enriquecer cada jogador ingerido com `real_name`, `country` (código ISO-2 e bandeira), `birth_year`, `debut_year` e `home_region_id`.
* **Pipeline de Prêmios (`scripts/etl_leaguepedia_awards`):**
  - Consulta as tabelas Cargo `Tournaments` e `Awards` para registrar honrarias oficiais (MVPs, 1st/2nd/3rd All-Pro Team) e colocações reais de playoff.

---

## 3. Bloqueio Estrito Anti-Sintético no Seed

### 3.1 Refatoração do `generate.py`
1. **Extirpação do Fallback de Jogadores:**
   - O bloco que gerava handles no formato `f"{code}-{role.value}-{pid}"` e datas de nascimento aleatórias é permanentemente removido.
   - Caso um time ou rotação de temporada demande um jogador para uma função e não haja um pro-player real curado/extraído no catálogo, o gerador dispara imediatamente uma exceção:
     ```python
     raise ValueError(f"Falta pro-player real para preencher: liga={code}, rota={role.value}, ano={year}")
     ```
2. **Extirpação do Fallback de Campeões:**
   - O bloco `f"Champion{cid:02d}"` é removido. Todo campeão referenciado deve existir no catálogo oficial do Data Dragon.
3. **Extirpação do Fallback de Times:**
   - O bloco `f"{code} Team {t + 1}"` é removido. Todos os 50 times são exclusivamente as organizações reais das 5 ligas.

### 3.2 Catálogo Consolidado de Pro-Players Reais
* Expandir [`backend/scripts/seed/real_data.py`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/backend/scripts/seed/real_data.py) com os elencos titulares oficiais históricos de 2023, 2024 e 2025 para as 50 equipes, além de uma lista substancialmente ampliada de reservas e pro-players autênticos por rota e região, assegurando cobertura total sem risco de esgotamento durante transferências.

---

## 4. Testes Automatizados e Garantia Zero-Sintéticos

Criar a suíte de testes de integridade em [`backend/tests/scripts/test_seed_integrity.py`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/backend/tests/scripts/test_seed_integrity.py) com as seguintes asserções obrigatórias:
1. `test_zero_synthetic_players`: Varre todos os registros de `players` e asserta que nenhum handle contém o padrão regex `^[A-Z0-9_]+-(TOP|JUNGLE|MID|ADC|SUPPORT)-\d+$`.
2. `test_all_players_have_real_metadata`: Asserta que 100% dos jogadores possuem `country` preenchido (código válido), `birth_year` verídico (entre 1990 e 2008) e `debut_year` válido.
3. `test_zero_synthetic_champions`: Asserta que nenhum registro em `champions` possui o prefixo `Champion`.
4. `test_zero_synthetic_teams`: Asserta que nenhum time possui nome contendo `Team ` seguido de número genérico.
5. `test_card_overalls_and_nationalities`: Asserta que todas as cartas de jogador geradas possuem dados completos e bandeira renderizável (sem bandeira desconhecida `🌐` para jogadores oficiais).

---

## 5. Sequência de Execução do Pipeline

1. **Download dos dados da Oracle's Elixir e Data Dragon.**
2. **Execução do Ingestão de Campeões e Partidas Reais:**
   - Popula `champions` via catálogo completo.
   - Executa `python -m scripts.etl_oracles_elixir --league LCK --league LPL --league LEC --league LCS --league CBLOL --years 2023,2024`.
3. **Execução do Enriquecimento Leaguepedia:**
   - `python -m scripts.etl_leaguepedia_bio --all`.
   - `python -m scripts.etl_leaguepedia_awards --all`.
4. **Carregamento do Seed Limpo:**
   - `python -m scripts.seed`.
5. **Recomputação dos Overalls:**
   - `python -m scripts.recompute_card_overalls --version 2`.
   - `python -m scripts.recompute_ratings --version 2`.
6. **Verificação da Suíte de Testes:**
   - `rtk python -m pytest tests/scripts/test_seed_integrity.py`.
   - `rtk python -m pytest`.
