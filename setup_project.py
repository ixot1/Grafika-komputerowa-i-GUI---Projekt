import os

FILES = {}

# -----------------------------------------------------------------------------
# 1. requirements.txt
# -----------------------------------------------------------------------------
FILES["requirements.txt"] = """PySide6>=6.5.0
Pillow>=10.0.0
pytest>=7.0.0
"""

# -----------------------------------------------------------------------------
# 2. app/__init__.py
# -----------------------------------------------------------------------------
FILES["app/__init__.py"] = ""

# -----------------------------------------------------------------------------
# 3. app/map_model.py
# -----------------------------------------------------------------------------
FILES["app/map_model.py"] = '''import uuid
from typing import Dict, List, Optional, Any


class Layer:
    def __init__(self, layer_id: str, name: str, visible: bool = True, locked: bool = False):
        self.id = layer_id
        self.name = name
        self.visible = visible
        self.locked = locked

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "visible": self.visible,
            "locked": self.locked
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Layer':
        return cls(
            layer_id=data["id"],
            name=data["name"],
            visible=data.get("visible", True),
            locked=data.get("locked", False)
        )


class MapObject:
    def __init__(
        self,
        obj_id: Optional[str] = None,
        name: str = "Object",
        obj_type: str = "rect",
        x: float = 0.0,
        y: float = 0.0,
        width: float = 32.0,
        height: float = 32.0,
        rotation: float = 0.0,
        scale: float = 1.0,
        visible: bool = True,
        layer_id: str = "",
        color: str = "#3498db",
        image_path: str = ""
    ):
        self.id = obj_id if obj_id else str(uuid.uuid4())
        self.name = name
        self.type = obj_type
        self.x = float(x)
        self.y = float(y)
        self.width = float(width)
        self.height = float(height)
        self.rotation = float(rotation)
        self.scale = float(scale)
        self.visible = visible
        self.layer_id = layer_id
        self.color = color
        self.image_path = image_path

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "rotation": self.rotation,
            "scale": self.scale,
            "visible": self.visible,
            "layer_id": self.layer_id,
            "color": self.color,
            "image_path": self.image_path
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MapObject':
        return cls(
            obj_id=data["id"],
            name=data["name"],
            obj_type=data.get("type", "rect"),
            x=data.get("x", 0.0),
            y=data.get("y", 0.0),
            width=data.get("width", 32.0),
            height=data.get("height", 32.0),
            rotation=data.get("rotation", 0.0),
            scale=data.get("scale", 1.0),
            visible=data.get("visible", True),
            layer_id=data.get("layer_id", ""),
            color=data.get("color", "#3498db"),
            image_path=data.get("image_path", "")
        )


class MapModel:
    def __init__(self, name: str = "New Map", width: int = 40, height: int = 30, tile_size: int = 32):
        self.name = name
        self.width = width
        self.height = height
        self.tile_size = tile_size
        self.tileset_path: str = ""

        self.layers: List[Layer] = [
            Layer("layer_terrain", "Teren"),
            Layer("layer_objects", "Obiekty"),
            Layer("layer_decorations", "Dekoracje")
        ]
        self.active_layer_id: str = self.layers[0].id

        self.grid_data: Dict[str, List[List[int]]] = {}
        for layer in self.layers:
            self._init_layer_grid(layer.id)

        self.objects: List[MapObject] = []

    def _init_layer_grid(self, layer_id: str):
        self.grid_data[layer_id] = [[-1 for _ in range(self.width)] for _ in range(self.height)]

    def is_valid_coord(self, gx: int, gy: int) -> bool:
        return 0 <= gx < self.width and 0 <= gy < self.height

    def set_tile(self, layer_id: str, gx: int, gy: int, tile_id: int) -> bool:
        if not self.is_valid_coord(gx, gy):
            return False
        if layer_id not in self.grid_data:
            return False
        self.grid_data[layer_id][gy][gx] = tile_id
        return True

    def get_tile(self, layer_id: str, gx: int, gy: int) -> int:
        if not self.is_valid_coord(gx, gy) or layer_id not in self.grid_data:
            return -1
        return self.grid_data[layer_id][gy][gx]

    def add_layer(self, name: str) -> Layer:
        new_id = f"layer_{str(uuid.uuid4())[:8]}"
        layer = Layer(new_id, name)
        self.layers.append(layer)
        self._init_layer_grid(new_id)
        return layer

    def remove_layer(self, layer_id: str) -> bool:
        if len(self.layers) <= 1:
            return False
        self.layers = [l for l in self.layers if l.id != layer_id]
        if layer_id in self.grid_data:
            del self.grid_data[layer_id]
        if self.active_layer_id == layer_id:
            self.active_layer_id = self.layers[0].id
        return True

    def get_layer_by_id(self, layer_id: str) -> Optional[Layer]:
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        return None

    def add_object(self, obj: MapObject):
        if not obj.layer_id:
            obj.layer_id = self.active_layer_id
        self.objects.append(obj)

    def remove_object(self, obj_id: str):
        self.objects = [o for o in self.objects if o.id != obj_id]

    def get_object_by_id(self, obj_id: str) -> Optional[MapObject]:
        for o in self.objects:
            if o.id == obj_id:
                return o
        return None

    def resize_map(self, new_width: int, new_height: int, new_tile_size: int):
        old_w, old_h = self.width, self.height
        self.width = new_width
        self.height = new_height
        self.tile_size = new_tile_size

        for layer_id in list(self.grid_data.keys()):
            new_grid = [[-1 for _ in range(new_width)] for _ in range(new_height)]
            for gy in range(min(old_h, new_height)):
                for gx in range(min(old_w, new_width)):
                    new_grid[gy][gx] = self.grid_data[layer_id][gy][gx]
            self.grid_data[layer_id] = new_grid

    def flood_fill(self, layer_id: str, start_gx: int, start_gy: int, fill_tile_id: int) -> List[tuple[int, int, int]]:
        if not self.is_valid_coord(start_gx, start_gy):
            return []
        
        target_tile = self.get_tile(layer_id, start_gx, start_gy)
        if target_tile == fill_tile_id:
            return []

        changes = []
        queue = [(start_gx, start_gy)]
        visited = set()

        while queue:
            gx, gy = queue.pop(0)
            if (gx, gy) in visited:
                continue
            visited.add((gx, gy))

            if not self.is_valid_coord(gx, gy):
                continue

            current_tile = self.get_tile(layer_id, gx, gy)
            if current_tile == target_tile:
                changes.append((gx, gy, current_tile))
                self.grid_data[layer_id][gy][gx] = fill_tile_id

                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nx, ny = gx + dx, gy + dy
                    if (nx, ny) not in visited:
                        queue.append((nx, ny))

        return changes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": "1.0",
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "tile_size": self.tile_size,
            "tileset_path": self.tileset_path,
            "active_layer_id": self.active_layer_id,
            "layers": [l.to_dict() for l in self.layers],
            "grid_data": self.grid_data,
            "objects": [o.to_dict() for o in self.objects]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MapModel':
        model = cls(
            name=data.get("name", "Loaded Map"),
            width=data.get("width", 40),
            height=data.get("height", 30),
            tile_size=data.get("tile_size", 32)
        )
        model.tileset_path = data.get("tileset_path", "")
        model.layers = [Layer.from_dict(l) for l in data.get("layers", [])]
        model.active_layer_id = data.get("active_layer_id", model.layers[0].id if model.layers else "")
        model.grid_data = data.get("grid_data", {})
        model.objects = [MapObject.from_dict(o) for o in data.get("objects", [])]
        return model
'''

