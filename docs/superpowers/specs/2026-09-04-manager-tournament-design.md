# Design Spec: Modo Manager — Torneio Mundial dos Campeões (M3)

**Data:** 2026-09-04  
**Status:** Aprovado  
**Contexto:** Bounded context `manager` integrado com `simulation` e `competition`  
**Épico:** Modo Manager (M1 overall por carta ✅ → M2 run + draft ✅ → **M3 torneio da run** → M4 polimentos)

---

## 1. Visão Geral e Objetivos

O jogador acabou de montar seu quinteto titular no Modo Manager através de um draft estratégico por rodadas no Summoner's Rift (`ROSTER_LOCKED`). O objetivo de **M3** é permitir que o jogador participe com seu time do **Mundial dos Campeões**:
1. Enfrentar **7 equipes de elite reais** do banco de dados (ex: T1, Gen.G, Bilibili Gaming, G2 Esports, Fnatic, LOUD, paiN Gaming).
2. Disputar uma **Fase de Grupos (MD1)** dividida em dois grupos (Grupo A e Grupo B com 4 times cada), rodada a rodada, acumulando vitórias e saldo.
3. Avançar para os **Playoffs (Mata-Mata)** com chaveamento completo:
   - **Quartas de Final (MD3)**
   - **Semifinais (MD3)**
   - **Grande Final (MD5)**
4. Visualizar o resultado de cada partida com narrativa detalhada e comemorar o título de Campeão Mundial ou ver o relatório da campanha ao ser eliminado.
5. Manter **100% de aleatoriedade pura** e zero referências técnicas a seeds na interface.

---

## 2. Regras e Formato da Competição

### 2.1 Equipes Participantes (8 Equipes)
- **1 Equipe do Jogador (Manager Team):**
  - Composta pelas 5 cartas do elenco final da run (`ManagerRunSlot`).
  - Roles: TOP, JUNGLE, MID, ADC, SUPPORT.
  - Overall por role obtido da tabela `player_season_overall`.
  - Entrosamento (Chemistry) calculado pelo `ChemistryCalculator` a partir das informações dos 5 jogadores (mesmo time, mesma região, mesma nacionalidade).
  - Nome de exibição: *"Seu Time"* (ou identificador customizado).
- **7 Equipes Reais Adversárias:**
  - Sorteadas a partir de `team_seasons` existentes de ligas Tier 1 (LCK, LPL, LEC, LCS, CBLOL) com 5 titulares cadastrados.
  - Ex: T1, Gen.G, G2 Esports, Fnatic, LOUD, paiN Gaming, FlyQuest.

### 2.2 Fase 1: Grupos (A e B — Turno Único MD1)
- 4 equipes por grupo. O time do jogador entra no **Grupo A**.
- **Grupo A:** Seu Time + 3 Adversários Reais.
- **Grupo B:** 4 Adversários Reais.
- **3 Rodadas:** Em cada rodada, ocorrem 2 confrontos no Grupo A e 2 confrontos no Grupo B (total de 12 partidas na fase).
- **Critérios de Classificação da Tabela:**
  1. Maior número de vitórias.
  2. Confronto direto (Head-to-head).
  3. Saldo de vitórias / diferença de pontuação.
  4. Sorteio criptográfico aleatório para desempate.
- **Seeding dos Playoffs:** Todos os 8 times se qualificam para as Quartas de Final cruzadas:
  - **QF1:** 1º Lugar Grupo A vs 4º Lugar Grupo B
  - **QF2:** 2º Lugar Grupo A vs 3º Lugar Grupo B
  - **QF3:** 1º Lugar Grupo B vs 4º Lugar Grupo A
  - **QF4:** 2º Lugar Grupo B vs 3º Lugar Grupo A

### 2.3 Fase 2: Playoffs (Mata-Mata Eliminatório)
- **Quartas de Final (MD3):** 4 séries melhor de 3.
- **Semifinais (MD3):** 
  - **SF1:** Vencedor QF1 vs Vencedor QF2
  - **SF2:** Vencedor QF3 vs Vencedor QF4
