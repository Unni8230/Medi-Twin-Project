"""password reset otps

Revision ID: c7f2a91e4b30
Revises: b4e8c1a92f10
Create Date: 2026-11-19 21:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "c7f2a91e4b30"
down_revision = "b4e8c1a92f10"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "password_reset_otps",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("otp_hash", sa.String(length=255), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("password_reset_otps", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_password_reset_otps_user_id"), ["user_id"], unique=False
        )


def downgrade():
    with op.batch_alter_table("password_reset_otps", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_password_reset_otps_user_id"))
    op.drop_table("password_reset_otps")
