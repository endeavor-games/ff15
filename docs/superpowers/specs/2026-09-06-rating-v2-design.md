# Especificação Técnica — Rating v2 (Ponderação por Liga, Premiações e Calibração dos 9 Elos)

**Data:** 2026-09-06  
**Status:** Proposto / Em Planejamento  
**Contexto:** Evolução do algoritmo de Overall individual de jogadores e equipes para o FF15 (Fantasy Manager & Simulador de Partidas).

---

## 1. Motivação e Diagnóstico do Rating v1

### 1.1 Limitações do Rating v1
No **Rating v1**, o overall é calculado puramente por z-scores intra-cohort (mesma role, split e região), suavizados com shrinkage Bayesiano em relação a uma baseline global e convertidos pela CDF da normal:

$$\text{OVR}_{v1} = \Phi\left(\sum_{m} w_{role, m} \cdot z_m\right) \times 100$$

Isso introduz 3 problemas críticos:
1. **Distorção de Paridade Regional (CBLOL vs LCK):** O #1 mid laner do CBLOL (com KDA e Dmg Share inflados regionalmente) obtém ~95-97 OVR no v1, equiparando-se a Chovy ou Faker na LCK. Em torneios internacionais pós-draft, o time brasileiro compete em pé de igualdade artificial com a elite mundial.
2. **Ausência de Prestígio e Conquistas Competitivas:** Um jogador que lidera estatísticas em um time de 8º lugar ganha o mesmo overall que o campeão do split e MVP que atuou sob máxima pressão em playoffs.
3. **Descompasso com a Nova Identidade Visual dos 9 Elos:** O design do LoL Client exige que **Desafiante (91-100)** e **Grão-Mestre (81-90)** sejam raros, épicos e cobiçados, enquanto no v1 havia cartas Challenger infladas em todas as ligas.

---

## 2. Pilares do Rating v2

O **Rating v2** calcula a pontuação final através de uma função composta em 4 camadas:

```
[Métricas Base (Z-Score)] 
          │
          ▼
[Fator de Força da Liga (League Tier Factor)]
          │
          ▼
[Bônus de Premiações & Playoffs (Awards & Placement)]
          │
          ▼
[Harmonização e Encaixe nos 9 Elos (0-100)]
```

---

## 3. Especificação Matemática

### 3.1 Camada 1: Performance Base Intra-Cohort ($OVR_{base}$)
Mantém a consistência estatística por role com as métricas z-score e shrinkage de cohort:
- Top: CS/min (0.25), KDA (0.20), Dmg Share (0.20), Gold Share (0.15), KP (0.10), VSPM (0.05), Consistency (0.05).
- Jungle: KP (0.30), KDA (0.20), VSPM (0.15), Dmg Share (0.15), Gold Share (0.10), CS/min (0.05), Consistency (0.05).
- Mid: Dmg Share (0.25), KDA (0.20), CS/min (0.20), KP (0.15), Gold Share (0.15), Consistency (0.05).
- ADC: CS/min (0.30), KDA (0.20), Gold Share (0.20), Dmg Share (0.15), KP (0.10), Consistency (0.05).
- Support: VSPM (0.35), KP (0.25), KDA (0.15), Consistency (0.15), Dmg Share (0.05), Gold Share (0.05).

$$Z_{weighted} = \sum_{m} w_{role, m} \cdot \frac{x_m - \mu_{eff, m}}{\sigma_{eff, m}}$$
$$OVR_{base} = \Phi(Z_{weighted}) \times 100$$

### 3.2 Camada 2: Fator de Força da Liga ($\gamma_{league}$)
A força da liga pondera a facilidade de gerar métricas superiores em nível doméstico com base no histórico competitivo internacional (MSI e Worlds). Para garantir que a casa dos **90+ (Desafiante)** seja um privilégio quase absoluto da elite asiática (LCK e LPL), os fatores das ligas ocidentais e periféricas foram ajustados para que **nenhum jogador da LEC para baixo consiga atingir a casa dos 90**:

$$OVR_{regional} = 50 + (OVR_{base} - 50) \times \gamma_{league}$$

