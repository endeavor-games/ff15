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
A força da liga pondera a facilidade de gerar métricas superiores em nível doméstico com base no histórico competitivo internacional (MSI e Worlds). Para preservar o brilho de destaques regionais sem descalibrar o cenário global, aplicamos um multiplicador ancorado na mediana neutra (50 OVR):

$$OVR_{regional} = 50 + (OVR_{base} - 50) \times \gamma_{league}$$

A hierarquia é calibrada pelo histórico de dominância internacional:
1. **LCK (Coreia):** Isolada no topo (9 títulos mundiais — SKT/T1, Samsung/Gen.G, DWG, DRX; hegemonia absoluta).
2. **LPL (China):** Imediatamente abaixo, sem distanciamento excessivo (IG, FPX, EDG, múltiplos títulos de MSI com RNG e BLG).
3. **LEC (Europa):** Distanciamento moderado (finais mundiais de Fnatic e G2, campeã de MSI 2019, mas abaixo do duo asiático).
4. **LCS / LTA-N (América do Norte):** Distanciamento considerável da Europa (presença em playoffs internacionais, vices de MSI).
5. **CBLOL (Brasil):** Distanciamento ainda mais acentuado (região emergente/wildcard tradicional, presença em Play-Ins/fase de grupos).
6. **Demais Wildcards (LLA, PCS, VCS, LJL):** Nível de entrada internacional.

| Região / Liga | Tier Competitivo | Fator ($\gamma_{league}$) | Teto Base (95 OVR) | Com Título + MVP (+5.5) | Referência Histórica |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **LCK** (Coreia) | **Tier S (Isolado)** | **1.00** | **95.0** | **99 - 100** *(Desafiante Supremo)* | Faker, Chovy, Ruler, Canyon |
| **LPL** (China) | **Tier A+ (Próximo)** | **0.96** | **93.2** | **98 - 99** *(Desafiante de Elite)* | Rookie, TheShy, Knight, Uzi |
| **LEC** (Europa) | **Tier A (Distanciado)** | **0.88** | **89.6** | **95 - 96** *(Desafiante Consagrado)* | Caps, Perkz, Jankos, Rekkles |
| **LCS** (América do Norte) | **Tier B (Maior Distância)** | **0.78** | **85.1** | **90 - 91** *(Desafiante de Entrada)* | Bjergsen, Doublelift, CoreJJ |
| **CBLOL** (Brasil) | **Tier C (Distância Ampla)** | **0.72** | **82.4** | **87 - 88** *(Grão-Mestre de Topo)* | Tinowns, Robo, BrTT, Robo |
| **Outras (LLA, PCS, VCS)**| **Tier D (Wildcards)** | **0.68** | **80.6** | **85 - 86** *(Mestre / Grão-Mestre)* | Destaques de Play-Ins |

> [!NOTE]
> **Impacto no Draft e Mundial:**
> - Um titular dominante do CBLOL (base 95) parte de **82 OVR (Grão-Mestre)**. Ele só belisca **Desafiante (90-91)** se fizer uma temporada lendária irretocável somando **MVP do Split + MVP das Finais + 1st All-Pro + Título (+7.5 teto)** ($82.4 + 7.5 = 89.9 \approx 90$).
> - Na LCK e LPL, craques mundiais já operam nativamente entre 93 e 99.
> - Isso elimina a anomalia do v1 onde times do CBLOL sorteavam elencos com 96-98 de overall idênticos à T1 ou Gen.G.

### 3.3 Camada 3: Bônus de Premiações e Playoffs ($B_{awards}$)
Adiciona o peso da consagração competitiva da temporada (integração E3b):

| Categoria | Honraria | Bônus no OVR | Limite Máximo |
| :--- | :--- | :--- | :--- |
| **MVP** | Split MVP | **+3.0** | Apenas 1 por split |
| **MVP** | Finals MVP | **+2.0** | Apenas 1 por split |
| **All-Pro Team** | 1st All-Pro Team | **+2.0** | Não cumulativo com 2nd/3rd |
| **All-Pro Team** | 2nd All-Pro Team | **+1.2** | Não cumulativo |
| **All-Pro Team** | 3rd All-Pro Team | **+0.7** | Não cumulativo |
| **Revelação** | Rookie of the Split | **+1.0** | Cumulativo com All-Pro |
| **Playoffs** | Campeão do Split | **+2.5** | Para os 5 titulares |
| **Playoffs** | Vice-Campeão | **+1.5** | Para os 5 titulares |
| **Playoffs** | Semifinalista (Top 3-4) | **+0.8** | Para os 5 titulares |

$$B_{awards} = \min\left(7.5, \sum b_{awards}\right)$$
*(Trava anti-inflação: nenhum jogador pode acumular mais de +7.5 pontos de bônus direto).*

### 3.4 Camada 4: OVR Final e Distribuição dos 9 Elos
O overall final consolidado é:

$$OVR_{v2} = \text{clamp}\left(OVR_{regional} + B_{awards}, 0.0, 99.0\right)$$

#### Distribuição Alvo nos 9 Elos de League of Legends:
- **Desafiante (91-100):** ~1.5% do total de cartas. Exclusivo para MVPs da LCK/LPL, campeões de splits tier 1 e lendas regionais com temporadas perfeitas.
- **Grão-Mestre (81-90):** ~6.5%. Estrelas internacionais, 1st All-Pros das ligas maiores e campeões dominantes de ligas emergentes.
- **Mestre (71-80):** ~18%. Titulares consolidados de playoffs, All-Pros secundários e destaques estáveis.
- **Esmeralda (61-70):** ~26%. Titulares médios superiores e veteranos consistentes.
- **Platina (51-60):** ~25%. Titulares padrão de meio de tabela.
- **Ouro (41-50):** ~15%. Titulares de equipes de lanterna ou novatos em adaptação.
- **Prata / Bronze / Ferro (0-40):** ~8%. Reservas emergenciais, jogadores com baixíssimo número de partidas ou desempenho estatístico severamente abaixo da média.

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
