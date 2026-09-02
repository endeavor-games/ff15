from src.shared_kernel.config import Settings


def test_settings_reads_database_url_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x:y@host:5432/z")
    s = Settings()
    assert s.database_url == "postgresql://x:y@host:5432/z"


def test_settings_has_default_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    s = Settings(_env_file=None)
    assert s.database_url.startswith("postgresql://")