A hierarquia é calibrada pelo histórico de dominância internacional:
1. **LCK (Coreia):** Hegemonia mundial absoluta e isolada no topo (9 títulos mundiais — T1, Gen.G/Samsung, DWG, DRX).
2. **LPL (China):** Imediatamente abaixo da LCK, sem distanciamento excessivo (3 títulos mundiais + hegemonia em MSIs com RNG/BLG).
3. **LEC (Europa):** Degrau claro de distanciamento abaixo da Ásia. Teto histórico calibrado estritamente abaixo de 90.
4. **LCS / LTA-N (América do Norte):** Degrau ainda mais acentuado abaixo da Europa.
5. **CBLOL (Brasil):** Região emergente/wildcard tradicional, com destaques operando na faixa de Mestre e teto na casa dos 70/80.
6. **Demais Wildcards (LLA, PCS, VCS, LJL):** Nível de entrada internacional.

| Região / Liga | Tier Competitivo | Fator ($\gamma_{league}$) | Teto Base (95 OVR) | Com Título + MVP (+3.5) | Teto Máximo Absoluto (+4.5) | Elos Acessíveis |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **LCK** (Coreia) | **Tier S (Isolado no Topo)** | **1.00** | **95.0** | **98 - 99** *(Desafiante)* | **99 - 100** *(Desafiante Supremo)* | **Desafiante** (Exclusivo Ásia) |
| **LPL** (China) | **Tier A+ (Próximo)** | **0.94** | **92.3** | **95 - 96** *(Desafiante)* | **96 - 97** *(Desafiante de Elite)* | **Desafiante** (Exclusivo Ásia) |
| **LEC** (Europa) | **Tier A (Distanciado)** | **0.76** | **84.2** | **87 - 88** *(Grão-Mestre)* | **88.7 $\approx$ 89** *(Grão-Mestre)* | **Grão-Mestre / Mestre** *(Teto < 90)* |
| **LCS** (América do Norte) | **Tier B (Maior Distância)** | **0.65** | **79.2** | **82 - 83** *(Grão-Mestre)* | **83.7 $\approx$ 84** *(Grão-Mestre)* | **Grão-Mestre / Mestre** *(Teto < 85)* |
| **CBLOL** (Brasil) | **Tier C (Distância Ampla)** | **0.56** | **75.2** | **78 - 79** *(Mestre Sólido)* | **79.7 $\approx$ 80** *(Grão-Mestre Entrada)* | **Mestre / Esmeralda** *(Teto < 81)* |
| **Outras (LLA, PCS, VCS)**| **Tier D (Wildcards)** | **0.48** | **71.6** | **75 - 76** *(Mestre Entrada)* | **76.1 $\approx$ 76** *(Mestre Entrada)* | **Mestre / Esmeralda** *(Teto < 77)* |

> [!IMPORTANT]
> **Blindagem da Casa dos 90 (Exclusividade Asiática):**
> - **A casa dos 90 (Desafiante) torna-se 100% exclusiva para LCK e LPL.**
> - Na **LEC**, mesmo uma campanha lendária histórica (ex: Caps 2019 acumulando todos os prêmios possíveis) atinge no máximo **88-89 (Grão-Mestre)**.
> - Na **LCS**, o teto histórico de lendas como Bjergsen e Doublelift fica em **83-84**.
> - No **CBLOL**, craques históricos como Tinowns, Robo e BrTT no auge operam entre **78 e 80 (Mestre consolidado / Grão-Mestre de entrada)**.

### 3.3 Camada 3: Bônus de Premiações e Playoffs ($B_{awards}$)
Adiciona o peso da consagração competitiva da temporada com valores compactos e rigorosos para evitar qualquer inflação:

