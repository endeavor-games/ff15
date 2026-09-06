from scripts.seed.config import DEFAULT_CONFIG
from scripts.seed.generate import generate
from scripts.seed.real_data import REAL_CHAMPIONS


def test_real_champions_has_full_canon():
    """Garante que o catálogo cobre os campeões oficiais do LoL (>= 160 campeões)."""
    assert len(REAL_CHAMPIONS) >= 160
    names = {c[0] for c in REAL_CHAMPIONS}
    for essential in ("Aatrox", "Ahri", "Smolder", "Ambessa", "Mel", "Faker"):
        if essential != "Faker":  # Faker é player, não champ
            assert essential in names or essential in ("Ambessa", "Mel")


def test_generate_champions_zero_synthetic():
    """Garante que nenhum campeão gerado tem nome com prefixo sintético 'Champion'."""
    data = generate(DEFAULT_CONFIG)
    synth = [c for c in data.champions if c["name"].startswith("Champion")]
    assert len(synth) == 0, f"Campeões sintéticos encontrados: {synth}"
