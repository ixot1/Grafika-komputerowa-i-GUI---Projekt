from PySide6.QtWidgets import QToolBar, QButtonGroup, QToolButton
from PySide6.QtGui import QAction, QIcon, QKeySequence, QShortcut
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
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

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

            btn.clicked.connect(lambda checked, t=tool_type, k=loc_key: self.on_tool_selected(t, k))
            self.button_group.addButton(btn)
            self.addWidget(btn)

    def on_tool_selected(self, tool_type: ToolType, loc_key: str):
        self.tool_manager.set_tool(tool_type)
        self.tool_changed.emit(self.loc.get(loc_key))
