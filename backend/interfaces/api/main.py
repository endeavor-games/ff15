"""Entry point da API FastAPI. Cada bounded context expõe seu próprio router
em interfaces/api/ — o domínio (src/) não conhece FastAPI diretamente."""
from fastapi import FastAPI

app = FastAPI(
    title="FF15 API",
    description="Simulador de elencos e temporadas de League of Legends",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

# TODO: incluir routers por bounded context conforme forem implementados
# app.include_router(roster_router.router, prefix="/roster", tags=["roster"])
# app.include_router(performance_router.router, prefix="/performance", tags=["performance"])
# app.include_router(rating_router.router, prefix="/rating", tags=["rating"])
# app.include_router(simulation_router.router, prefix="/simulation", tags=["simulation"])
