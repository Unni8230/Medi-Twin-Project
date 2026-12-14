"""schedule settings and appointment tokens

Revision ID: e9f0a1b2c3d4
Revises: d8a1b2c3e4f5
Create Date: 2026-11-25 20:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "e9f0a1b2c3d4"
down_revision = "d8a1b2c3e4f5"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "doctor_schedule_settings",
        sa.Column("doctor_id", sa.String(length=36), nullable=False),
        sa.Column("slot_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("slot_capacity", sa.Integer(), nullable=False),
        sa.Column("booking_horizon_days", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["doctor_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("doctor_id"),
    )
    with op.batch_alter_table("appointments", schema=None) as batch_op:
        batch_op.add_column(sa.Column("token_seq", sa.Integer(), nullable=True))

    connection = op.get_bind()
    doctors = connection.execute(
        sa.text("SELECT id FROM users WHERE role = 'doctor'")
    ).fetchall()
    now = sa.func.current_timestamp()
    for (doctor_id,) in doctors:
        connection.execute(
            sa.text(
                "INSERT INTO doctor_schedule_settings "
                "(doctor_id, slot_duration_minutes, slot_capacity, booking_horizon_days, updated_at) "
                "VALUES (:doctor_id, 60, 1, 14, CURRENT_TIMESTAMP)"
            ),
            {"doctor_id": doctor_id},
        )


def downgrade():
    with op.batch_alter_table("appointments", schema=None) as batch_op:
        batch_op.drop_column("token_seq")
    op.drop_table("doctor_schedule_settings")