# -----------------------------------------------------------------------------
# 4. app/localization.py
# -----------------------------------------------------------------------------
FILES["app/localization.py"] = '''TRANSLATIONS = {
    "PL": {
        "app_title": "MapForge 2D — Edytor Map",
        "file": "Plik",
        "new_project": "Nowy projekt",
        "open_project": "Otwórz projekt",
        "save": "Zapisz",
        "save_as": "Zapisz jako...",
        "import_tileset": "Importuj tileset...",
        "import_tiled": "Importuj mapę Tiled (TMJ)...",
        "export_png": "Eksportuj do PNG...",
        "exit": "Zamknij",
        "edit": "Edycja",
        "undo": "Cofnij",
        "redo": "Ponów",
        "copy": "Kopiuj",
        "paste": "Wklej",
        "delete": "Usuń",
        "select_all": "Zaznacz wszystko",
        "view": "Widok",
        "zoom_in": "Przybliż",
        "zoom_out": "Oddal",
        "fit_window": "Dopasuj mapę do okna",
        "toggle_grid": "Pokaż/ukryj siatkę",
        "toggle_minimap": "Pokaż/ukryj minimapę",
        "tools": "Narzędzia",
        "layers": "Warstwy",
        "help": "Pomoc",
        "about": "O programie",
        "tool_select": "Zaznaczanie",
        "tool_pencil": "Ołówek",
        "tool_eraser": "Gumka",
        "tool_rect": "Prostokąt",
        "tool_bucket": "Wypełnianie",
        "tool_stamp": "Stempel",
        "tool_pan": "Przesuwanie widoku",
        "tool_add_obj": "Dodawanie obiektu",
        "tileset_palette": "Paleta Kafelków",
        "properties": "Właściwości",
        "layer_manager": "Zarządzanie Warstwami",
        "status_coords": "Kursor: ({gx}, {gy})",
        "status_zoom": "Powiększenie: {zoom}%",
        "status_tool": "Narzędzie: {tool}",
        "status_map_size": "Rozmiar: {w}x{h} ({ts}px)",
        "unsaved_changes": "Masz niezapisane zmiany. Czy chcesz zapisać projekt?",
        "layer_name": "Nazwa warstwy",
        "new_layer": "Nowa warstwa",
        "add_layer": "Dodaj warstwę",
        "remove_layer": "Usuń warstwę",
        "theme": "Motyw",
        "theme_dark": "Ciemny",
        "theme_light": "Jasny",
        "theme_contrast": "Wysoki kontrast",
        "language": "Język"
    },
    "EN": {
        "app_title": "MapForge 2D — Map Editor",
        "file": "File",
        "new_project": "New Project",
        "open_project": "Open Project",
        "save": "Save",
        "save_as": "Save As...",
        "import_tileset": "Import Tileset...",
        "import_tiled": "Import Tiled Map (TMJ)...",
        "export_png": "Export to PNG...",
        "exit": "Exit",
        "edit": "Edit",
        "undo": "Undo",
        "redo": "Redo",
        "copy": "Copy",
        "paste": "Paste",
        "delete": "Delete",
        "select_all": "Select All",
        "view": "View",
        "zoom_in": "Zoom In",
        "zoom_out": "Zoom Out",
        "fit_window": "Fit Map to Window",
        "toggle_grid": "Toggle Grid",
        "toggle_minimap": "Toggle Minimap",
        "tools": "Tools",
        "layers": "Layers",
        "help": "Help",
        "about": "About",
        "tool_select": "Selection",
        "tool_pencil": "Pencil",
        "tool_eraser": "Eraser",
        "tool_rect": "Rectangle",
        "tool_bucket": "Bucket Fill",
        "tool_stamp": "Stamp",
        "tool_pan": "Pan View",
        "tool_add_obj": "Add Object",
        "tileset_palette": "Tile Palette",
        "properties": "Properties",
        "layer_manager": "Layers",
        "status_coords": "Cursor: ({gx}, {gy})",
        "status_zoom": "Zoom: {zoom}%",
        "status_tool": "Tool: {tool}",
        "status_map_size": "Size: {w}x{h} ({ts}px)",
        "unsaved_changes": "You have unsaved changes. Do you want to save?",
        "layer_name": "Layer Name",
        "new_layer": "New Layer",
        "add_layer": "Add Layer",
        "remove_layer": "Remove Layer",
        "theme": "Theme",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "theme_contrast": "High Contrast",
        "language": "Language"
    }
}


class LocalizationManager:
    def __init__(self, current_lang: str = "PL"):
        self.lang = current_lang

    def get(self, key: str, **fmt) -> str:
        text = TRANSLATIONS.get(self.lang, {}).get(key, key)
        if fmt:
            text = text.format(**fmt)
        return text

    def set_language(self, lang: str):
        if lang in TRANSLATIONS:
            self.lang = lang
'''

