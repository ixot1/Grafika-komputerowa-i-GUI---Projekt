from PySide6.QtWidgets import QStatusBar, QLabel
from app.localization import LocalizationManager


class EditorStatusBar(QStatusBar):
    def __init__(self, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.loc = loc

        self.lbl_coords = QLabel(self.loc.get("status_coords", gx=0, gy=0))
        self.lbl_zoom = QLabel(self.loc.get("status_zoom", zoom=100))
        self.lbl_tool = QLabel(self.loc.get("status_tool", tool="Ołówek"))
        self.lbl_map_size = QLabel(self.loc.get("status_map_size", w=40, h=30, ts=32))
        self.lbl_saved = QLabel("Saved")

        self.addWidget(self.lbl_coords)
        self.addWidget(self.lbl_zoom)
        self.addWidget(self.lbl_tool)
        self.addWidget(self.lbl_map_size)
        self.addPermanentWidget(self.lbl_saved)

    def update_coords(self, gx: int, gy: int):
        self.lbl_coords.setText(self.loc.get("status_coords", gx=gx, gy=gy))

    def update_zoom(self, zoom: int):
        self.lbl_zoom.setText(self.loc.get("status_zoom", zoom=zoom))

    def update_tool(self, tool_name: str):
        self.lbl_tool.setText(self.loc.get("status_tool", tool=tool_name))

    def update_map_size(self, w: int, h: int, ts: int):
        self.lbl_map_size.setText(self.loc.get("status_map_size", w=w, h=h, ts=ts))
