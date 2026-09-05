from __future__ import annotations

import pytest

from scripts.etl_riot_soloq.__main__ import main


def test_no_scope_flag_raises_system_exit():
    with pytest.raises(SystemExit, match="--player-id"):
        main([])
