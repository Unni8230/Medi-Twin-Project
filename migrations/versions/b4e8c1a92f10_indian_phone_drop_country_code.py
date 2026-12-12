"""indian phone drop country code

Revision ID: b4e8c1a92f10
Revises: 27d245cca924
Create Date: 2026-11-19 21:25:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "b4e8c1a92f10"
down_revision = "27d245cca924"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_constraint("uq_users_phone", type_="unique")

    connection = op.get_bind()
    users = connection.execute(
        sa.text("SELECT id, country_code, phone_number FROM users")
    ).fetchall()
    for user_id, country_code, phone_number in users:
        if not phone_number:
            continue
        if phone_number.startswith("+"):
            merged = phone_number
        elif country_code:
            merged = f"{country_code}{phone_number}"
        else:
            merged = phone_number
        connection.execute(
            sa.text("UPDATE users SET phone_number = :phone WHERE id = :id"),
            {"phone": merged, "id": user_id},
        )

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("country_code")
        batch_op.alter_column(
            "phone_number",
            existing_type=sa.String(length=15),
            type_=sa.String(length=13),
            existing_nullable=True,
        )
        batch_op.create_index(
            batch_op.f("ix_users_phone_number"), ["phone_number"], unique=True
        )


def downgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_users_phone_number"))
        batch_op.add_column(sa.Column("country_code", sa.String(length=5), nullable=True))
        batch_op.alter_column(
            "phone_number",
            existing_type=sa.String(length=13),
            type_=sa.String(length=15),
            existing_nullable=True,
        )

    connection = op.get_bind()
    users = connection.execute(
        sa.text("SELECT id, phone_number FROM users")
    ).fetchall()
    for user_id, phone_number in users:
        if phone_number and phone_number.startswith("+91") and len(phone_number) == 13:
            connection.execute(
                sa.text(
                    "UPDATE users SET country_code = :code, phone_number = :phone WHERE id = :id"
                ),
                {
                    "code": "+91",
                    "phone": phone_number[3:],
                    "id": user_id,
                },
            )

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.create_unique_constraint(
            "uq_users_phone", ["country_code", "phone_number"]
        )
