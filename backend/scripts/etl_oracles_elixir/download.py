"""Utilitário de download de dados oficiais de partidas da Oracle's Elixir."""
from __future__ import annotations

import urllib.request
from pathlib import Path

# A Oracle's Elixir publica os CSVs numa pasta do Google Drive, linkada em
# https://oracleselixir.com/tools/downloads. Ano novo: pegue o id do arquivo lá.
DRIVE_IDS = {
    2023: "1XXk2LO0CsNADBB1LRGOV5rUpyZdEZ8s2",
    2024: "1IjIEhLc9n8eLKeY-yh_YigKVWbhgGBsN",
    2025: "1v6LRphp2kYciU4SXp0PCjEMuev1bDejc",
}


def get_target_csv_path(year: int, data_dir: Path) -> Path:
    """Retorna o caminho canônico local para o CSV do ano especificado."""
    return data_dir / f"{year}_LoL_esports_match_data_from_OraclesElixir.csv"


def get_download_url(year: int) -> str:
    """Retorna a URL de download do CSV do ano especificado."""
    if year not in DRIVE_IDS:
        raise ValueError(
            f"Sem endereço para {year}: baixe à mão de https://oracleselixir.com/tools/downloads "
            "e coloque em backend/data/oracles_elixir/"
        )
    return f"https://drive.usercontent.google.com/download?id={DRIVE_IDS[year]}&export=download&confirm=t"


def download_csv(year: int, data_dir: Path, force: bool = False) -> Path:
    """Baixa o CSV do ano especificado se ainda não existir localmente."""
    target_path = get_target_csv_path(year, data_dir)
    if target_path.exists() and not force:
        return target_path

    target_path.parent.mkdir(parents=True, exist_ok=True)
    url = get_download_url(year)

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; FF15-Manager-ETL/1.0)"},
    )
    with urllib.request.urlopen(req) as resp, open(target_path, "wb") as out_file:
        chunk_size = 1024 * 1024
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            out_file.write(chunk)

    return target_path
