from __future__ import annotations

import json

from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides


def test_loads_default_overrides_json_as_dict():
    result = load_overrides()
    assert isinstance(result, dict)


def test_loads_from_given_path_and_lowercases_keys(tmp_path):
    p = tmp_path / "ov.json"
    p.write_text(json.dumps({"42": "Faker", "ShowMaker": "ShowMaker"}), encoding="utf-8")
    result = load_overrides(p)
    assert result == {"42": "Faker", "showmaker": "ShowMaker"}


def test_missing_file_returns_empty_dict(tmp_path):
    assert load_overrides(tmp_path / "nope.json") == {}