# -----------------------------------------------------------------------------
# 5. app/themes.py
# -----------------------------------------------------------------------------
FILES["app/themes.py"] = '''DARK_THEME = """
QMainWindow, QDialog, QDockWidget {
    background-color: #1e1e1e;
    color: #cccccc;
}
QMenuBar, QMenu {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #3f3f46;
}
QMenuBar::item:selected, QMenu::item:selected {
    background-color: #094771;
    color: #ffffff;
}
QToolBar {
    background-color: #2d2d2d;
    border-bottom: 1px solid #3f3f46;
    spacing: 4px;
    padding: 2px;
}
QToolButton {
    background-color: #333333;
    color: #ffffff;
    border: 1px solid #454545;
    border-radius: 3px;
    padding: 5px;
}
QToolButton:checked, QToolButton:pressed {
    background-color: #007acc;
    border-color: #0098ff;
}
QDockWidget::title {
    background-color: #252526;
    padding: 6px;
    font-weight: bold;
    border-bottom: 1px solid #3f3f46;
}
QListWidget, QTableWidget, QTreeWidget, QLineEdit, QSpinBox, QComboBox {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #3f3f46;
}
QStatusBar {
    background-color: #007acc;
    color: #ffffff;
}
"""

LIGHT_THEME = """
QMainWindow, QDialog, QDockWidget {
    background-color: #f3f3f3;
    color: #222222;
}
QMenuBar, QMenu {
    background-color: #e5e5e5;
    color: #222222;
    border: 1px solid #cccccc;
}
QMenuBar::item:selected, QMenu::item:selected {
    background-color: #0078d7;
    color: #ffffff;
}
QToolBar {
    background-color: #e8e8e8;
    border-bottom: 1px solid #cccccc;
    spacing: 4px;
    padding: 2px;
}
QToolButton {
    background-color: #ffffff;
    color: #222222;
    border: 1px solid #cccccc;
    border-radius: 3px;
    padding: 5px;
}
QToolButton:checked, QToolButton:pressed {
    background-color: #0078d7;
    color: #ffffff;
}
QDockWidget::title {
    background-color: #e0e0e0;
    padding: 6px;
    font-weight: bold;
}
QListWidget, QTableWidget, QTreeWidget, QLineEdit, QSpinBox, QComboBox {
    background-color: #ffffff;
    color: #222222;
    border: 1px solid #cccccc;
}
QStatusBar {
    background-color: #0078d7;
    color: #ffffff;
}
"""

HIGH_CONTRAST_THEME = """
QMainWindow, QDialog, QDockWidget, QMenuBar, QMenu, QToolBar, QListWidget, QLineEdit, QSpinBox {
    background-color: #000000;
    color: #ffff00;
    border: 2px solid #ffff00;
}
QToolButton {
    background-color: #000000;
    color: #ffff00;
    border: 2px solid #ffff00;
    padding: 5px;
}
QToolButton:checked {
    background-color: #ffff00;
    color: #000000;
}
QStatusBar {
    background-color: #ffff00;
    color: #000000;
    font-weight: bold;
}
"""

def apply_theme(app, theme_name: str):
    if theme_name == "dark":
        app.setStyleSheet(DARK_THEME)
    elif theme_name == "light":
        app.setStyleSheet(LIGHT_THEME)
    elif theme_name == "contrast":
        app.setStyleSheet(HIGH_CONTRAST_THEME)
'''

# -----------------------------------------------------------------------------
# 6. app/settings.py
# -----------------------------------------------------------------------------
FILES["app/settings.py"] = '''import json
import os
from typing import Any, Dict


SETTINGS_FILE = "mapforge_settings.json"

DEFAULT_SETTINGS = {
    "theme": "dark",
    "language": "PL",
    "recent_files": [],
    "grid_visible": True,
    "minimap_visible": True
}

def load_settings() -> Dict[str, Any]:
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                res = DEFAULT_SETTINGS.copy()
                res.update(data)
                return res
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()

def save_settings(settings: Dict[str, Any]):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4)
    except Exception:
        pass
'''

# -----------------------------------------------------------------------------
# 7. app/commands.py
# -----------------------------------------------------------------------------
FILES["app/commands.py"] = '''from PySide6.QtGui import QUndoCommand
from app.map_model import MapModel, MapObject


class CommandPaintTiles(QUndoCommand):
    def __init__(self, map_model: MapModel, layer_id: str, changes: list, text="Paint Tiles"):
        super().__init__(text)
        self.map_model = map_model
        self.layer_id = layer_id
        self.changes = changes

    def redo(self):
        for gx, gy, _, new_tile in self.changes:
            self.map_model.set_tile(self.layer_id, gx, gy, new_tile)

    def undo(self):
        for gx, gy, old_tile, _ in self.changes:
            self.map_model.set_tile(self.layer_id, gx, gy, old_tile)


class CommandAddObject(QUndoCommand):
    def __init__(self, map_model: MapModel, map_obj: MapObject, text="Add Object"):
        super().__init__(text)
        self.map_model = map_model
        self.obj = map_obj

    def redo(self):
        self.map_model.add_object(self.obj)

    def undo(self):
        self.map_model.remove_object(self.obj.id)


class CommandRemoveObject(QUndoCommand):
    def __init__(self, map_model: MapModel, map_obj: MapObject, text="Remove Object"):
        super().__init__(text)
        self.map_model = map_model
        self.obj = map_obj

    def redo(self):
        self.map_model.remove_object(self.obj.id)

    def undo(self):
        self.map_model.add_object(self.obj)


class CommandModifyObjectProps(QUndoCommand):
    def __init__(self, map_model: MapModel, obj_id: str, old_props: dict, new_props: dict, text="Modify Object"):
        super().__init__(text)
        self.map_model = map_model
        self.obj_id = obj_id
        self.old_props = old_props
        self.new_props = new_props

    def _apply_props(self, props: dict):
        obj = self.map_model.get_object_by_id(self.obj_id)
        if obj:
            for k, v in props.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)

    def redo(self):
        self._apply_props(self.new_props)

    def undo(self):
        self._apply_props(self.old_props)
'''

