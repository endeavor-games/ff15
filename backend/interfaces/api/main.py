"""Entry point da API FastAPI. Cada bounded context expõe seu próprio router
em interfaces/api/ — o domínio (src/) não conhece FastAPI diretamente."""
from fastapi import FastAPI

from interfaces.api.routers import competition, manager, rating, roster, simulation

app = FastAPI(
    title="FF15 API",
    description="Simulador de elencos e temporadas de League of Legends",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(roster.router)
app.include_router(competition.router)
app.include_router(rating.router)
app.include_router(simulation.router)
app.include_router(manager.router)
