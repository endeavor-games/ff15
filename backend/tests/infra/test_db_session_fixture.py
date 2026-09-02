import pytest

pytestmark = pytest.mark.db


def test_insert_is_visible_within_same_test(db_session):
    from src.roster.domain.entities import Region

    db_session.add(Region(name="Testland", code="TST"))
    db_session.flush()
    assert db_session.query(Region).filter_by(code="TST").count() == 1


def test_previous_insert_was_rolled_back(db_session):
    from src.roster.domain.entities import Region

    assert db_session.query(Region).filter_by(code="TST").count() == 0
