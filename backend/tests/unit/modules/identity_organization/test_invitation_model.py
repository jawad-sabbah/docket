from sqlalchemy import Text, UniqueConstraint

from app.modules.identity_organization.infrastructure.persistence.models.invitation_model import (
    Invitation as InvitationModel,
)

# ============================================================
# TEST 1: INVITATION TABLE NAME
# ============================================================


def test_invitation_table_name():

    assert InvitationModel.__tablename__ == "invitations"


# ============================================================
# TEST 2: REQUIRED DATABASE COLUMNS
# ============================================================


def test_invitation_model_columns():

    expected_columns = {
        "id",
        "organization_id",
        "invited_email",
        "invited_by_membership_id",
        "assigned_role",
        "token_hash",
        "status",
        "expires_at",
        "accepted_at",
        "revoked_at",
        "expired_at",
        "created_at",
        "updated_at",
    }

    actual_columns = set(InvitationModel.__table__.columns.keys())

    assert actual_columns == expected_columns


# ============================================================
# TEST 3: TOKEN HASH IS UNIQUE
# ============================================================


def test_invitation_token_hash_is_unique():

    constraints = [
        constraint
        for constraint in InvitationModel.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    unique_columns = [
        tuple(column.name for column in constraint.columns)
        for constraint in constraints
    ]

    assert ("token_hash",) in unique_columns


# ============================================================
# TEST 4: ORGANIZATION AND INVITER FOREIGN KEYS
# ============================================================


def test_invitation_foreign_keys():

    foreign_keys = {
        (
            foreign_key.parent.name,
            foreign_key.target_fullname,
        )
        for foreign_key in InvitationModel.__table__.foreign_keys
    }

    assert (
        "organization_id",
        "organization.id",
    ) in foreign_keys

    assert (
        "invited_by_membership_id",
        "membership.id",
    ) in foreign_keys


# ============================================================
# TEST 5: REQUIRED INDEXES EXIST
# ============================================================


def test_invitation_indexes():

    index_names = {index.name for index in InvitationModel.__table__.indexes}

    assert "ix_invitations_organization_id" in index_names
    assert "ix_invitations_invited_email" in index_names
    assert "ix_invitations_expires_at" in index_names
    assert "ix_invitations_organization_status" in index_names


# ============================================================
# TEST 6: TOKEN HASH USES TEXT
# ============================================================


def test_invitation_token_hash_uses_text():

    column = InvitationModel.__table__.columns["token_hash"]

    assert isinstance(column.type, Text)


# ============================================================
# TEST 7: INVITATION STATUS DEFAULT
# ============================================================


def test_invitation_status_default():

    column = InvitationModel.__table__.columns["status"]

    assert column.default.arg == "pending"

    assert column.server_default is not None


# ============================================================
# TEST 8: LIFECYCLE TIMESTAMPS NULLABILITY
# ============================================================


def test_invitation_lifecycle_timestamps_are_nullable():

    table = InvitationModel.__table__

    assert table.columns["accepted_at"].nullable is True
    assert table.columns["revoked_at"].nullable is True
    assert table.columns["expired_at"].nullable is True

    assert table.columns["created_at"].nullable is False
    assert table.columns["updated_at"].nullable is False


# ============================================================
# TEST 9: INVITATION REFERENCES MEMBERSHIP, NOT INVITEE USER
# ============================================================


def test_invitation_does_not_require_invitee_user():

    foreign_keys = {
        foreign_key.parent.name
        for foreign_key in InvitationModel.__table__.foreign_keys
    }

    assert "invited_by_membership_id" in foreign_keys

    assert "organization_id" in foreign_keys

    assert "invited_by_user_id" not in foreign_keys

    assert "invitee_user_id" not in foreign_keys


# ============================================================
# TEST 10: RAW TOKEN IS NOT A DATABASE COLUMN
# ============================================================


def test_raw_invitation_token_is_not_persisted():

    columns = set(InvitationModel.__table__.columns.keys())

    assert "token" not in columns
    assert "raw_token" not in columns
    assert "token_hash" in columns


# ============================================================
# TEST 11: UPDATED AT HAS AUTOMATIC DEFAULT
# ============================================================


def test_invitation_updated_at_default():

    column = InvitationModel.__table__.columns["updated_at"]

    assert column.server_default is not None
    assert column.onupdate is not None
