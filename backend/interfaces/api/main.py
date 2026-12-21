"""Entry point da API FastAPI. Cada bounded context expõe seu próprio router
em interfaces/api/ — o domínio (src/) não conhece FastAPI diretamente."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from interfaces.api.routers import admin, competition, manager, rating, roster, simulation
from src.shared_kernel.config import get_settings

app = FastAPI(
    title="FF15 API",
    description="Simulador de elencos e temporadas de League of Legends",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(roster.router)
app.include_router(competition.router)
app.include_router(rating.router)
app.include_router(simulation.router)
app.include_router(manager.router)
app.include_router(admin.router)