# -----------------------------------------------------------------------------
# 8. app/tile_palette.py
# -----------------------------------------------------------------------------
FILES["app/tile_palette.py"] = '''from PySide6.QtWidgets import QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QComboBox, QPushButton, QFileDialog, QLabel, QHBoxLayout, QLineEdit
from PySide6.QtGui import QPixmap, QIcon, QPainter, QColor, QImage
from PySide6.QtCore import Qt, QSize, Signal
from typing import Optional
import os


def generate_fallback_tileset(tile_size: int = 32) -> QPixmap:
    cols, rows = 4, 4
    img = QImage(cols * tile_size, rows * tile_size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)

    colors = [
        QColor("#2ecc71"), QColor("#27ae60"), QColor("#3498db"), QColor("#2980b9"),
        QColor("#e67e22"), QColor("#d35400"), QColor("#e74c3c"), QColor("#c0392b"),
        QColor("#9b59b6"), QColor("#8e44ad"), QColor("#f1c40f"), QColor("#f39c12"),
        QColor("#95a5a6"), QColor("#7f8c8d"), QColor("#34495e"), QColor("#2c3e50")
    ]

    painter = QPainter(img)
    for i in range(16):
        r, c = i // cols, i % cols
        x, y = c * tile_size, r * tile_size
        painter.fillRect(x, y, tile_size, tile_size, colors[i])
        painter.setPen(QColor("#000000"))
        painter.drawRect(x, y, tile_size - 1, tile_size - 1)
        painter.drawText(x + 4, y + tile_size - 6, str(i))
    painter.end()

    return QPixmap.fromImage(img)


class TilePaletteWidget(QWidget):
    tile_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tile_size = 32
        self.tileset_pixmap: QPixmap = generate_fallback_tileset(self.tile_size)
        self.selected_tile_id: int = 0
        self.tiles_list: list[QPixmap] = []

        self.init_ui()
        self.reload_tileset()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        top_h = QHBoxLayout()
        self.btn_import = QPushButton("Import PNG")
        self.btn_import.clicked.connect(self.on_import_clicked)
        top_h.addWidget(self.btn_import)

        self.size_combo = QComboBox()
        self.size_combo.addItems(["16x16", "32x32", "64x64"])
        self.size_combo.setCurrentText("32x32")
        self.size_combo.currentTextChanged.connect(self.on_size_changed)
        top_h.addWidget(self.size_combo)
        layout.addLayout(top_h)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Szukaj / Filtr ID...")
        self.search_box.textChanged.connect(self.filter_tiles)
        layout.addWidget(self.search_box)

        self.list_widget = QListWidget()
        self.list_widget.setViewMode(QListWidget.ViewMode.IconMode)
        self.list_widget.setIconSize(QSize(48, 48))
        self.list_widget.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list_widget.setMovement(QListWidget.Movement.Static)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.list_widget)

    def on_size_changed(self, text: str):
        size = int(text.split("x")[0])
        self.tile_size = size
        self.reload_tileset()

    def on_import_clicked(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Import Tileset PNG", "", "Obrazy (*.png *.jpg *.jpeg)")
        if file_path:
            pm = QPixmap(file_path)
            if not pm.isNull():
                self.tileset_pixmap = pm
                self.reload_tileset()

    def reload_tileset(self):
        self.tiles_list.clear()
        self.list_widget.clear()

        if self.tileset_pixmap.isNull():
            return

        w = self.tileset_pixmap.width()
        h = self.tileset_pixmap.height()
        cols = w // self.tile_size
        rows = h // self.tile_size

        tile_id = 0
        for r in range(rows):
            for c in range(cols):
                rect = (c * self.tile_size, r * self.tile_size, self.tile_size, self.tile_size)
                tile_pm = self.tileset_pixmap.copy(*rect)
                self.tiles_list.append(tile_pm)

                item = QListWidgetItem(f"ID: {tile_id}")
                item.setIcon(QIcon(tile_pm))
                item.setData(Qt.ItemDataRole.UserRole, tile_id)
                self.list_widget.addItem(item)
                tile_id += 1

        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
            self.selected_tile_id = 0
            self.tile_selected.emit(0)

    def filter_tiles(self, text: str):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    def on_item_clicked(self, item: QListWidgetItem):
        self.selected_tile_id = item.data(Qt.ItemDataRole.UserRole)
        self.tile_selected.emit(self.selected_tile_id)

    def get_tile_pixmap(self, tile_id: int) -> Optional[QPixmap]:
        if 0 <= tile_id < len(self.tiles_list):
            return self.tiles_list[tile_id]
        return None
'''

# -----------------------------------------------------------------------------
# 9. app/properties_panel.py
# -----------------------------------------------------------------------------
FILES["app/properties_panel.py"] = '''from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFormLayout, QLineEdit, QDoubleSpinBox, QCheckBox, QComboBox, QPushButton, QColorDialog
from PySide6.QtCore import Signal
from app.map_model import MapModel, MapObject
from typing import Optional


class PropertiesPanelWidget(QWidget):
    property_changed = Signal()

    def __init__(self, map_model: MapModel, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.current_object: Optional[MapObject] = None
        self.init_ui()

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(4, 4, 4, 4)

        self.title_label = QLabel("<b>Właściwości Mapy</b>")
        self.main_layout.addWidget(self.title_label)

        self.form_layout = QFormLayout()
        self.main_layout.addLayout(self.form_layout)
        self.main_layout.addStretch()

        self.show_map_properties()

    def show_map_properties(self):
        self.current_object = None
        self._clear_form()
        self.title_label.setText("<b>Właściwości Mapy</b>")

        self.form_layout.addRow("Nazwa:", QLabel(self.map_model.name))
        self.form_layout.addRow("Szerokość (grid):", QLabel(str(self.map_model.width)))
        self.form_layout.addRow("Wysokość (grid):", QLabel(str(self.map_model.height)))
        self.form_layout.addRow("Kafel (px):", QLabel(str(self.map_model.tile_size)))

    def show_object_properties(self, map_obj: MapObject):
        self.current_object = map_obj
        self._clear_form()
        self.title_label.setText(f"<b>Obiekt: {map_obj.name}</b>")

        self.txt_name = QLineEdit(map_obj.name)
        self.txt_name.editingFinished.connect(self._on_update_obj)

        self.spn_x = QDoubleSpinBox()
        self.spn_x.setRange(-9999, 9999)
        self.spn_x.setValue(map_obj.x)
        self.spn_x.valueChanged.connect(self._on_update_obj)

        self.spn_y = QDoubleSpinBox()
        self.spn_y.setRange(-9999, 9999)
        self.spn_y.setValue(map_obj.y)
        self.spn_y.valueChanged.connect(self._on_update_obj)

        self.spn_w = QDoubleSpinBox()
        self.spn_w.setRange(1, 9999)
        self.spn_w.setValue(map_obj.width)
        self.spn_w.valueChanged.connect(self._on_update_obj)

        self.spn_h = QDoubleSpinBox()
        self.spn_h.setRange(1, 9999)
        self.spn_h.setValue(map_obj.height)
        self.spn_h.valueChanged.connect(self._on_update_obj)

        self.spn_rot = QDoubleSpinBox()
        self.spn_rot.setRange(0, 360)
        self.spn_rot.setValue(map_obj.rotation)
        self.spn_rot.valueChanged.connect(self._on_update_obj)

        self.chk_vis = QCheckBox()
        self.chk_vis.setChecked(map_obj.visible)
        self.chk_vis.toggled.connect(self._on_update_obj)

        self.form_layout.addRow("Nazwa:", self.txt_name)
        self.form_layout.addRow("Poz X (px):", self.spn_x)
        self.form_layout.addRow("Poz Y (px):", self.spn_y)
        self.form_layout.addRow("Szerokość:", self.spn_w)
        self.form_layout.addRow("Wysokość:", self.spn_h)
        self.form_layout.addRow("Obrót (deg):", self.spn_rot)
        self.form_layout.addRow("Widoczny:", self.chk_vis)

    def _clear_form(self):
        while self.form_layout.count():
            item = self.form_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _on_update_obj(self):
        if not self.current_object:
            return
        self.current_object.name = self.txt_name.text()
        self.current_object.x = self.spn_x.value()
        self.current_object.y = self.spn_y.value()
        self.current_object.width = self.spn_w.value()
        self.current_object.height = self.spn_h.value()
        self.current_object.rotation = self.spn_rot.value()
        self.current_object.visible = self.chk_vis.isChecked()
        self.property_changed.emit()
'''

