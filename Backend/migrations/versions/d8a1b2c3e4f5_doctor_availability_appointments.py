"""doctor availability and appointments

Revision ID: d8a1b2c3e4f5
Revises: c7f2a91e4b30
Create Date: 2026-11-22 07:20:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "d8a1b2c3e4f5"
down_revision = "c7f2a91e4b30"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "doctor_availability",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("doctor_id", sa.String(length=36), nullable=False),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["doctor_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("doctor_availability", schema=None) as batch_op:
        batch_op.create_index(
            "ix_doctor_availability_doctor_day",
            ["doctor_id", "day_of_week"],
            unique=False,
        )

    op.create_table(
        "appointments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("patient_id", sa.String(length=36), nullable=False),
        sa.Column("doctor_id", sa.String(length=36), nullable=False),
        sa.Column("start_at", sa.DateTime(), nullable=False),
        sa.Column("end_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["doctor_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["patient_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("appointments", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_appointments_status"), ["status"], unique=False
        )
        batch_op.create_index(
            "ix_appointments_doctor_start", ["doctor_id", "start_at"], unique=False
        )
        batch_op.create_index(
            "ix_appointments_patient_start", ["patient_id", "start_at"], unique=False
        )


def downgrade():
    with op.batch_alter_table("appointments", schema=None) as batch_op:
        batch_op.drop_index("ix_appointments_patient_start")
        batch_op.drop_index("ix_appointments_doctor_start")
        batch_op.drop_index(batch_op.f("ix_appointments_status"))
    op.drop_table("appointments")
    with op.batch_alter_table("doctor_availability", schema=None) as batch_op:
        batch_op.drop_index("ix_doctor_availability_doctor_day")
    op.drop_table("doctor_availability")
