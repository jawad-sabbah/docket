from enum import Enum


class ResourceAction(str, Enum):
    VIEW = "view"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    ARCHIVE = "archive"
    REVIEW = "review"
    VERIFY = "verify"