# -----------------------------------------------------------------------------
# 10. app/layers_panel.py
# -----------------------------------------------------------------------------
FILES["app/layers_panel.py"] = '''from PySide6.QtWidgets import QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout, QInputDialog, QMessageBox
from PySide6.QtCore import Signal, Qt
from app.map_model import MapModel, Layer


class LayersPanelWidget(QWidget):
    layer_changed = Signal()

    def __init__(self, map_model: MapModel, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.init_ui()
        self.refresh_layers()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        btn_box = QHBoxLayout()
        self.btn_add = QPushButton("+ Dodaj")
        self.btn_add.clicked.connect(self.on_add_layer)
        self.btn_rem = QPushButton("- Usuń")
        self.btn_rem.clicked.connect(self.on_remove_layer)

        btn_box.addWidget(self.btn_add)
        btn_box.addWidget(self.btn_rem)
        layout.addLayout(btn_box)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.list_widget)

    def refresh_layers(self):
        self.list_widget.clear()
        for layer in reversed(self.map_model.layers):
            vis_icon = "👁" if layer.visible else "🙈"
            lock_icon = "🔒" if layer.locked else "🔓"
            item = QListWidgetItem(f"{vis_icon} {lock_icon} {layer.name}")
            item.setData(Qt.ItemDataRole.UserRole, layer.id)
            self.list_widget.addItem(item)

            if layer.id == self.map_model.active_layer_id:
                self.list_widget.setCurrentItem(item)

    def on_item_clicked(self, item: QListWidgetItem):
        layer_id = item.data(Qt.ItemDataRole.UserRole)
        self.map_model.active_layer_id = layer_id
        self.layer_changed.emit()

    def on_add_layer(self):
        name, ok = QInputDialog.getText(self, "Nowa warstwa", "Podaj nazwę warstwy:")
        if ok and name:
            self.map_model.add_layer(name)
            self.refresh_layers()
            self.layer_changed.emit()

    def on_remove_layer(self):
        if len(self.map_model.layers) <= 1:
            QMessageBox.warning(self, "Błąd", "Nie można usunąć jedynej warstwy!")
            return

        layer = self.map_model.get_layer_by_id(self.map_model.active_layer_id)
        if layer:
            self.map_model.remove_layer(layer.id)
            self.refresh_layers()
            self.layer_changed.emit()
'''

# -----------------------------------------------------------------------------
# 11. app/tools.py
# -----------------------------------------------------------------------------
FILES["app/tools.py"] = '''from enum import Enum, auto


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
'''

