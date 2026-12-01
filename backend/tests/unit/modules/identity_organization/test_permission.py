import pytest

from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)


# TEST 1: All permission identifiers are defined
def test_permission_identifiers():

    assert Permission.INVITE_MEMBERS.value == "member.invite"
    assert Permission.ASSIGN_ROLES.value == "member.assign_role"
    assert Permission.MANAGE_WORKSPACE.value == "organization.manage_workspace"

    assert Permission.UPLOAD_DOCUMENT.value == "document.upload"
    assert Permission.VIEW_DOCUMENT.value == "document.view"
    assert Permission.UPDATE_DOCUMENT.value == "document.update"
    assert Permission.SEARCH_DOCUMENTS.value == "document.search"

    assert Permission.REVIEW_INVOICE.value == "invoice.review"
    assert Permission.VERIFY_INVOICE.value == "invoice.verify"

    assert Permission.USE_AI_ASSISTANT.value == "ai.assistant.use"
    assert Permission.VIEW_REPORTS.value == "report.view"


# TEST 2: Permission identifiers are unique
def test_permission_values_are_unique():

    values = [permission.value for permission in Permission]

    assert len(values) == len(set(values))


# TEST 3: Valid permission conversion
@pytest.mark.parametrize(
    "permission",
    [
        "member.invite",
        "member.assign_role",
        "organization.manage_workspace",
        "document.upload",
        "document.view",
        "document.update",
        "document.search",
        "invoice.review",
        "invoice.verify",
        "ai.assistant.use",
        "report.view",
    ],
)
def test_permission_from_string(permission):

    result = Permission(permission)

    assert isinstance(result, Permission)
    assert result.value == permission


# TEST 4: Invalid permissions are rejected
@pytest.mark.parametrize(
    "permission",
    [
        "invoice.delete",
        "document.download_all",
        "super_admin",
        "employee",
        "",
    ],
)
def test_invalid_permission(permission):

    with pytest.raises(ValueError):
        Permission(permission)


# TEST 5: Permission is a string enum
def test_permission_is_string_enum():

    assert isinstance(Permission.VERIFY_INVOICE, str)

    assert Permission.VERIFY_INVOICE == "invoice.verify"
