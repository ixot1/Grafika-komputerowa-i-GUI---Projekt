from PySide6.QtWidgets import QToolBar, QButtonGroup, QToolButton
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtCore import Signal
from app.tools import ToolManager, ToolType
from app.localization import LocalizationManager


class EditorToolBar(QToolBar):
    # Nazwa wybranego narzędzia (dla paska stanu)
    tool_changed = Signal(str)

    def __init__(self, tool_manager: ToolManager, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.tool_manager = tool_manager
        self.loc = loc
        # Grupa sprawia, że wciśnięty może być tylko jeden przycisk naraz
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        self.button_group.buttonClicked.connect(self.on_tool_selected)
        # Przycisk -> (narzędzie, klucz tłumaczenia jego nazwy)
        self.button_tools = {}

        self.init_tools()

    def init_tools(self):
        # (narzędzie, ikona, klucz tłumaczenia, skrót klawiszowy)
        tools = [
            (ToolType.SELECT, "🔍", "tool_select", "V"),
            (ToolType.PENCIL, "✏️", "tool_pencil", "B"),
            (ToolType.ERASER, "🧹", "tool_eraser", "E"),
            (ToolType.RECTANGLE, "⬛", "tool_rect", "U"),
            (ToolType.BUCKET, "🪣", "tool_bucket", "G"),
            (ToolType.STAMP, "🔖", "tool_stamp", "S"),
            (ToolType.PAN, "✋", "tool_pan", "H"),
            (ToolType.ADD_OBJECT, "📦", "tool_add_obj", "")
        ]

        for tool_type, icon_text, loc_key, shortcut in tools:
            btn = QToolButton(self)
            btn.setText(f"{icon_text} {self.loc.get(loc_key)}")
            btn.setCheckable(True)
            tooltip = self.loc.get(loc_key)
            if tool_type == ToolType.STAMP:
                tooltip = self.loc.get("tool_stamp_tip")
            if shortcut:
                # Skrót "klika" przycisk, więc działa tak samo jak wybór myszą.
                # QShortcut (a nie btn.setShortcut) działa też wtedy, gdy przycisk nie zmieścił się na pasku.
                QShortcut(QKeySequence(shortcut), self, btn.click)
                tooltip = f"{tooltip} ({shortcut})"
            btn.setToolTip(tooltip)

            if tool_type == self.tool_manager.active_tool:
                btn.setChecked(True)

            self.button_tools[btn] = (tool_type, loc_key)
            self.button_group.addButton(btn)
            self.addWidget(btn)

    def select_tool(self, tool_type: ToolType):
        """Wybiera narzędzie z kodu tak, jakby użytkownik kliknął jego przycisk."""
        for btn, (button_tool, _) in self.button_tools.items():
            if button_tool == tool_type:
                btn.click()

    def on_tool_selected(self, btn: QToolButton):
        tool_type, loc_key = self.button_tools[btn]
        self.tool_manager.set_tool(tool_type)
        self.tool_changed.emit(self.loc.get(loc_key))
