from src.shared_kernel.config import Settings


def test_settings_reads_database_url_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x:y@host:5432/z")
    s = Settings()
    assert s.database_url == "postgresql://x:y@host:5432/z"


def test_settings_has_default_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    s = Settings(_env_file=None)
    assert s.database_url.startswith("postgresql://")


def test_settings_reads_docker_secret_and_env_wins(monkeypatch, tmp_path):
    (tmp_path / "admin_token").write_text("do-arquivo\n")
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    assert Settings(_env_file=None, _secrets_dir=tmp_path).admin_token == "do-arquivo"
    monkeypatch.setenv("ADMIN_TOKEN", "do-ambiente")
    assert Settings(_env_file=None, _secrets_dir=tmp_path).admin_token == "do-ambiente"
