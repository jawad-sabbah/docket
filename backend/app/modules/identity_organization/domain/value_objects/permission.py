from enum import Enum


class Permission(str, Enum):
    INVITE_MEMBERS = "member.invite"
    ASSIGN_ROLES = "member.assign_role"
    MANAGE_WORKSPACE = "organization.manage_workspace"

    UPLOAD_DOCUMENT = "document.upload"
    VIEW_DOCUMENT = "document.view"
    UPDATE_DOCUMENT = "document.update"
    SEARCH_DOCUMENTS = "document.search"

    REVIEW_INVOICE = "invoice.review"
    VERIFY_INVOICE = "invoice.verify"

    USE_AI_ASSISTANT = "ai.assistant.use"
    VIEW_REPORTS = "report.view"
