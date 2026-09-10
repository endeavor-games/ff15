from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts.etl_oracles_elixir.download import download_csv, get_download_url, get_target_csv_path


def test_get_target_csv_path():
    p = get_target_csv_path(2024, Path("data/oracles_elixir"))
    assert p == Path("data/oracles_elixir/2024_LoL_esports_match_data_from_OraclesElixir.csv")


def test_get_download_url():
    url = get_download_url(2025)
    assert url == "https://oracleselixir-downloadable-match-data.s3-us-west-2.amazonaws.com/2025_LoL_esports_match_data_from_OraclesElixir.csv"


def test_download_csv_skips_if_exists(tmp_path):
    target = tmp_path / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    target.write_text("dummy")
    with patch("urllib.request.urlopen") as mock_url:
        result = download_csv(2024, tmp_path, force=False)
        assert result == target
        mock_url.assert_not_called()


def test_download_csv_downloads_when_missing(tmp_path):
    target = tmp_path / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    mock_resp = MagicMock()
    mock_resp.read.side_effect = [b"col1,col2\n1,2", b""]
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = False

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        result = download_csv(2024, tmp_path, force=False)
        assert result == target
        assert target.exists()
        assert target.read_bytes() == b"col1,col2\n1,2"
        mock_urlopen.assert_called_once()