# -----------------------------------------------------------------------------
# 12. app/canvas.py
# -----------------------------------------------------------------------------
FILES["app/canvas.py"] = '''from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsPixmapItem, QGraphicsItem
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QMouseEvent, QWheelEvent, QTransform
from PySide6.QtCore import Qt, Signal, QRectF
from app.map_model import MapModel, MapObject
from app.tools import ToolManager, ToolType
from app.tile_palette import TilePaletteWidget


class CanvasView(QGraphicsView):
    cursor_moved = Signal(int, int)
    zoom_changed = Signal(int)
    object_selected = Signal(object)
    map_modified = Signal(list)

    def __init__(self, map_model: MapModel, tool_manager: ToolManager, palette: TilePaletteWidget, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.tool_manager = tool_manager
        self.palette = palette

        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)

        self.zoom_level: float = 1.0
        self.grid_visible: bool = True
        self.is_panning: bool = False
        self.pan_start_pos = None

        self.drag_start_grid = None
        self.preview_rect_item = None
        self.hover_rect_item = None

        self.current_stroke_changes = []

        self.setMouseTracking(True)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self.redraw_scene()

    def redraw_scene(self):
        self.scene.clear()
        ts = self.map_model.tile_size
        mw_px = self.map_model.width * ts
        mh_px = self.map_model.height * ts

        self.scene.setSceneRect(0, 0, mw_px, mh_px)

        bg = self.scene.addRect(0, 0, mw_px, mh_px, QPen(Qt.PenStyle.NoPen), QBrush(QColor("#1e1e1e")))
        bg.setZValue(-100)

        for layer in self.map_model.layers:
            if not layer.visible:
                continue
            grid = self.map_model.grid_data.get(layer.id, [])
            for gy in range(self.map_model.height):
                for gx in range(self.map_model.width):
                    tile_id = grid[gy][gx]
                    if tile_id >= 0:
                        pm = self.palette.get_tile_pixmap(tile_id)
                        if pm:
                            pix_item = self.scene.addPixmap(pm)
                            pix_item.setPos(gx * ts, gy * ts)

        for obj in self.map_model.objects:
            if not obj.visible:
                continue
            item = QGraphicsRectItem(0, 0, obj.width, obj.height)
            item.setPos(obj.x, obj.y)
            item.setRotation(obj.rotation)
            item.setPen(QPen(QColor("#ffffff"), 2))
            item.setBrush(QBrush(QColor(obj.color)))
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
            item.setData(0, obj.id)
            self.scene.addItem(item)

        if self.grid_visible:
            grid_pen = QPen(QColor(255, 255, 255, 40), 1)
            for x in range(0, mw_px + 1, ts):
                self.scene.addLine(x, 0, x, mh_px, grid_pen)
            for y in range(0, mh_px + 1, ts):
                self.scene.addLine(0, y, mw_px, y, grid_pen)

        self.hover_rect_item = self.scene.addRect(0, 0, ts, ts, QPen(QColor(255, 255, 0, 180), 2))
        self.hover_rect_item.setZValue(1000)

    def mouseMoveEvent(self, event: QMouseEvent):
        super().mouseMoveEvent(event)
        scene_pos = self.mapToScene(event.pos())
        ts = self.map_model.tile_size

        gx = int(scene_pos.x() // ts)
        gy = int(scene_pos.y() // ts)

        if self.map_model.is_valid_coord(gx, gy):
            self.cursor_moved.emit(gx, gy)
            if self.hover_rect_item:
                self.hover_rect_item.setPos(gx * ts, gy * ts)

        if self.is_panning and self.pan_start_pos:
            delta = event.pos() - self.pan_start_pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            self.pan_start_pos = event.pos()
            return

        if event.buttons() & Qt.MouseButton.LeftButton:
            tool = self.tool_manager.active_tool
            if tool == ToolType.PENCIL:
                self._apply_tile_at(gx, gy, self.palette.selected_tile_id)
            elif tool == ToolType.ERASER:
                self._apply_tile_at(gx, gy, -1)
            elif tool == ToolType.RECTANGLE and self.drag_start_grid:
                sx, sy = self.drag_start_grid
                x1, x2 = min(sx, gx), max(sx, gx)
                y1, y2 = min(sy, gy), max(sy, gy)
                if self.preview_rect_item:
                    self.scene.removeItem(self.preview_rect_item)
                self.preview_rect_item = self.scene.addRect(
                    x1 * ts, y1 * ts, (x2 - x1 + 1) * ts, (y2 - y1 + 1) * ts,
                    QPen(QColor(0, 255, 255, 200), 2), QBrush(QColor(0, 255, 255, 50))
                )

    def mousePressEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())
        ts = self.map_model.tile_size
        gx = int(scene_pos.x() // ts)
        gy = int(scene_pos.y() // ts)

        if event.button() == Qt.MouseButton.MiddleButton or self.tool_manager.active_tool == ToolType.PAN:
            self.is_panning = True
            self.pan_start_pos = event.pos()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            layer = self.map_model.get_layer_by_id(self.map_model.active_layer_id)
            if layer and (layer.locked or not layer.visible):
                super().mousePressEvent(event)
                return

            tool = self.tool_manager.active_tool
            self.current_stroke_changes = []

            if tool == ToolType.PENCIL:
                self._apply_tile_at(gx, gy, self.palette.selected_tile_id)
            elif tool == ToolType.ERASER:
                self._apply_tile_at(gx, gy, -1)
            elif tool == ToolType.RECTANGLE:
                self.drag_start_grid = (gx, gy)
            elif tool == ToolType.BUCKET:
                changes = self.map_model.flood_fill(self.map_model.active_layer_id, gx, gy, self.palette.selected_tile_id)
                if changes:
                    full_changes = [(c[0], c[1], c[2], self.palette.selected_tile_id) for c in changes]
                    self.map_modified.emit(full_changes)
                    self.redraw_scene()
            elif tool == ToolType.ADD_OBJECT:
                new_obj = MapObject(name="Obiekt", x=scene_pos.x(), y=scene_pos.y(), layer_id=self.map_model.active_layer_id)
                self.map_model.add_object(new_obj)
                self.redraw_scene()
                self.object_selected.emit(new_obj)

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.MiddleButton or self.tool_manager.active_tool == ToolType.PAN:
            self.is_panning = False

        if event.button() == Qt.MouseButton.LeftButton:
            tool = self.tool_manager.active_tool
            if tool in (ToolType.PENCIL, ToolType.ERASER) and self.current_stroke_changes:
                self.map_modified.emit(self.current_stroke_changes)
                self.current_stroke_changes = []

            elif tool == ToolType.RECTANGLE and self.drag_start_grid:
                scene_pos = self.mapToScene(event.pos())
                ts = self.map_model.tile_size
                gx = int(scene_pos.x() // ts)
                gy = int(scene_pos.y() // ts)
                sx, sy = self.drag_start_grid

                x1, x2 = min(sx, gx), max(sx, gx)
                y1, y2 = min(sy, gy), max(sy, gy)

                rect_changes = []
                for ry in range(y1, y2 + 1):
                    for rx in range(x1, x2 + 1):
                        if self.map_model.is_valid_coord(rx, ry):
                            old_t = self.map_model.get_tile(self.map_model.active_layer_id, rx, ry)
                            new_t = self.palette.selected_tile_id
                            rect_changes.append((rx, ry, old_t, new_t))
                            self.map_model.set_tile(self.map_model.active_layer_id, rx, ry, new_t)

                if self.preview_rect_item:
                    self.scene.removeItem(self.preview_rect_item)
                    self.preview_rect_item = None

                self.drag_start_grid = None
                if rect_changes:
                    self.map_modified.emit(rect_changes)
                    self.redraw_scene()

    def _apply_tile_at(self, gx: int, gy: int, tile_id: int):
        if not self.map_model.is_valid_coord(gx, gy):
            return
        old_tile = self.map_model.get_tile(self.map_model.active_layer_id, gx, gy)
        if old_tile != tile_id:
            self.map_model.set_tile(self.map_model.active_layer_id, gx, gy, tile_id)
            self.current_stroke_changes.append((gx, gy, old_tile, tile_id))
            self.redraw_scene()

    def wheelEvent(self, event: QWheelEvent):
        angle = event.angleDelta().y()
        factor = 1.15 if angle > 0 else 0.85
        self.zoom_level *= factor
        self.scale(factor, factor)
        self.zoom_changed.emit(int(self.zoom_level * 100))
'''

# -----------------------------------------------------------------------------
# 13. app/toolbar.py
# -----------------------------------------------------------------------------
FILES["app/toolbar.py"] = '''from PySide6.QtWidgets import QToolBar, QButtonGroup, QToolButton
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
            (ToolType.PAN, "✋", "tool_pan"),
            (ToolType.ADD_OBJECT, "📦", "tool_add_obj")
        ]

        for tool_type, icon_text, loc_key in tools:
            btn = QToolButton(self)
            btn.setText(f"{icon_text} {self.loc.get(loc_key)}")
            btn.setCheckable(True)
            btn.setToolTip(self.loc.get(loc_key))

            if tool_type == self.tool_manager.active_tool:
                btn.setChecked(True)

            btn.clicked.connect(lambda checked, t=tool_type: self.on_tool_selected(t))
            self.button_group.addButton(btn)
            self.addWidget(btn)

    def on_tool_selected(self, tool_type: ToolType):
        self.tool_manager.set_tool(tool_type)
'''

# -----------------------------------------------------------------------------
# 14. app/status_bar.py
# -----------------------------------------------------------------------------
FILES["app/status_bar.py"] = '''from PySide6.QtWidgets import QStatusBar, QLabel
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
'''

# -----------------------------------------------------------------------------
# 15. app/project_io.py
# -----------------------------------------------------------------------------
FILES["app/project_io.py"] = '''import json
from app.map_model import MapModel


def save_project_to_json(map_model: MapModel, file_path: str) -> bool:
    try:
        data = map_model.to_dict()
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving project: {e}")
        return False


def load_project_from_json(file_path: str) -> MapModel:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return MapModel.from_dict(data)
'''

