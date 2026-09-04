from __future__ import annotations

import argparse

import pytest

from scripts.etl_oracles_elixir.__main__ import build_config, main


def _args(**kw) -> argparse.Namespace:
    base = dict(league=None, years=None, data_dir=None, dry_run=False)
    base.update(kw)
    return argparse.Namespace(**base)


def test_build_config_rejects_raw_alias_with_canonical_hint():
    with pytest.raises(SystemExit) as ei:
        build_config(_args(league=["LCS"]))
    msg = str(ei.value)
    assert "LCS" in msg
    assert "LTA N" in msg          # canônico sugerido pro alias cru


def test_build_config_rejects_unknown_league():
    with pytest.raises(SystemExit) as ei:
        build_config(_args(league=["Neverland"]))
    assert "Neverland" in str(ei.value)


def test_build_config_strips_year_tokens():
    cfg = build_config(_args(league=["LCK"], years="2024, 2025"))
    assert cfg.years == (2024, 2025)


def test_main_exits_on_unknown_league():
    with pytest.raises(SystemExit):
        main(["--league", "LCS", "--years", "2024"])
