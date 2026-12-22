import re

import pytest
from sqlalchemy import select

from scripts.recompute_card_overalls.__main__ import run as run_recompute_cards
from scripts.recompute_ratings.__main__ import run as run_recompute_ratings
from scripts.seed.config import DEFAULT_CONFIG
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import Champion, PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import Player, Team


@pytest.fixture
def seeded_db(db_session):
    data = generate(DEFAULT_CONFIG)
    load(db_session, data)
    db_session.flush()
    run_recompute_cards(db_session, None, version=2)
    db_session.flush()
    run_recompute_ratings(db_session, None, version=2)
    db_session.flush()
    return db_session


def test_database_has_zero_synthetic_players(seeded_db):
    synth_re = re.compile(r"^[A-Z0-9_]+-(TOP|JUNGLE|MID|ADC|SUPPORT)-\d+$")
    players = seeded_db.scalars(select(Player)).all()
    assert len(players) > 0, "Banco não possui players carregados"
    for p in players:
        assert not synth_re.match(p.handle), f"Player sintético no banco: {p.handle}"
        assert p.country is not None, f"Player {p.handle} sem país"
        assert len(p.country) == 2, f"País inválido para {p.handle}: {p.country}"
        assert p.real_name is not None, f"Player {p.handle} sem nome real"
        assert 1985 <= p.birth_year <= 2010, f"Ano de nascimento anômalo para {p.handle}: {p.birth_year}"


def test_database_has_zero_synthetic_champions_and_teams(seeded_db):
    champs = seeded_db.scalars(select(Champion)).all()
    assert len(champs) > 0, "Banco não possui campeões carregados"
    for c in champs:
        assert not c.name.startswith("Champion"), f"Campeão sintético no banco: {c.name}"

    teams = seeded_db.scalars(select(Team)).all()
    assert len(teams) > 0, "Banco não possui times carregados"
    for t in teams:
        assert not re.match(r"^[A-Z0-9_]+ Team \d+$", t.name), f"Time sintético no banco: {t.name}"


def test_database_all_card_overalls_belong_to_real_players(seeded_db):
    stmt = (
        select(Player.handle, Player.country, PlayerSeasonOverall.overall)
        .join(PlayerSeasonProfile, PlayerSeasonProfile.id == PlayerSeasonOverall.player_season_id)
        .join(Player, Player.id == PlayerSeasonProfile.player_id)
    )
    rows = seeded_db.execute(stmt).all()
    assert len(rows) > 0, "Nenhum overall de carta calculado"
    for handle, country, overall in rows:
        assert not re.search(r"-(TOP|JUNGLE|MID|ADC|SUPPORT)-", handle)
        assert country is not None
        assert 0.0 <= overall <= 100.0


def test_each_real_player_has_one_handle_spelling_in_the_seed():
    """CarioK e Cariok viravam dois jogadores: o seed casa o nick letra por letra."""
    from scripts.seed import real_data

    handles: dict[str, set[str]] = {}

    def walk(node):
        if isinstance(node, dict):
            if "handle" in node:
                handles.setdefault(node["handle"].casefold(), set()).add(node["handle"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list | tuple):
            for v in node:
                walk(v)

    walk([real_data.REAL_ROSTERS, real_data.REAL_ROSTERS_BY_YEAR, real_data.REAL_FREE_AGENTS])
    assert {k: v for k, v in handles.items() if len(v) > 1} == {}