# -----------------------------------------------------------------------------
# 16. app/image_export.py
# -----------------------------------------------------------------------------
FILES["app/image_export.py"] = '''from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import Qt
from app.map_model import MapModel
from app.tile_palette import TilePaletteWidget


def export_map_to_png(map_model: MapModel, palette: TilePaletteWidget, file_path: str) -> bool:
    ts = map_model.tile_size
    img_w = map_model.width * ts
    img_h = map_model.height * ts

    img = QImage(img_w, img_h, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    for layer in map_model.layers:
        if not layer.visible:
            continue
        grid = map_model.grid_data.get(layer.id, [])
        for gy in range(map_model.height):
            for gx in range(map_model.width):
                tile_id = grid[gy][gx]
                if tile_id >= 0:
                    pm = palette.get_tile_pixmap(tile_id)
                    if pm:
                        painter.drawPixmap(gx * ts, gy * ts, pm)

    for obj in map_model.objects:
        if not obj.visible:
            continue
        painter.fillRect(int(obj.x), int(obj.y), int(obj.width), int(obj.height), QColor(obj.color))

    painter.end()

    return img.save(file_path, "PNG")
'''

# -----------------------------------------------------------------------------
# 17. app/tiled_import.py
# -----------------------------------------------------------------------------
FILES["app/tiled_import.py"] = '''import json
from app.map_model import MapModel, Layer


def import_tiled_tmj(file_path: str) -> MapModel:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    width = data.get("width", 40)
    height = data.get("height", 30)
    tile_size = data.get("tilewidth", 32)
    map_name = file_path.split("/")[-1].replace(".tmj", "").replace(".json", "")

    model = MapModel(name=map_name, width=width, height=height, tile_size=tile_size)
    model.layers.clear()
    model.grid_data.clear()

    raw_layers = data.get("layers", [])
    for idx, r_layer in enumerate(raw_layers):
        if r_layer.get("type") == "tilelayer":
            layer_id = f"tiled_layer_{idx}"
            layer_name = r_layer.get("name", f"Layer {idx}")
            visible = r_layer.get("visible", True)
            
            layer = Layer(layer_id, layer_name, visible=visible)
            model.layers.append(layer)

            raw_data = r_layer.get("data", [])
            grid_2d = []
            for gy in range(height):
                row = []
                for gx in range(width):
                    val = raw_data[gy * width + gx] - 1
                    row.append(val if val >= 0 else -1)
                grid_2d.append(row)
            model.grid_data[layer_id] = grid_2d

    if model.layers:
        model.active_layer_id = model.layers[0].id

    return model
'''

# -----------------------------------------------------------------------------
# 18. app/main_window.py
# -----------------------------------------------------------------------------
FILES["app/main_window.py"] = '''from PySide6.QtWidgets import (QMainWindow, QDockWidget, QFileDialog, QMessageBox, QInputDialog, QApplication)
from PySide6.QtGui import QAction, QKeySequence, QUndoStack
from PySide6.QtCore import Qt

from app.map_model import MapModel
from app.canvas import CanvasView
from app.tile_palette import TilePaletteWidget
from app.properties_panel import PropertiesPanelWidget
from app.layers_panel import LayersPanelWidget
from app.toolbar import EditorToolBar
from app.status_bar import EditorStatusBar
from app.tools import ToolManager, ToolType
from app.localization import LocalizationManager
from app.settings import load_settings, save_settings
from app.themes import apply_theme
from app.project_io import save_project_to_json, load_project_from_json
from app.image_export import export_map_to_png
from app.tiled_import import import_tiled_tmj
from app.commands import CommandPaintTiles


class MapForgeMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.loc = LocalizationManager(self.settings.get("language", "PL"))
        self.undo_stack = QUndoStack(self)

        self.map_model = MapModel()
        self.tool_manager = ToolManager()

        self.init_ui()
        apply_theme(QApplication.instance(), self.settings.get("theme", "dark"))

    def init_ui(self):
        self.setWindowTitle(self.loc.get("app_title"))
        self.resize(1280, 800)

        self.palette_widget = TilePaletteWidget(self)

        self.canvas_view = CanvasView(self.map_model, self.tool_manager, self.palette_widget, self)
        self.setCentralWidget(self.canvas_view)

        self.canvas_view.cursor_moved.connect(self.on_cursor_moved)
        self.canvas_view.zoom_changed.connect(self.on_zoom_changed)
        self.canvas_view.map_modified.connect(self.on_map_modified)
        self.canvas_view.object_selected.connect(self.on_object_selected)

        self.toolbar = EditorToolBar(self.tool_manager, self.loc, self)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        self.status_bar = EditorStatusBar(self.loc, self)
        self.setStatusBar(self.status_bar)

        self.dock_palette = QDockWidget(self.loc.get("tileset_palette"), self)
        self.dock_palette.setWidget(self.palette_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock_palette)

        self.properties_widget = PropertiesPanelWidget(self.map_model, self)
        self.dock_props = QDockWidget(self.loc.get("properties"), self)
        self.dock_props.setWidget(self.properties_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_props)

        self.layers_widget = LayersPanelWidget(self.map_model, self)
        self.dock_layers = QDockWidget(self.loc.get("layer_manager"), self)
        self.dock_layers.setWidget(self.layers_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_layers)

        self.layers_widget.layer_changed.connect(self.canvas_view.redraw_scene)

        self.create_menus()

    def create_menus(self):
        mb = self.menuBar()

        menu_file = mb.addMenu(self.loc.get("file"))
        
        act_new = QAction(self.loc.get("new_project"), self)
        act_new.setShortcut(QKeySequence("Ctrl+N"))
        act_new.triggered.connect(self.on_new_project)
        menu_file.addAction(act_new)

        act_open = QAction(self.loc.get("open_project"), self)
        act_open.setShortcut(QKeySequence("Ctrl+O"))
        act_open.triggered.connect(self.on_open_project)
        menu_file.addAction(act_open)

        act_save = QAction(self.loc.get("save"), self)
        act_save.setShortcut(QKeySequence("Ctrl+S"))
        act_save.triggered.connect(self.on_save_project)
        menu_file.addAction(act_save)

        act_tiled = QAction(self.loc.get("import_tiled"), self)
        act_tiled.triggered.connect(self.on_import_tiled)
        menu_file.addAction(act_tiled)

        act_export = QAction(self.loc.get("export_png"), self)
        act_export.triggered.connect(self.on_export_png)
        menu_file.addAction(act_export)

        menu_file.addSeparator()
        act_exit = QAction(self.loc.get("exit"), self)
        act_exit.triggered.connect(self.close)
        menu_file.addAction(act_exit)

        menu_edit = mb.addMenu(self.loc.get("edit"))
        act_undo = self.undo_stack.createUndoAction(self, self.loc.get("undo"))
        act_undo.setShortcut(QKeySequence("Ctrl+Z"))
        menu_edit.addAction(act_undo)

        act_redo = self.undo_stack.createRedoAction(self, self.loc.get("redo"))
        act_redo.setShortcut(QKeySequence("Ctrl+Y"))
        menu_edit.addAction(act_redo)

        menu_view = mb.addMenu(self.loc.get("view"))
        act_grid = QAction(self.loc.get("toggle_grid"), self)
        act_grid.setCheckable(True)
        act_grid.setChecked(True)
        act_grid.triggered.connect(self.on_toggle_grid)
        menu_view.addAction(act_grid)

    def on_cursor_moved(self, gx: int, gy: int):
        self.status_bar.update_coords(gx, gy)

    def on_zoom_changed(self, zoom: int):
        self.status_bar.update_zoom(zoom)

    def on_map_modified(self, changes: list):
        cmd = CommandPaintTiles(self.map_model, self.map_model.active_layer_id, changes)
        self.undo_stack.push(cmd)

    def on_object_selected(self, map_obj):
        self.properties_widget.show_object_properties(map_obj)

    def on_toggle_grid(self, checked: bool):
        self.canvas_view.grid_visible = checked
        self.canvas_view.redraw_scene()

    def on_new_project(self):
        w, ok1 = QInputDialog.getInt(self, "Szerokość", "Szerokość siatki:", 40, 5, 500)
        if not ok1: return
        h, ok2 = QInputDialog.getInt(self, "Wysokość", "Wysokość siatki:", 30, 5, 500)
        if not ok2: return

        self.map_model = MapModel(width=w, height=h)
        self.canvas_view.map_model = self.map_model
        self.layers_widget.map_model = self.map_model
        self.properties_widget.map_model = self.map_model
        self.canvas_view.redraw_scene()
        self.layers_widget.refresh_layers()

    def on_save_project(self):
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz projekt", "", "JSON MapForge (*.json)")
        if path:
            save_project_to_json(self.map_model, path)
            QMessageBox.information(self, "Zapis", "Projekt zapisano pomyślnie!")

    def on_open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Otwórz projekt", "", "JSON MapForge (*.json)")
        if path:
            try:
                self.map_model = load_project_from_json(path)
                self.canvas_view.map_model = self.map_model
                self.layers_widget.map_model = self.map_model
                self.properties_widget.map_model = self.map_model
                self.canvas_view.redraw_scene()
                self.layers_widget.refresh_layers()
            except Exception as e:
                QMessageBox.critical(self, "Błąd", f"Nie udało się wczytać pliku: {e}")

    def on_export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "Eksportuj do PNG", "", "Obraz PNG (*.png)")
        if path:
            export_map_to_png(self.map_model, self.palette_widget, path)
            QMessageBox.information(self, "Eksport", "Mapa wyeksportowana pomyślnie!")

    def on_import_tiled(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importuj Tiled TMJ", "", "Tiled Map (*.tmj *.json)")
        if path:
            try:
                self.map_model = import_tiled_tmj(path)
                self.canvas_view.map_model = self.map_model
                self.layers_widget.map_model = self.map_model
                self.properties_widget.map_model = self.map_model
                self.canvas_view.redraw_scene()
                self.layers_widget.refresh_layers()
            except Exception as e:
                QMessageBox.critical(self, "Błąd importu Tiled", str(e))
'''

