from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from interfaces.api.deps import get_session


def test_get_session_rolls_back_on_unhandled_exception():
    mock_session = MagicMock()
    with patch("interfaces.api.deps.SessionLocal", return_value=mock_session):
        gen = get_session()
        session = next(gen)
        assert session == mock_session

        with pytest.raises(RuntimeError, match="boom"):
            gen.throw(RuntimeError("boom"))

        mock_session.rollback.assert_called_once()
        mock_session.close.assert_called_once()
