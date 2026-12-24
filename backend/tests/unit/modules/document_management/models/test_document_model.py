from sqlalchemy import BigInteger, DateTime, String, Uuid

from app.modules.document_management.infrastructure.persistence.models import (
    DocumentModel,
)


# ============================================================
# TEST 1: TABLE CONFIGURATION
# ============================================================

def test_document_model_table_name():

    assert DocumentModel.__tablename__ == "documents"


# ============================================================
# TEST 2: REQUIRED COLUMNS
# ============================================================

def test_document_model_required_columns():

    expected_columns = {
        "id",
        "organization_id",
        "uploaded_by_membership_id",
        "document_type",
        "original_filename",
        "mime_type",
        "file_size_bytes",
        "storage_key",
        "checksum_sha256",
        "status",
        "archived_at",
        "deleted_at",
        "deleted_by_membership_id",
        "created_at",
        "updated_at",
    }

    actual_columns = set(DocumentModel.__table__.columns.keys())

    assert actual_columns == expected_columns


# ============================================================
# TEST 3: PRIMARY KEY
# ============================================================

def test_document_model_primary_key():

    primary_key = DocumentModel.__table__.primary_key

    assert len(primary_key.columns) == 1
    assert primary_key.columns.keys() == ["id"]


# ============================================================
# TEST 4: UUID COLUMN TYPES
# ============================================================

def test_document_model_uuid_columns():

    uuid_columns = [
        "id",
        "organization_id",
        "uploaded_by_membership_id",
        "deleted_by_membership_id",
    ]

    for column_name in uuid_columns:

        column = DocumentModel.__table__.columns[column_name]

        assert isinstance(column.type, Uuid)


# ============================================================
# TEST 5: FILE SIZE TYPE
# ============================================================

def test_document_model_file_size_type():

    column = DocumentModel.__table__.columns["file_size_bytes"]

    assert isinstance(column.type, BigInteger)
    assert column.nullable is False


# ============================================================
# TEST 6: DOCUMENT METADATA COLUMN TYPES
# ============================================================

def test_document_model_metadata_types():

    string_columns = [
        "document_type",
        "original_filename",
        "mime_type",
        "storage_key",
        "checksum_sha256",
        "status",
    ]

    for column_name in string_columns:

        column = DocumentModel.__table__.columns[column_name]

        assert isinstance(column.type, String)


# ============================================================
# TEST 7: TIMESTAMP TYPES
# ============================================================

def test_document_model_timestamp_types():

    timestamp_columns = [
        "created_at",
        "updated_at",
        "archived_at",
        "deleted_at",
    ]

    for column_name in timestamp_columns:

        column = DocumentModel.__table__.columns[column_name]

        assert isinstance(column.type, DateTime)
        assert column.type.timezone is True


# ============================================================
# TEST 8: REQUIRED COLUMNS ARE NOT NULL
# ============================================================

def test_document_model_required_fields():

    required_columns = [
        "id",
        "organization_id",
        "uploaded_by_membership_id",
        "document_type",
        "original_filename",
        "mime_type",
        "file_size_bytes",
        "storage_key",
        "checksum_sha256",
        "status",
        "created_at",
        "updated_at",
    ]

    for column_name in required_columns:

        column = DocumentModel.__table__.columns[column_name]

        assert column.nullable is False


# ============================================================
# TEST 9: OPTIONAL ARCHIVAL AND DELETION FIELDS
# ============================================================

def test_document_model_optional_fields():

    optional_columns = [
        "archived_at",
        "deleted_at",
        "deleted_by_membership_id",
    ]

    for column_name in optional_columns:

        column = DocumentModel.__table__.columns[column_name]

        assert column.nullable is True


# ============================================================
# TEST 10: DOCUMENT STATUS DEFAULT
# ============================================================

def test_document_model_status_default():

    column = DocumentModel.__table__.columns["status"]

    assert column.default.arg == "ACTIVE"
    assert column.server_default is not None


# ============================================================
# TEST 11: DATABASE CHECK CONSTRAINTS
# ============================================================

def test_document_model_check_constraints():

    constraints = {
        constraint.name
        for constraint in DocumentModel.__table__.constraints
    }

    expected_constraints = {
        "ck_documents_file_size_non_negative",
        "ck_documents_status",
        "ck_documents_checksum_length",
        "ck_documents_archived_timestamp",
        "ck_documents_deleted_metadata",
    }

    assert expected_constraints.issubset(constraints)


# ============================================================
# TEST 12: ORGANIZATION FOREIGN KEY
# ============================================================

def test_document_model_organization_foreign_key():

    foreign_keys = {
        foreign_key.target_fullname
        for foreign_key in DocumentModel.__table__.foreign_keys
    }

    assert "organization.id" in foreign_keys


# ============================================================
# TEST 13: MEMBERSHIP FOREIGN KEYS
# ============================================================

def test_document_model_membership_foreign_keys():

    foreign_keys = {
        foreign_key.target_fullname
        for foreign_key in DocumentModel.__table__.foreign_keys
    }

    assert "membership.id" in foreign_keys
    assert "membership.organization_id" in foreign_keys


# ============================================================
# TEST 14: UNIQUE STORAGE KEY
# ============================================================

def test_document_model_storage_key_unique():

    constraints = DocumentModel.__table__.constraints

    assert any(
        constraint.name == "uq_documents_storage_key"
        for constraint in constraints
    )


# ============================================================
# TEST 15: DATABASE INDEXES
# ============================================================

def test_document_model_indexes():

    indexes = {
        index.name
        for index in DocumentModel.__table__.indexes
    }

    expected_indexes = {
        "ix_documents_organization_id",
        "ix_documents_uploaded_by_membership_id",
        "ix_documents_status",
        "ix_documents_organization_status",
    }

    assert expected_indexes.issubset(indexes)


# ============================================================
# TEST 16: ORM RELATIONSHIPS
# ============================================================

def test_document_model_relationships():

    relationships = DocumentModel.__mapper__.relationships

    assert "organization" in relationships
    assert "uploaded_by_membership" in relationships
    assert "deleted_by_membership" in relationships
