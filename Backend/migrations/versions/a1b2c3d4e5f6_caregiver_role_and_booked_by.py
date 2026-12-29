"""caregiver role links and appointment booked_by

Revision ID: a1b2c3d4e5f6
Revises: f1a2b3c4d5e6
Create Date: 2026-12-29 21:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "a1b2c3d4e5f6"
down_revision = "f1a2b3c4d5e6"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("appointments") as batch:
        batch.add_column(sa.Column("booked_by_id", sa.String(length=36), nullable=True))
        batch.create_foreign_key(
            "fk_appointments_booked_by_id_users",
            "users",
            ["booked_by_id"],
            ["id"],
        )
    op.execute("UPDATE appointments SET booked_by_id = patient_id WHERE booked_by_id IS NULL")
    op.execute(
        """
        UPDATE patient_links
        SET status = 'revoked', revoked_at = CURRENT_TIMESTAMP
        WHERE status IN ('pending', 'active')
        """
    )
    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_patient_one_open_caregiver
        ON patient_links (dependent_id)
        WHERE status IN ('pending', 'active')
        """
    )


def downgrade():
    op.execute("DROP INDEX IF EXISTS uq_patient_one_open_caregiver")
    with op.batch_alter_table("appointments") as batch:
        batch.drop_constraint("fk_appointments_booked_by_id_users", type_="foreignkey")
        batch.drop_column("booked_by_id")
