from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.infrastructure.database.base import Base
from app.modules.document_management.domain.entities.document import Document
from app.modules.document_management.domain.value_objects.document_status import (
    DocumentStatus,
)
from app.modules.document_management.infrastructure.persistence.models.document_model import (
    DocumentModel,
)
from app.modules.document_management.infrastructure.persistence.repositories.sqlalchemy_document_repository import (
    SQLAlchemyDocumentRepository,
)
from app.modules.identity_organization.infrastructure.persistence.models.membership_model import (
    Membership,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User,
)

# ============================================================
# FIXTURES
# ============================================================


@pytest.fixture
def db_session():

    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    required_tables = [
        User.__table__,
        Organization.__table__,
        Membership.__table__,
        DocumentModel.__table__,
    ]

    Base.metadata.create_all(
        bind=engine,
        tables=required_tables,
    )

    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    session = session_factory()

    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def repository(db_session):

    return SQLAlchemyDocumentRepository(db_session)


# ============================================================
# HELPER: CREATE ORGANIZATION AND MEMBERSHIP
# ============================================================


def create_membership(session):

    organization = Organization(
        id=uuid4(),
        name="Test Organization",
        slug=f"test-{uuid4().hex[:8]}",
    )

    user = User(
        id=uuid4(),
        full_name="Test User",
        email=f"{uuid4().hex}@example.com",
        password_hash="test-password-hash",
    )

    session.add_all([organization, user])
    session.flush()

    membership = Membership(
        id=uuid4(),
        user_id=user.id,
        organization_id=organization.id,
        role="owner",
        status="active",
    )

    session.add(membership)
    session.flush()

    return organization, membership


# ============================================================
# HELPER: CREATE DOCUMENT ENTITY
# ============================================================


def create_document(
    session,
    organization=None,
    membership=None,
    original_filename="invoice.pdf",
    file_size_bytes=1024,
    status=DocumentStatus.ACTIVE,
):

    if organization is None or membership is None:
        organization, membership = create_membership(session)

    now = datetime.now(timezone.utc)

    return Document(
        id=uuid4(),
        organization_id=organization.id,
        uploaded_by_membership_id=membership.id,
        document_type="invoice",
        original_filename=original_filename,
        mime_type="application/pdf",
        file_size_bytes=file_size_bytes,
        storage_key=f"organizations/{organization.id}/{uuid4()}.pdf",
        checksum_sha256="a" * 64,
        status=status,
        created_at=now,
        updated_at=now,
    )


# ============================================================
# TEST 1: ADD DOCUMENT
# ============================================================


def test_add_document(repository, db_session):

    document = create_document(db_session)

    repository.add(document)
    db_session.commit()

    saved_document = db_session.get(DocumentModel, document.id)

    assert saved_document is not None
    assert saved_document.id == document.id
    assert saved_document.organization_id == document.organization_id
    assert saved_document.original_filename == "invoice.pdf"
    assert saved_document.status == "ACTIVE"


# ============================================================
# TEST 2: GET DOCUMENT BY ID
# ============================================================


def test_get_document_by_id(repository, db_session):

    document = create_document(db_session)

    repository.add(document)
    db_session.commit()

    result = repository.get_by_id(document.id)

    assert result is not None
    assert result.id == document.id
    assert result.organization_id == document.organization_id
    assert result.original_filename == document.original_filename
    assert result.status == DocumentStatus.ACTIVE


# ============================================================
# TEST 3: GET NON-EXISTENT DOCUMENT
# ============================================================


def test_get_nonexistent_document(repository):

    result = repository.get_by_id(uuid4())

    assert result is None


# ============================================================
# TEST 4: GET DOCUMENTS BY ORGANIZATION
# ============================================================