| Categoria | Honraria | Bônus no OVR | Limite Máximo |
| :--- | :--- | :--- | :--- |
| **MVP** | Split MVP | **+2.0** | Apenas 1 por split |
| **MVP** | Finals MVP | **+1.0** | Apenas 1 por split |
| **All-Pro Team** | 1st All-Pro Team | **+1.5** | Não cumulativo com 2nd/3rd |
| **All-Pro Team** | 2nd All-Pro Team | **+0.8** | Não cumulativo |
| **All-Pro Team** | 3rd All-Pro Team | **+0.4** | Não cumulativo |
| **Revelação** | Rookie of the Split | **+0.8** | Cumulativo com All-Pro |
| **Playoffs** | Campeão do Split | **+1.5** | Para os 5 titulares |
| **Playoffs** | Vice-Campeão | **+0.8** | Para os 5 titulares |
| **Playoffs** | Semifinalista (Top 3-4) | **+0.4** | Para os 5 titulares |

$$B_{awards} = \min\left(4.5, \sum b_{awards}\right)$$
*(Trava anti-inflação rígida: nenhum jogador pode acumular mais de +4.5 pontos de bônus).*

### 3.4 Camada 4: OVR Final e Distribuição dos 9 Elos
O overall final consolidado é:

$$OVR_{v2} = \text{clamp}\left(OVR_{regional} + B_{awards}, 0.0, 99.0\right)$$

#### Distribuição Alvo nos 9 Elos de League of Legends:
- **Desafiante (91-100):** ~1.0% do total de cartas. **Exclusivo para a elite asiática (LCK e LPL)** com campanhas de título e MVPs mundiais.
- **Grão-Mestre (81-90):** ~5.5%. Estrelas e campeões da LEC, campeões de pico da LCS e titulares regulares de topo da LCK/LPL.
- **Mestre (71-80):** ~18%. Campeões e MVPs do CBLOL, titulares de playoffs da LEC/LCS e elenco intermediário da Ásia.
- **Esmeralda (61-70):** ~28%. Titulares regulares médios do CBLOL e LCS, meio de tabela europeu.
- **Platina (51-60):** ~25%. Jogadores de rotação e equipes da parte de baixo da tabela em ligas ocidentais.
- **Ouro (41-50):** ~15%. Jogadores com métricas abaixo da média ou equipes lanternas.
- **Prata / Bronze / Ferro (0-40):** ~7.5%. Reservas emergenciais com amostragem reduzida ou atuações muito fracas.

---

## 4. Arquitetura de Dados & Compatibilidade

### 4.1 Extensão do Schema sem Breaking Changes
1. **Tabela `player_season_overall`:**
   - Adicionar coluna `rating_version: int = 1` (default 1 para manter backward-compatibility total).
   - Adicionar coluna `awards_bonus: float = 0.0`.
   - Adicionar coluna `league_factor: float = 1.0`.
2. **Entidade de Premiações (Roster / Performance Context):**
   - Criação da tabela `player_season_accolades`:
     - `id: int`
     - `player_season_id: int (FK)`
     - `accolade_type: Enum(SPLIT_MVP, FINALS_MVP, ALL_PRO_1, ALL_PRO_2, ALL_PRO_3, ROOKIE)`
     - `playoff_placement: int (1 = Campeão, 2 = Vice, 3/4 = Semi)`
3. **Compatibilidade no Frontend:**
   - O frontend já consome `overall: number` entre 0 e 100 via `Card` e `CardOut`.
   - Não requer alterações drásticas de serialização, apenas exibirá os novos ratings recalibrados e o visual dos elos já implementado.

---

## 5. Roteiro de Implementação Sugerido

1. **Fase 1: Módulo de Cálculo V2 (`src/rating/domain/calculator_v2.py`):**
   - Implementação da fórmula de ponderação por liga e acréscimo de premiações.
   - Suíte de testes unitários com casos reais (ex: Faker 2016 Worlds, Chovy 2024, Tinowns 2023, BrTT 2015).
2. **Fase 2: Schema de Premiações & Migration Alembic:**
   - Migration `0004_rating_v2_and_accolades`.
   - Repositório de premiações e fixtures de seed enriquecidos.
3. **Fase 3: Script de Recálculo CLI:**
   - `python -m scripts.recompute_card_overalls --version 2`
   - Relatório comparativo de distribuição v1 vs v2 (histograma de elos).
4. **Fase 4: Exibição de Conquistas na Carta (UI):**
   - Badges sutis de MVP e All-Pro no `PlayerCard` (modal de detalhes ou tooltip).
