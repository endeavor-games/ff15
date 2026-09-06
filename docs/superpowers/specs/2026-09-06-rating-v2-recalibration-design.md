# Especificação Técnica — Recalibração do Rating v2 (Âncora 65 e Descompressão do Topo)

**Data:** 2026-09-06  
**Status:** Aprovado  
**Contexto:** Calibração da régua e dispersão do algoritmo Rating v2 para acomodar jogadores de nível Desafiante (91-100) na elite asiática (LCK e LPL), preservando o teto estrito regional para as demais ligas.

---

## 1. Motivação e Diagnóstico

Na versão inicial do **Rating v2**, a base intra-cohort $OVR_{base}$ utilizava a CDF normal direta $\Phi(Z_{weighted}) \times 100$ ancorada no ponto neutro de **50.0**:
1. **Compressão da Cauda Superior:** O z-score ponderado $Z_{weighted} = \sum w_i Z_i$ de 7 métricas possui desvio padrão de $\sigma \approx 0.65$ (devido à média ponderada de variáveis correlacionadas). Por isso, mesmo atuações lendárias raramente ultrapassavam $Z = +1.3$, gerando um $OVR_{base}$ máximo de apenas **~88.5**.
2. **Ausência de Desafiantes (0 Challengers):** Como a fórmula de modulação regional também orbitava o ponto neutro 50.0, o jogador número 1 do mundo (Gumayusi / T1) atingiu **88.5** (Grão-Mestre), e nenhum pro-player conseguiu alcançar a faixa **Desafiante (91-100)**.
3. **Média Visualmente Subestimada:** Titulares profissionais regulares das principais ligas do mundo ficavam entre 51 e 56, passando a sensação de jogadores de ranque baixo (Bronze/Prata).

---

## 2. Especificação Matemática da Recalibração

### 2.1 Descompressão do Z-Score Composto
Para que o z-score composto volte a ter amplitude padrão unitária ($\sigma = 1.0$), normalizamos pelo desvio padrão efetivo da combinação linear:

$$Z_{comp} = \frac{Z_{weighted}}{\sigma_{eff}} \quad (\sigma_{eff} = 0.65)$$

Com isso, desempenhos dominantes em múltiplos fundamentos atingem $Z_{comp} \in [+2.0, +2.8]$, acessando os percentis 97.5% a 99.5% da distribuição.

### 2.2 Reancoragem da Base nos 65 Pontos
Convertemos a probabilidade normal acumulada $\Phi(Z_{comp})$ para uma escala centrada em **65.0** com dispersão ajustada para ocupar a régua de 0 a 100:

$$OVR_{base} = 65.0 + (\Phi(Z_{comp}) - 0.5) \times 70.0$$

* **Jogador Mediano ($Z=0$, percentil 50%):** Recebe **65.0** *(Esmeralda sólido)*.
* **Jogador de Elite ($Z=+2.33$, percentil 99%):** $65.0 + (0.49 \times 70.0) = \mathbf{99.3}$.
* **Jogador Fraco ($Z=-2.33$, percentil 1%):** $65.0 - (0.49 \times 70.0) = \mathbf{30.7}$.

### 2.3 Modulação por Força de Liga Ancorada em 65.0
A ponderação pelo tier competitivo da liga agora opera sobre a nova âncora de 65.0:

$$OVR_{regional} = 65.0 + (OVR_{base} - 65.0) \times \gamma_{league}$$

| Região / Liga | Tier Competitivo | Fator ($\gamma_{league}$) | Teto Teórico Regional | Elos Acessíveis |
| :--- | :--- | :--- | :--- | :--- |
| **LCK** (Coreia) | **Tier S (Hegemonia Isolada)** | **1.00** | **99.0** | **Desafiante** (Exclusivo Ásia) |
| **LPL** (China) | **Tier A+ (Vice-Topo Mundial)** | **0.94** | **97.0** | **Desafiante** (Exclusivo Ásia) |
| **LEC** (Europa) | **Tier A (Distanciada)** | **0.76** | **89.0** *(Teto estrito < 90)* | **Grão-Mestre / Mestre** |
| **LCS** (América do Norte) | **Tier B (Maior Distância)** | **0.65** | **84.0** *(Teto estrito < 85)* | **Grão-Mestre / Mestre** |
| **CBLOL** (Brasil) | **Tier C (Distância Ampla)** | **0.56** | **80.0** *(Teto estrito < 81)* | **Mestre / Esmeralda** |
| **Outras / Wildcards** | **Tier D (Entrada Internacional)**| **0.48** | **76.0** *(Teto estrito < 77)* | **Mestre / Esmeralda** |

### 2.4 Bônus de Honrarias & Blindagem de Teto
Mantemos a tabela de honrarias com limite máximo estrito:

$$B_{awards} = \min(4.5, \sum b_{awards})$$

O overall final é garantido no intervalo $[0.0, \text{Ceiling}_{reg}]$:

$$OVR_{v2} = \min\left(\text{Ceiling}_{reg}, \; \max\left(0.0, \; OVR_{regional} + B_{awards}\right)\right)$$

---

## 3. Distribuição Alvo nos 9 Elos Pós-Recalibração

* **Desafiante (91-100):** ~1.5% a 2.5% do total de cartas. **100% exclusivo para a elite da LCK e LPL**.
* **Grão-Mestre (81-90):** ~12% a 18%. Astros da LEC (Caps, Elyoya), picos históricos da LCS (Bwipo, Inspired) e titulares consolidados da LCK/LPL.
* **Mestre (71-80):** ~25% a 30%. Campeões e MVPs do CBLOL (Robo, Tinowns, TitaN), titulares regulares da Europa e América do Norte.
* **Esmeralda (61-70):** ~30% a 35%. Titulares médios do CBLOL, meio de tabela de ligas ocidentais.
* **Platina / Ouro / Prata / Bronze / Ferro (< 60):** ~15% a 20%. Reservas, atuações inconsistentes ou campanhas lanternas.

---

## 4. Plano de Implementação

1. **Domínio:** Modificar [`backend/src/rating/domain/calculator_v2.py`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/backend/src/rating/domain/calculator_v2.py) para incorporar `ANCHOR_OVR = 65.0`, `Z_SCALE_STD = 0.65`, escala ampliada $(\Phi - 0.5) \times 70.0$, e modulação regional ancorada em 65.0.
2. **Testes Unitários:** Atualizar testes em [`backend/tests/rating/domain/test_calculator_v2.py`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/backend/tests/rating/domain/test_calculator_v2.py) assegurando que:
   - Jogadores de topo da LCK/LPL atingem $\ge 91.0$ (Desafiante).
   - Jogadores da LEC/LCS/CBLOL respeitam rigorosamente seus tetos (<90, <85, <81).
3. **Recálculo em Massa:** Executar `python -m scripts.recompute_card_overalls --version 2` e verificar a nova distribuição no banco de dados local.
