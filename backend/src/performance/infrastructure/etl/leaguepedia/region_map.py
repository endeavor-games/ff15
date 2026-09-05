"""Nacionalidade (Cargo Players.Country) -> código de região de origem.
Só produz os 7 códigos que já existem em `regions` (KR/CN/EU/NA/SA/AP/VN);
país fora do mapa -> None (o loader deixa home_region_id NULL e reporta).

Curado à mão (TD-E3a-1). Buckets seguem o mapa de liga do E1
(league_map.py): LLA/Mexico caem em SA; TR/EU-nordic em EU; PCS/LJL em AP."""
from __future__ import annotations

COUNTRY_TO_REGION: dict[str, str] = {
    "South Korea": "KR",
    "China": "CN",
    "Hong Kong": "CN",
    "Taiwan": "CN",
    "Macau": "CN",
    "Denmark": "EU",
    "Sweden": "EU",
    "Norway": "EU",
    "Finland": "EU",
    "Germany": "EU",
    "France": "EU",
    "Spain": "EU",
    "Portugal": "EU",
    "Italy": "EU",
    "Netherlands": "EU",
    "Belgium": "EU",
    "United Kingdom": "EU",
    "Poland": "EU",
    "Czech Republic": "EU",
    "Slovakia": "EU",
    "Slovenia": "EU",
    "Croatia": "EU",
    "Serbia": "EU",
    "Bulgaria": "EU",
    "Romania": "EU",
    "Greece": "EU",
    "Turkey": "EU",
    "Russia": "EU",
    "Ukraine": "EU",
    "United States": "NA",
    "Canada": "NA",
    "Brazil": "SA",
    "Argentina": "SA",
    "Chile": "SA",
    "Peru": "SA",
    "Uruguay": "SA",
    "Colombia": "SA",
    "Mexico": "SA",
    "Vietnam": "VN",
    "Japan": "AP",
    "Philippines": "AP",
    "Australia": "AP",
    "New Zealand": "AP",
    "Thailand": "AP",
    "Singapore": "AP",
    "Malaysia": "AP",
    "Indonesia": "AP",
}


def derive_region(country: str | None) -> str | None:
    if not country:
        return None
    return COUNTRY_TO_REGION.get(country.strip())
