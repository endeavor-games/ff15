"""Override manual do match player -> página Leaguepedia. Chave é
str(player_id) OU handle (case-insensitive); valor é a OverviewPage exata.
Cobre colisões de nome e jogadores que o PlayerRedirects não resolve
(TD-E3a-2). Editado à mão a partir do relatório `unmatched` da CLI."""
from __future__ import annotations

import json
from pathlib import Path

_DEFAULT_PATH = Path(__file__).with_name("overrides.json")


def load_overrides(path: Path | None = None) -> dict[str, str]:
    target = path or _DEFAULT_PATH
    if not target.exists():
        return {}
    raw: dict[str, str] = json.loads(target.read_text(encoding="utf-8"))
    return {str(k).strip().lower(): v for k, v in raw.items()}
