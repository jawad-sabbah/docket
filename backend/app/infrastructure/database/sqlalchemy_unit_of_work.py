from abc import ABC, abstractmethod
from collections.abc import Callable
from types import TracebackType
from typing import Self

from sqlalchemy.orm import Session

from app.infrastructure.database.session import SessionLocal


class SQLAlchemyUnitOfWorkBase(ABC):

    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    def __enter__(self) -> Self:

        if self._session is not None:
            raise RuntimeError("UnitOfWork has already been started.")

        self._session = self._session_factory()

        try:
            self._initialize_repositories()
        except Exception:
            self._session.close()
            self._session = None
            raise

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:

        try:
            if self._session is not None:
                if self._session.in_transaction():
                    self._session.rollback()

        finally:
            if self._session is not None:
                self._session.close()
                self._session = None

    def commit(self) -> None:

        if self._session is None:
            raise RuntimeError("UnitOfWork has not been started.")

        self._session.commit()

    def rollback(self) -> None:

        if self._session is None:
            raise RuntimeError("UnitOfWork has not been started.")

        self._session.rollback()

    @abstractmethod
    def _initialize_repositories(self) -> None:
        """
        Initialize module-specific repositories using the shared session.
        """
        ...
