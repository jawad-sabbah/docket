from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    and_,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.modules.identity_organization.infrastructure.persistence.models.membership_model import (
    Membership,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization,
)


class DocumentModel(Base):
    __tablename__ = "documents"

    __table_args__ = (
        # Ensure the uploader belongs to the same organization.
        ForeignKeyConstraint(
            ["uploaded_by_membership_id", "organization_id"],
            ["membership.id", "membership.organization_id"],
            name="fk_documents_uploader_membership_organization",
        ),
        # Ensure the deleting member belongs to the same organization.
        ForeignKeyConstraint(
            ["deleted_by_membership_id", "organization_id"],
            ["membership.id", "membership.organization_id"],
            name="fk_documents_deleter_membership_organization",
        ),
        UniqueConstraint(
            "storage_key",
            name="uq_documents_storage_key",
        ),
        CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_documents_file_size_non_negative",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'ARCHIVED', 'DELETED')",
            name="ck_documents_status",
        ),
        CheckConstraint(
            "length(checksum_sha256) = 64",
            name="ck_documents_checksum_length",
        ),
        CheckConstraint(
            "(status != 'ARCHIVED' OR archived_at IS NOT NULL)",
            name="ck_documents_archived_timestamp",
        ),
        CheckConstraint(
            """
            (status != 'DELETED')
            OR (
                deleted_at IS NOT NULL
                AND deleted_by_membership_id IS NOT NULL
            )
            """,
            name="ck_documents_deleted_metadata",
        ),
        Index(
            "ix_documents_organization_id",
            "organization_id",
        ),
        Index(
            "ix_documents_uploaded_by_membership_id",
            "uploaded_by_membership_id",
        ),
        Index(
            "ix_documents_status",
            "status",
        ),
        Index(
            "ix_documents_organization_status",
            "organization_id",
            "status",
        ),
        ForeignKeyConstraint(
            ["organization_id"],
            ["organization.id"],
            name="fk_documents_organization",
        ),
    )

    # Primary key
    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    # Organization ownership
    organization_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # Membership that uploaded the document
    uploaded_by_membership_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # Document metadata
    document_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    storage_key: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
    )

    checksum_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    # Document lifecycle
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ACTIVE",
        server_default=text("'ACTIVE'"),
    )

    # Archival metadata
    archived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Deletion metadata
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    deleted_by_membership_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    # Timestamps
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

    # ORM relationships (read-only navigation)
    organization: Mapped[Organization] = relationship(
        Organization,
        primaryjoin=lambda: DocumentModel.organization_id == Organization.id,
        viewonly=True,
    )

    uploaded_by_membership: Mapped[Membership] = relationship(
        Membership,
        primaryjoin=lambda: and_(
            DocumentModel.uploaded_by_membership_id == Membership.id,
            DocumentModel.organization_id == Membership.organization_id,
        ),
        foreign_keys=lambda: [
            DocumentModel.uploaded_by_membership_id,
            DocumentModel.organization_id,
        ],
        viewonly=True,
    )

    deleted_by_membership: Mapped[Membership | None] = relationship(
        Membership,
        primaryjoin=lambda: and_(
            DocumentModel.deleted_by_membership_id == Membership.id,
            DocumentModel.organization_id == Membership.organization_id,
        ),
        foreign_keys=lambda: [
            DocumentModel.deleted_by_membership_id,
            DocumentModel.organization_id,
        ],
        viewonly=True,
    )
