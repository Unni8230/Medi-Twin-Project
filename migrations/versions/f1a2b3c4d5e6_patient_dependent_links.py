"""patient dependent links

Revision ID: f1a2b3c4d5e6
Revises: e9f0a1b2c3d4
Create Date: 2026-11-25 21:25:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "f1a2b3c4d5e6"
down_revision = "e9f0a1b2c3d4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "patient_links",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("manager_id", sa.String(length=36), nullable=False),
        sa.Column("dependent_id", sa.String(length=36), nullable=False),
        sa.Column("relationship", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(), nullable=True),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["dependent_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["manager_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("patient_links", schema=None) as batch_op:
        batch_op.create_index("ix_patient_links_manager", ["manager_id"], unique=False)
        batch_op.create_index("ix_patient_links_dependent", ["dependent_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_patient_links_status"), ["status"], unique=False)

    op.create_table(
        "patient_link_otps",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("link_id", sa.String(length=36), nullable=False),
        sa.Column("otp_hash", sa.String(length=255), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["link_id"], ["patient_links.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("patient_link_otps", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_patient_link_otps_link_id"), ["link_id"], unique=False
        )


def downgrade():
    with op.batch_alter_table("patient_link_otps", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_patient_link_otps_link_id"))
    op.drop_table("patient_link_otps")
    with op.batch_alter_table("patient_links", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_patient_links_status"))
        batch_op.drop_index("ix_patient_links_dependent")
        batch_op.drop_index("ix_patient_links_manager")
    op.drop_table("patient_links")
