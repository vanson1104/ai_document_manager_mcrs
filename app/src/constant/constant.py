from enum import Enum


class Status(Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"

class Role(Enum):
    USER = "user"
    CHATBOT = "assistant"
    SYSTEM = "system"

class ChunkMethod(Enum):
    PARAGRAPH = "paragraph"
    HIERARCHICAL = "hierarchical"