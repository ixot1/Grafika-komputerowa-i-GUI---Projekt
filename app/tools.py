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
        # Wzór stempla: lista wierszy z numerami kafelków (-1 = puste pole)
        self.clipboard_stamp: list = []

    def set_tool(self, tool: ToolType):
        self.active_tool = tool


def pattern_from_tileset_rect(cols: int, x1: int, y1: int, x2: int, y2: int) -> list:
    """Zamienia prostokąt zaznaczony w palecie (kolumny x1..x2, wiersze y1..y2) na wzór z numerami kafelków.
    Kafelki są numerowane wierszami, więc kafelek w kolumnie c i wierszu r ma numer r * cols + c."""
    pattern = []
    for r in range(y1, y2 + 1):
        row = []
        for c in range(x1, x2 + 1):
            row.append(r * cols + c)
        pattern.append(row)
    return pattern


def is_pattern_empty(pattern: list) -> bool:
    """Zwraca True, jeśli we wzorze stempla nie ma żadnego kafelka (same -1 albo brak wierszy)."""
    for row in pattern:
        for tile_id in row:
            if tile_id >= 0:
                return False
    return True
