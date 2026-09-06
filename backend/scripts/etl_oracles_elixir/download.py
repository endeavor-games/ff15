"""Utilitário de download de dados oficiais de partidas da Oracle's Elixir."""
from __future__ import annotations

from pathlib import Path
import urllib.request


OE_BASE_URL = "https://oracleselixir-downloadable-match-data.s3-us-west-2.amazonaws.com"


def get_target_csv_path(year: int, data_dir: Path) -> Path:
    """Retorna o caminho canônico local para o CSV do ano especificado."""
    return data_dir / f"{year}_LoL_esports_match_data_from_OraclesElixir.csv"


def get_download_url(year: int) -> str:
    """Retorna a URL pública da Oracle's Elixir para o CSV do ano especificado."""
    return f"{OE_BASE_URL}/{year}_LoL_esports_match_data_from_OraclesElixir.csv"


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
