from __future__ import annotations

import pytest

from scripts.etl_leaguepedia_bio.__main__ import main


def test_no_scope_flag_raises_system_exit():
    with pytest.raises(SystemExit, match="--all"):
        main([])
