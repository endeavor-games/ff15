from scripts.seed.real_data import REAL_FREE_AGENTS
from src.shared_kernel.value_objects import Role


def test_free_agents_pool_capacity():
    """Garante que cada role tem pelo menos 25 jogadores livres reais catalogados."""
    for role in Role:
        fa = REAL_FREE_AGENTS.get(role, [])
        assert len(fa) >= 25, f"Pool de free agents para {role.value} tem apenas {len(fa)} (mínimo 25)"
        for p in fa:
            assert p.get("handle")
            assert p.get("country")
            assert len(p.get("country")) == 2
            assert p.get("real_name")
            assert p.get("birth_year")
