"""Оборудование переговорок."""
from alembic import op
import sqlalchemy as sa

revision = "82ab731cf250"
down_revision = "700a142ea2ed"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "equipment",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.CheckConstraint("char_length(name) >= 1", name="check_equipment_name"),
    )
    op.create_table(
        "resource_equipment",
        sa.Column("resource_id", sa.BigInteger(), sa.ForeignKey("resources.id"), primary_key=True),
        sa.Column("equipment_id", sa.BigInteger(), sa.ForeignKey("equipment.id"), primary_key=True),
    )
    op.create_index("ix_resource_equipment_equipment_id", "resource_equipment", ["equipment_id"])


def downgrade():
    op.drop_table("resource_equipment")
    op.drop_table("equipment")