- **Grande Final (MD5):** 
  - **F:** Vencedor SF1 vs Vencedor SF2
- Se o time do jogador for derrotado em qualquer série, o torneio continua com as demais equipes até a decisão do campeão e a run é marcada com a colocação final do usuário.

---

## 3. Arquitetura e Modelagem de Dados

### 3.1 Ciclo de Vida de `ManagerRun`
O campo `manager_runs.status` ganha estados adicionais:
- `DRAFTING`: Escolhendo cartas (Rodadas 1 a 5).
- `ROSTER_LOCKED`: 5 cartas escolhidas, aguardando início do torneio.
- `TOURNAMENT_GROUPS`: Disputando a fase de grupos (Rodadas 1 a 3).
- `TOURNAMENT_PLAYOFFS`: Disputando o mata-mata (Quartas, Semis ou Final).
- `COMPLETED`: Torneio finalizado (campeão definido).
- `ABANDONED`: Run abandonada antes do fim.

### 3.2 Persistência do Torneio (`manager_run_tournaments`)
Nova tabela `manager_run_tournaments` vinculada 1:1 à `manager_runs`:
```sql
CREATE TABLE manager_run_tournaments (
    id SERIAL PRIMARY KEY,
    run_id INTEGER NOT NULL UNIQUE REFERENCES manager_runs(id) ON DELETE CASCADE,
    current_phase VARCHAR(32) NOT NULL, -- 'GROUPS', 'QUARTERS', 'SEMIS', 'FINALS', 'COMPLETED'
    current_round SMALLINT NOT NULL DEFAULT 1, -- Rodada 1..3 em grupos
    state_data JSONB NOT NULL, -- Estrutura com times, grupos, partidas simuladas, tabela e bracket
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### Estrutura do `state_data` (JSONB):
```json
{
  "teams": [
    { "id": 0, "name": "Seu Time", "is_user": true, "overall": 82.4, "chemistry": 0.03 },
    { "id": 101, "name": "T1", "is_user": false, "overall": 84.1, "team_season_id": 12, "chemistry": 0.05 }
  ],
  "groups": {
    "A": [0, 101, 102, 103],
    "B": [104, 105, 106, 107]
  },
  "group_standings": {
    "A": [
      { "team_id": 0, "wins": 2, "losses": 1, "points": 2, "rank": 1 }
    ],
    "B": [...]
  },
  "group_matches": [
    {
      "round": 1,
      "group": "A",
      "team_a_id": 0,
      "team_b_id": 101,
      "match_format": "BO1",
      "played": true,
      "winner_id": 0,
      "score_a": 1,
      "score_b": 0,
      "narrative_log": [...]
    }
  ],
  "playoff_bracket": {
    "quarters": [
      { "slot": "QF1", "team_a_id": 0, "team_b_id": 107, "fmt": "BO3", "played": false, "winner_id": null, "score_a": 0, "score_b": 0 }
    ],
    "semis": [...],
    "finals": [...]
  },
  "champion_team_id": null,
  "user_final_rank": null
}
```

---

## 4. Integração do Motor de Simulação (`MatchSimulator`)

O `MatchSimulator` atual simula partidas consumindo `TeamStrengthSource` e `ChemistryRosterSource`.
Para suportar o Time do Manager (que é composto por 5 cartas e não por um `TeamSeason` tradicional), criamos um adapter de força e entrosamento:
- `ManagerTeamStrengthAdapter`:
  - Se `team_id == 0` (User Team):
    - `role_overalls()` retorna os 5 overalls congelados das cartas em `manager_run_slots`.
    - `label()` retorna `"Seu Time"`.
  - Se `team_id > 0` (Adversário Real):
    - Delega para o `TeamStrengthSource` padrão do banco.
- `ManagerChemistryAdapter`:
  - Se `team_id == 0`: calcula o modificador via `ChemistryCalculator().team_modifier(players_info)`.
  - Se `team_id > 0`: delega para o `ChemistryRosterSource` padrão.

Isso garante que **a simulação da partida use exatamente o mesmo motor** matemático (fases de Laning, Objetivos, Teamfight, bola de neve com carry-over e log narrativo) validado e testado no projeto.

---

## 5. Endpoints da API FastAPI (`/runs/{run_id}/tournament`)

1. **`POST /runs/{run_id}/tournament/start`**
   - Valida se `run.status == "ROSTER_LOCKED"`.
   - Seleciona 7 times adversários reais com elencos válidos.
   - Monta grupos A e B e o cronograma de 3 rodadas.
   - Grava em `manager_run_tournaments` e atualiza `manager_runs.status = "TOURNAMENT_GROUPS"`.
   - Retorna o `TournamentView`.

2. **`POST /runs/{run_id}/tournament/play-round`**
   - Se estiver em `TOURNAMENT_GROUPS`:
     - Simula as partidas da rodada pendente (MD1).
     - Atualiza as classificações dos Grupos A e B.
     - Destaca a partida do usuário e retorna seus dados detalhados (`SimulatedMatch`).
     - Se completou a 3ª rodada: monta a chave de Quartas de Final e avança o status para `TOURNAMENT_PLAYOFFS`.
   - Se estiver em `TOURNAMENT_PLAYOFFS`:
     - Simula a fase atual (Quartas MD3, Semifinais MD3 ou Grande Final MD5).
     - Atualiza os classificados para a próxima fase.
     - Se a Grande Final foi jogada: define o campeão e avança para `COMPLETED`.
   - Retorna o `TournamentView` atualizado + `last_user_match`.

3. **`GET /runs/{run_id}/tournament`**
   - Retorna o estado atual do torneio para a run.

---

## 6. Frontend: Telas e Componentes

1. **`RosterLockedView.tsx`:**
   - Botão de ação principal: `[ Iniciar Mundial dos Campeões 🏆 ]`.
   - Dispara `POST /runs/{id}/tournament/start`.

2. **`TournamentDashboard.tsx` (`frontend/components/manager/tournament/`):**
   - Componente principal do torneio exibido em `manager/page.tsx` quando a run está em torneio.
   - Header com fase atual, nome do torneio e botão primário para simular a rodada atual.

3. **`GroupStageView.tsx`:**
   - Tabelas dos Grupos A e B com estilo League of Legends (ouro, pedra obsidiana, filigranas).
   - Linha do usuário em destaque luminoso dourado (`VOCÊ`).
   - Cards dos confrontos da rodada.

4. **`TournamentBracketView.tsx`:**
   - Chave de mata-mata de 3 colunas (Quartas de Final MD3 $\rightarrow$ Semifinais MD3 $\rightarrow$ Grande Final MD5).
   - Linhas conectoras e cards de confronto com placares da série.

5. **`MatchResultModal.tsx`:**
   - Modal com o resultado da partida do seu time:
     - Placar final (MD1, MD3 ou MD5).
     - Breakdown das 3 fases (Laning, Objetivos, Teamfight).
     - Feed narrativo da partida.
     - Botão para fechar e prosseguir na chave.

6. **`ChampionCelebration.tsx`:**
   - Efeitos de vitória, exibição da Taça do Mundial e resumo da temporada.

---

## 7. Estratégia de Testes e Validação

- **Testes Unitários de Domínio:**
  - Sorteio e distribuição dos 8 times em 2 grupos.
  - Critérios de classificação e ordenação de tabela.
  - Chaveamento cruzado correto dos playoffs (1ºA x 4ºB, etc.).
- **Testes de Integração e Repositório:**
  - Migração `0008_manager_tournament` aplicada com sucesso.
  - Persistência e restauração do estado em `manager_run_tournaments`.
- **Testes de API:**
  - Ciclo completo de endpoints: `/start` $\rightarrow$ `/play-round` (3 rodadas de grupo) $\rightarrow$ `/play-round` (Quartas, Semis, Final) $\rightarrow$ `COMPLETED`.
- **Validação Frontend:**
  - `npx tsc --noEmit` sem erros.
  - `npm run build` com sucesso.
