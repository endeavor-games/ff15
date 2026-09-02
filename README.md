# FF15

Simulador de elencos e temporadas de League of Legends. Monta times por
região/temporada a partir de dados reais (pro play + solo queue) e simula
partidas fase a fase (laning → objetivos → teamfight) — gerando não só o
placar, mas um narrative log de como a partida se desenrolou.

Projeto de portfólio individual, parte de um conjunto maior de simuladores
esportivos (junto de "13 a 0", equivalente para CS/Valorant, mantido como
projeto separado).

## Arquitetura

Backend em Python organizado por **bounded context (DDD)**, não por camada
técnica:

- **`roster`** — estrutura competitiva: jogadores, times, ligas, temporadas
- **`performance`** — estatísticas brutas/agregadas (perfil pro + solo queue) e ETL
- **`rating`** — cálculo de overall (z-score → CDF, com shrinkage para cohorts pequenos)
- **`simulation`** — motor de partida: score por fase, carry-over de estado, entrosamento (chemistry)

Cada contexto segue `domain/` → `application/` → `infrastructure/`. O
domínio não conhece SQLAlchemy nem FastAPI diretamente — os repositórios são
interfaces abstratas implementadas em `infrastructure/`.

```
backend/
├── src/{roster,performance,rating,simulation,shared_kernel}/
├── interfaces/api/       # routers FastAPI, um por bounded context
├── tests/                # testes de regressão da validação de design
└── schema/               # schema PostgreSQL

frontend/                 # Next.js + TypeScript + Tailwind
```

## Rodando o backend

```bash
cd backend
pip install -e ".[dev]"
pytest tests/ -v          # 9 testes de regressão da validação de design
uvicorn interfaces.api.main:app --reload
```

## Fontes de dados e atribuição

Este projeto consome (ou pretende consumir, conforme o ETL for implementado)
dados das seguintes fontes:

- **[Leaguepedia](https://lol.fandom.com)** (via Cargo API) — licenciado sob
  **CC BY-SA 3.0**. Atribuição obrigatória por artigo/tabela consumida.
- **[Riot Games API](https://developer.riotgames.com)** — uso sujeito à
  política **["Legal Jibber Jabber"](https://www.riotgames.com/en/legal)** da
  Riot Games. Este projeto **não é endossado nem patrocinado pela Riot
  Games**. Uso não-comercial, respeita rate limits oficiais.
- **[Oracle's Elixir](https://oracleselixir.com)** — dados fornecidos
  gratuitamente por Tim Sevenhuysen para uso de analistas, comentaristas e
  fãs. Crédito obrigatório a OraclesElixir.com.

League of Legends e Riot Games são marcas registradas da Riot Games, Inc.

## Status

Projeto em fase de design/prototipagem. A fórmula de overall, a agregação
por fase, o carry-over de estado e o sistema de entrosamento já foram
validados com dados sintéticos (ver `backend/tests/`) — o ETL de ingestão
real ainda não foi implementado.
