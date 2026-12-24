from collections.abc import Callable

from sqlalchemy.orm import Session

from app.infrastructure.database.session import SessionLocal
from app.infrastructure.database.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWorkBase,
)
from app.modules.document_management.domain.repositories.document_repository import (
    DocumentRepository,
)
from app.modules.document_management.infrastructure.persistence.repositories.sqlalchemy_document_repository import (
    SQLAlchemyDocumentRepository,
)


class SQLAlchemyDocumentUnitOfWork(SQLAlchemyUnitOfWorkBase):
    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        super().__init__(session_factory=session_factory)

        self.documents: DocumentRepository

    def _initialize_repositories(self) -> None:

        assert self._session is not None

        self.documents = SQLAlchemyDocumentRepository(self._session)