# -----------------------------------------------------------------------------
# 19. main.py
# -----------------------------------------------------------------------------
FILES["main.py"] = '''import sys
from PySide6.QtWidgets import QApplication
from app.main_window import MapForgeMainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MapForge 2D")
    
    window = MapForgeMainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
'''

# -----------------------------------------------------------------------------
# 20. tests/__init__.py
# -----------------------------------------------------------------------------
FILES["tests/__init__.py"] = ""

# -----------------------------------------------------------------------------
# 21. tests/test_map_model.py
# -----------------------------------------------------------------------------
FILES["tests/test_map_model.py"] = '''import pytest
from app.map_model import MapModel, MapObject
from app.project_io import save_project_to_json, load_project_from_json
import os


def test_create_map():
    model = MapModel(name="Test Map", width=20, height=15, tile_size=16)
    assert model.width == 20
    assert model.height == 15
    assert model.tile_size == 16
    assert len(model.layers) == 3


def test_set_and_get_tile():
    model = MapModel(width=10, height=10)
    layer_id = model.layers[0].id
    
    assert model.set_tile(layer_id, 2, 3, 5) is True
    assert model.get_tile(layer_id, 2, 3) == 5

    assert model.set_tile(layer_id, 15, 5, 5) is False
    assert model.get_tile(layer_id, -1, 0) == -1


def test_flood_fill():
    model = MapModel(width=5, height=5)
    layer_id = model.layers[0].id
    
    changes = model.flood_fill(layer_id, 0, 0, 2)
    assert len(changes) == 25
    assert model.get_tile(layer_id, 4, 4) == 2


def test_project_save_load(tmp_path):
    model = MapModel(name="Persist Map", width=10, height=10)
    layer_id = model.layers[0].id
    model.set_tile(layer_id, 1, 1, 42)
    
    obj = MapObject(name="PlayerSpawn", x=100, y=150)
    model.add_object(obj)

    file_path = os.path.join(tmp_path, "test_map.json")
    assert save_project_to_json(model, file_path) is True

    loaded_model = load_project_from_json(file_path)
    assert loaded_model.width == 10
    assert loaded_model.get_tile(loaded_model.layers[0].id, 1, 1) == 42
    assert len(loaded_model.objects) == 1
    assert loaded_model.objects[0].name == "PlayerSpawn"
'''

# -----------------------------------------------------------------------------
# 22. README.md
# -----------------------------------------------------------------------------
FILES["README.md"] = (
    "# MapForge 2D — Edytor Map dla Gier 2D\n\n"
    "Natywna aplikacja desktopowa stworzona w Pythonie 3.11+ oraz frameworku PySide6 (Qt 6).\n"
    "Projekt przygotowany na przedmiot Grafika Komputerowa i GUI.\n\n"
    "## Wymagania\n"
    "* Python 3.11+\n"
    "* PySide6\n"
    "* Pillow\n"
    "* pytest\n\n"
    "## Instalacja i uruchomienie\n"
    "1. Zainstaluj zależności:\n"
    "   pip install -r requirements.txt\n"
    "2. Uruchom aplikację:\n"
    "   python main.py\n"
    "3. Uruchom testy jednostkowe:\n"
    "   pytest tests/\n"
)


def build_project():
    print("Rozpoczynanie generowania plików dla MapForge 2D...")
    for filepath, content in FILES.items():
        dir_name = os.path.dirname(filepath)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f" Utworzono plik: {filepath}")

    print("\n Sukces! Wszystkie pliki zostały utworzone.")
    print("\nAby uruchomić program:")
    print("1. pip install -r requirements.txt")
    print("2. python3 main.py")


if __name__ == "__main__":
    build_project()