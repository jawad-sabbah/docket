from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.document_management.domain.entities.document import (
    Document,
)
from app.modules.document_management.domain.repositories.document_repository import (
    DocumentRepository,
)
from app.modules.document_management.domain.value_objects.document_status import (
    DocumentStatus,
)
from app.modules.document_management.infrastructure.persistence.models.document_model import (
    DocumentModel,
)


class SQLAlchemyDocumentRepository(DocumentRepository):
    def __init__(self, session: Session):
        self._session = session

    def add(self, document: Document) -> None:
        document_model = DocumentModel(
            id=document.id,
            organization_id=document.organization_id,
            uploaded_by_membership_id=document.uploaded_by_membership_id,
            document_type=document.document_type,
            original_filename=document.original_filename,
            mime_type=document.mime_type,
            file_size_bytes=document.file_size_bytes,
            storage_key=document.storage_key,
            checksum_sha256=document.checksum_sha256,
            status=document.status.value,
            archived_at=document.archived_at,
            deleted_at=document.deleted_at,
            deleted_by_membership_id=document.deleted_by_membership_id,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )

        self._session.add(document_model)

    def get_by_id(self, document_id: UUID) -> Document | None:
        statement = select(DocumentModel).where(DocumentModel.id == document_id)

        document_model = self._session.scalar(statement)

        if document_model is None:
            return None

        return self._to_entity(document_model)

    def get_by_organization(
        self,
        organization_id: UUID,
    ) -> list[Document]:

        statement = (
            select(DocumentModel)
            .where(DocumentModel.organization_id == organization_id)
            .order_by(DocumentModel.created_at.desc())
        )

        document_models = self._session.scalars(statement).all()

        return [self._to_entity(document_model) for document_model in document_models]

    def update(self, document: Document) -> None:

        statement = select(DocumentModel).where(DocumentModel.id == document.id)

        document_model = self._session.scalar(statement)

        if document_model is None:
            raise ValueError(f"Document with ID {document.id} does not exist.")

        document_model.organization_id = document.organization_id
        document_model.uploaded_by_membership_id = document.uploaded_by_membership_id
        document_model.document_type = document.document_type
        document_model.original_filename = document.original_filename
        document_model.mime_type = document.mime_type
        document_model.file_size_bytes = document.file_size_bytes
        document_model.storage_key = document.storage_key
        document_model.checksum_sha256 = document.checksum_sha256
        document_model.status = document.status.value
        document_model.archived_at = document.archived_at
        document_model.deleted_at = document.deleted_at
        document_model.deleted_by_membership_id = document.deleted_by_membership_id
        document_model.updated_at = document.updated_at

    # This static method convert from model to domain Entity
    @staticmethod
    def _to_entity(document_model: DocumentModel) -> Document:

        return Document(
            id=document_model.id,
            organization_id=document_model.organization_id,
            uploaded_by_membership_id=(document_model.uploaded_by_membership_id),
            document_type=document_model.document_type,
            original_filename=document_model.original_filename,
            mime_type=document_model.mime_type,
            file_size_bytes=document_model.file_size_bytes,
            storage_key=document_model.storage_key,
            checksum_sha256=document_model.checksum_sha256,
            status=DocumentStatus(document_model.status),
            archived_at=document_model.archived_at,
            deleted_at=document_model.deleted_at,
            deleted_by_membership_id=(document_model.deleted_by_membership_id),
            created_at=document_model.created_at,
            updated_at=document_model.updated_at,
        )
