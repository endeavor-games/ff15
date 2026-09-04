from __future__ import annotations

from pathlib import Path

import pytest

from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.reader import (
    OESchemaError,
    read,
)
from src.shared_kernel.value_objects import Role

FIXTURE = Path(__file__).parents[3] / "fixtures" / "oe_sample.csv"


def _config(tmp_path: Path, **kw) -> OEConfig:
    # copia a fixture pro layout {year}_...csv que o reader espera
    data_dir = tmp_path / "oe"
    data_dir.mkdir()
    (data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv").write_bytes(
        FIXTURE.read_bytes()
    )
    base = dict(data_dir=data_dir, leagues=("LCK",), years=(2024,))
    base.update(kw)
    return OEConfig(**base)


def test_read_filters_and_parses(tmp_path):
    res = read(_config(tmp_path))
    # Faker x2, Zeus x2, Oner x1 -> 5 GameRow (team row, partial, LPL excluídos)
    assert len(res.rows) == 5
    assert res.dropped_completeness == 1        # G3 partial
    assert res.dropped_league == 1              # G4 LPL
    assert res.dropped_incomplete == 1          # G6 'complete' com visionscore vazio
    players = {r.playername for r in res.rows}
    assert players == {"Faker", "Zeus", "Oner"}
    faker = next(r for r in res.rows if r.playername == "Faker" and r.champion == "Azir")
    assert faker.role == Role.MID
    assert faker.year == 2024 and faker.patch == "14.01"
    assert faker.kills == 4 and faker.gamelength == 1800
    assert faker.earnedgoldshare == pytest.approx(0.25)


def test_read_league_allowlist_includes_lpl(tmp_path):
    res = read(_config(tmp_path, leagues=("LCK", "LPL")))
    assert any(r.playername == "Knight" for r in res.rows)
    assert len(res.rows) == 6


def test_read_missing_file_raises(tmp_path):
    cfg = OEConfig(data_dir=tmp_path / "empty", leagues=("LCK",), years=(2024,))
    with pytest.raises(FileNotFoundError):
        read(cfg)


def test_read_missing_column_raises(tmp_path):
    # RULING P1: renomeia o header da coluna `visionscore` -> `visionscore_x`.
    # Mantém a contagem de colunas idêntica (sem ParserError), mas `visionscore`
    # some de set(df.columns) -> OESchemaError. Exercita de fato "coluna
    # obrigatória ausente", não um CSV malformado.
    cfg = _config(tmp_path)
    path = cfg.data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    lines = path.read_text().splitlines()
    lines[0] = lines[0].replace("visionscore,", "visionscore_x,")
    path.write_text("\n".join(lines) + "\n")
    with pytest.raises(OESchemaError) as ei:
        read(cfg)
    assert "visionscore" in ei.value.missing


def test_read_patch_minor_zero_padded(tmp_path):
    res = read(_config(tmp_path))
    patches = {r.patch for r in res.rows}
    assert patches <= {"14.01", "14.03", "14.05"}
