from enum import Enum


class ResourceType(str, Enum):
    DOCUMENT = "document"
    INVOICE = "invoice"
