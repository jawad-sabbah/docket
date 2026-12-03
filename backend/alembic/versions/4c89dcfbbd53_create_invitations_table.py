"""create invitations table

Revision ID: 4c89dcfbbd53
Revises: c73244ef36c7
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4c89dcfbbd53"
down_revision: Union[str, Sequence[str], None] = "c73244ef36c7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # 1. Create the unique constraint FIRST.
    # PostgreSQL requires the referenced column combination
    # to be unique before creating the composite foreign key.

    op.create_unique_constraint(
        "uq_membership_id_organization",
        "membership",
        ["id", "organization_id"],
    )

    # 2. Create invitations table.

    op.create_table(
        "invitations",

        sa.Column("id", sa.Uuid(), nullable=False),

        sa.Column(
            "organization_id",
            sa.Uuid(),
            nullable=False,
        ),

        sa.Column(
            "invited_email",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "invited_by_membership_id",
            sa.Uuid(),
            nullable=False,
        ),

        sa.Column(
            "assigned_role",
            sa.String(length=20),
            nullable=False,
        ),

        sa.Column(
            "token_hash",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),

        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "accepted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "revoked_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "expired_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["invited_by_membership_id", "organization_id"],
            ["membership.id", "membership.organization_id"],
            name="fk_invitations_inviter_membership_organization",
        ),

        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organization.id"],
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "token_hash",
            name="uq_invitations_token_hash",
        ),
    )

    # 3. Create indexes.

    op.create_index(
        "ix_invitations_expires_at",
        "invitations",
        ["expires_at"],
        unique=False,
    )

    op.create_index(
        "ix_invitations_invited_email",
        "invitations",
        ["invited_email"],
        unique=False,
    )

    op.create_index(
        "ix_invitations_organization_id",
        "invitations",
        ["organization_id"],
        unique=False,
    )

    op.create_index(
        "ix_invitations_organization_status",
        "invitations",
        ["organization_id", "status"],
        unique=False,
    )


def downgrade() -> None:

    # Drop dependent objects FIRST.

    op.drop_index(
        "ix_invitations_organization_status",
        table_name="invitations",
    )

    op.drop_index(
        "ix_invitations_organization_id",
        table_name="invitations",
    )

    op.drop_index(
        "ix_invitations_invited_email",
        table_name="invitations",
    )

    op.drop_index(
        "ix_invitations_expires_at",
        table_name="invitations",
    )

    # Drop invitations before removing the referenced
    # membership unique constraint.

    op.drop_table("invitations")

    op.drop_constraint(
        "uq_membership_id_organization",
        "membership",
        type_="unique",
    )
