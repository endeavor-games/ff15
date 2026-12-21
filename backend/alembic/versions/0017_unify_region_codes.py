"""unify regions.code: seed codes (LCK/LPL/...) -> ETL codes (KR/CN/...)

Only the seed ever wrote the old codes. When the ETL already created the new
row, children are repointed to it and the old row is dropped; a seed league or
team that would collide with an ETL one gets a "seed" suffix, so no row is lost
and the ETL still finds its own rows by name.

Cached overalls are not touched: databases with ETL data must re-run
scripts.recompute_ratings and scripts.recompute_card_overalls.

Revision ID: 0017
Revises: 0015
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0017"
down_revision: Union[str, Sequence[str], None] = "0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD_TO_NEW = {"LCK": "KR", "LPL": "CN", "LEC": "EU", "LTA-N": "NA", "CBLOL": "SA"}

_MERGE = (
    """
    UPDATE leagues o SET name = o.name || ' (seed)'
    WHERE o.region_id = :old_id AND EXISTS (
        SELECT 1 FROM leagues n WHERE n.region_id = :new_id AND n.name = o.name)
    """,
    """
    UPDATE teams o SET short_code = o.short_code || '-seed'
    WHERE o.region_id = :old_id AND EXISTS (
        SELECT 1 FROM teams n WHERE n.region_id = :new_id AND n.short_code = o.short_code)
    """,
    "UPDATE leagues SET region_id = :new_id WHERE region_id = :old_id",
    "UPDATE teams SET region_id = :new_id WHERE region_id = :old_id",
    "UPDATE players SET home_region_id = :new_id WHERE home_region_id = :old_id",
    "DELETE FROM regions WHERE id = :old_id",
)


def _rename(old: str, new: str) -> None:
    # the seed uses the code as the region name; an ETL name ("Korea") is kept
    op.execute(
        sa.text(
            """
            UPDATE regions
            SET code = :new, name = CASE WHEN name = :old THEN :new ELSE name END
            WHERE code = :old
            """
        ).bindparams(
            sa.bindparam("old", old, sa.String), sa.bindparam("new", new, sa.String)
        )
    )


def upgrade() -> None:
    conn = op.get_bind()
    region_id = sa.text("SELECT id FROM regions WHERE code = :code")
    for old, new in _OLD_TO_NEW.items():
        old_id = conn.scalar(region_id, {"code": old})
        new_id = conn.scalar(region_id, {"code": new})
        if old_id is not None and new_id is not None:
            for stmt in _MERGE:
                params = {"old_id": old_id, "new_id": new_id}
                conn.execute(sa.text(stmt), {k: v for k, v in params.items() if f":{k}" in stmt})
        else:
            _rename(old, new)


def downgrade() -> None:
    # merged rows stay merged; only the codes go back
    for old, new in _OLD_TO_NEW.items():
        _rename(new, old)
