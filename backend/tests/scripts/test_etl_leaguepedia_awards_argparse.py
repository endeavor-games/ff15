from __future__ import annotations

import pytest

from scripts.etl_leaguepedia_awards.__main__ import _parse_args


def test_argparse_requires_filters():
    with pytest.raises(SystemExit):
        _parse_args([])


def test_argparse_accepts_all():
    args = _parse_args(["--all"])
    assert args.all is True


def test_argparse_accepts_season_id():
    args = _parse_args(["--season-id", "12"])
    assert args.season_id == 12