def test_get_documents_by_organization(repository, db_session):

    organization, membership = create_membership(db_session)

    document_one = create_document(
        db_session,
        organization,
        membership,
        original_filename="invoice-1.pdf",
    )

    document_two = create_document(
        db_session,
        organization,
        membership,
        original_filename="invoice-2.pdf",
    )

    repository.add(document_one)
    repository.add(document_two)

    db_session.commit()

    results = repository.get_by_organization(organization.id)

    assert len(results) == 2

    document_ids = {document.id for document in results}

    assert document_one.id in document_ids
    assert document_two.id in document_ids


# ============================================================
# TEST 5: ORGANIZATION ISOLATION
# ============================================================


def test_get_documents_by_organization_isolated(
    repository,
    db_session,
):

    organization_one, membership_one = create_membership(db_session)
    organization_two, membership_two = create_membership(db_session)

    document_one = create_document(
        db_session,
        organization_one,
        membership_one,
    )

    document_two = create_document(
        db_session,
        organization_two,
        membership_two,
    )

    repository.add(document_one)
    repository.add(document_two)

    db_session.commit()

    results = repository.get_by_organization(organization_one.id)

    assert len(results) == 1
    assert results[0].id == document_one.id
    assert results[0].organization_id == organization_one.id


# ============================================================
# TEST 6: DOCUMENTS ARE ORDERED BY CREATION DATE
# ============================================================


def test_get_documents_ordered_by_created_at(
    repository,
    db_session,
):

    organization, membership = create_membership(db_session)

    now = datetime.now(timezone.utc)

    older_document = create_document(
        db_session,
        organization,
        membership,
        original_filename="older.pdf",
    )

    newer_document = create_document(
        db_session,
        organization,
        membership,
        original_filename="newer.pdf",
    )

    older_document.created_at = now.replace(year=now.year - 1)
    newer_document.created_at = now

    repository.add(older_document)
    repository.add(newer_document)

    db_session.commit()

    results = repository.get_by_organization(organization.id)

    assert results[0].id == newer_document.id
    assert results[1].id == older_document.id


# ============================================================
# TEST 7: UPDATE DOCUMENT
# ============================================================


def test_update_document(repository, db_session):

    document = create_document(db_session)

    repository.add(document)
    db_session.commit()

    document.original_filename = "updated-invoice.pdf"
    document.file_size_bytes = 2048
    document.updated_at = datetime.now(timezone.utc)

    repository.update(document)
    db_session.commit()

    updated_model = db_session.get(DocumentModel, document.id)

    assert updated_model.original_filename == "updated-invoice.pdf"
    assert updated_model.file_size_bytes == 2048


# ============================================================
# TEST 8: UPDATE DOCUMENT STATUS
# ============================================================


def test_update_document_status(repository, db_session):

    document = create_document(db_session)

    repository.add(document)
    db_session.commit()

    document.status = DocumentStatus.ARCHIVED
    document.archived_at = datetime.now(timezone.utc)

    repository.update(document)
    db_session.commit()

    updated_document = repository.get_by_id(document.id)

    assert updated_document.status == DocumentStatus.ARCHIVED
    assert updated_document.archived_at is not None


# ============================================================
# TEST 9: UPDATE NON-EXISTENT DOCUMENT
# ============================================================


def test_update_nonexistent_document(repository, db_session):

    document = create_document(db_session)

    with pytest.raises(
        ValueError,
        match="does not exist",
    ):
        repository.update(document)


# ============================================================
# TEST 10: CONVERT ORM MODEL TO DOMAIN ENTITY
# ============================================================


def test_repository_converts_model_to_entity(
    repository,
    db_session,
):

    document = create_document(db_session)

    repository.add(document)
    db_session.commit()

    result = repository.get_by_id(document.id)

    assert isinstance(result, Document)
    assert not isinstance(result, DocumentModel)

    assert result.id == document.id
    assert result.organization_id == document.organization_id
    assert result.uploaded_by_membership_id == (document.uploaded_by_membership_id)
    assert result.status == document.status
