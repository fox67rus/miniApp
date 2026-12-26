"""Create users, service_types, service_options, and requests.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-26 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("first_name", sa.String(length=255), nullable=False),
        sa.Column("last_name", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=True)

    op.create_table(
        "service_types",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("short_description", sa.Text(), nullable=False),
        sa.Column("base_price_rub", sa.Integer(), nullable=False),
        sa.Column("base_days_min", sa.Integer(), nullable=False),
        sa.Column("base_days_max", sa.Integer(), nullable=False),
        sa.Column("emoji", sa.String(length=16), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("slug", name="uq_service_types_slug"),
    )

    op.create_table(
        "service_options",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("price_add_rub", sa.Integer(), nullable=False),
        sa.Column(
            "price_multiplier",
            sa.Numeric(10, 2),
            server_default="1.00",
            nullable=False,
        ),
        sa.Column("days_add_min", sa.Integer(), nullable=False),
        sa.Column("days_add_max", sa.Integer(), nullable=False),
        sa.Column(
            "days_multiplier",
            sa.Numeric(10, 2),
            server_default="1.00",
            nullable=False,
        ),
        sa.Column(
            "applicable_service_slugs", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("slug", name="uq_service_options_slug"),
    )

    op.create_table(
        "requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("service_type_id", sa.Integer(), nullable=False),
        sa.Column("service_title_snapshot", sa.String(length=255), nullable=False),
        sa.Column(
            "selected_options_snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("estimated_price_rub", sa.Integer(), nullable=False),
        sa.Column("estimated_days_min", sa.Integer(), nullable=False),
        sa.Column("estimated_days_max", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("extra_contact", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="new", nullable=False),
        sa.Column("admin_comment", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["service_type_id"], ["service_types.id"]),
    )
    op.create_index("ix_requests_user_id", "requests", ["user_id"], unique=False)
    op.create_index("ix_requests_service_type_id", "requests", ["service_type_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_requests_service_type_id", table_name="requests")
    op.drop_index("ix_requests_user_id", table_name="requests")
    op.drop_table("requests")
    op.drop_table("service_options")
    op.drop_table("service_types")
    op.drop_index("ix_users_telegram_id", table_name="users")
    op.drop_table("users")
