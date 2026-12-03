from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class Invitation(Base):
    __tablename__ = "invitations"

    
    __table_args__ = (
        UniqueConstraint(
            "token_hash",
            name="uq_invitations_token_hash",
        ),

        ForeignKeyConstraint(
            ["invited_by_membership_id", "organization_id"],
            ["membership.id", "membership.organization_id"],
            name="fk_invitations_inviter_membership_organization",
        ),

        Index(
            "ix_invitations_organization_id",
            "organization_id",
        ),

        Index(
            "ix_invitations_invited_email",
            "invited_email",
        ),

        Index(
            "ix_invitations_expires_at",
            "expires_at",
        ),

        Index(
            "ix_invitations_organization_status",
            "organization_id",
            "status",
        ),
    )


    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    organization_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organization.id"),
        nullable=False,
    )

    invited_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    invited_by_membership_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    assigned_role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Only the hashed invitation token is stored.
    token_hash: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    expired_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
