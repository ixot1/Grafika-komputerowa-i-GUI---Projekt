from PySide6.QtWidgets import QToolBar, QButtonGroup, QToolButton
from PySide6.QtGui import QAction, QIcon
from app.tools import ToolManager, ToolType
from app.localization import LocalizationManager


class EditorToolBar(QToolBar):
    def __init__(self, tool_manager: ToolManager, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.tool_manager = tool_manager
        self.loc = loc
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

        self.init_tools()

    def init_tools(self):
        tools = [
            (ToolType.SELECT, "🔍", "tool_select"),
            (ToolType.PENCIL, "✏️", "tool_pencil"),
            (ToolType.ERASER, "🧹", "tool_eraser"),
            (ToolType.RECTANGLE, "⬛", "tool_rect"),
            (ToolType.BUCKET, "🪣", "tool_bucket"),
            (ToolType.STAMP, "🔖", "tool_stamp"),
            (ToolType.PAN, "✋", "tool_pan"),
            (ToolType.ADD_OBJECT, "📦", "tool_add_obj")
        ]

        for tool_type, icon_text, loc_key in tools:
            btn = QToolButton(self)
            btn.setText(f"{icon_text} {self.loc.get(loc_key)}")
            btn.setCheckable(True)
            btn.setToolTip(self.loc.get(loc_key))
            if tool_type == ToolType.STAMP:
                btn.setToolTip(self.loc.get("tool_stamp_tip"))

            if tool_type == self.tool_manager.active_tool:
                btn.setChecked(True)

            btn.clicked.connect(lambda checked, t=tool_type: self.on_tool_selected(t))
            self.button_group.addButton(btn)
            self.addWidget(btn)

    def on_tool_selected(self, tool_type: ToolType):
        self.tool_manager.set_tool(tool_type)
