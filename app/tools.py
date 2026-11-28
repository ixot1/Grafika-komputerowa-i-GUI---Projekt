from enum import Enum, auto


class ToolType(Enum):
    SELECT = auto()
    PENCIL = auto()
    ERASER = auto()
    RECTANGLE = auto()
    BUCKET = auto()
    STAMP = auto()
    PAN = auto()
    ADD_OBJECT = auto()


class ToolManager:
    def __init__(self):
        self.active_tool: ToolType = ToolType.PENCIL
        self.clipboard_stamp: list = []

    def set_tool(self, tool: ToolType):
        self.active_tool = tool
