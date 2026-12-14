from PySide6.QtWidgets import QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QComboBox, QPushButton, QFileDialog, QHBoxLayout, QLineEdit
from PySide6.QtGui import QPixmap, QIcon, QPainter, QColor, QImage
from PySide6.QtCore import Qt, QSize, Signal
from typing import Optional
from app.localization import LocalizationManager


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
    tileset_imported = Signal(str)
    tile_size_changed = Signal(int)

    def __init__(self, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.loc = loc
        self.tile_size = 32
        # Pusta ścieżka oznacza domyślny (wygenerowany) tileset
        self.tileset_path: str = ""
        self.tileset_pixmap: QPixmap = generate_fallback_tileset(self.tile_size)
        self.selected_tile_id: int = 0
        self.tiles_list: list[QPixmap] = []

        self.init_ui()
        self.reload_tileset()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        top_h = QHBoxLayout()
        self.btn_import = QPushButton(self.loc.get("import_png"))
        self.btn_import.clicked.connect(self.on_import_clicked)
        top_h.addWidget(self.btn_import)

        self.size_combo = QComboBox()
        self.size_combo.addItems(["16x16", "32x32", "64x64"])
        self.size_combo.setCurrentText("32x32")
        self.size_combo.currentTextChanged.connect(self.on_size_changed)
        top_h.addWidget(self.size_combo)
        layout.addLayout(top_h)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(self.loc.get("search_tiles"))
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
        self._apply_tile_size(size)
        self.tile_size_changed.emit(size)

    def set_tile_size(self, size: int):
        """Ustawia rozmiar kafelka z kodu (np. przy otwarciu projektu) bez wysyłania sygnału."""
        text = f"{size}x{size}"
        self.size_combo.blockSignals(True)
        if self.size_combo.findText(text) < 0:
            self.size_combo.addItem(text)
        self.size_combo.setCurrentText(text)
        self.size_combo.blockSignals(False)
        self._apply_tile_size(size)

    def _apply_tile_size(self, size: int):
        self.tile_size = size
        if not self.tileset_path:
            self.tileset_pixmap = generate_fallback_tileset(size)
        self.reload_tileset()

    def on_import_clicked(self):
        file_path, _ = QFileDialog.getOpenFileName(self, self.loc.get("import_tileset"), "", "PNG / JPG (*.png *.jpg *.jpeg)")
        if file_path and self.load_tileset(file_path):
            self.tileset_imported.emit(file_path)

    def load_tileset(self, file_path: str) -> bool:
        """Wczytuje tileset z pliku. Zwraca False, jeśli obrazka nie da się otworzyć."""
        pm = QPixmap(file_path)
        if pm.isNull():
            return False
        self.tileset_path = file_path
        self.tileset_pixmap = pm
        self.reload_tileset()
        return True

    def use_fallback_tileset(self):
        self.tileset_path = ""
        self.tileset_pixmap = generate_fallback_tileset(self.tile_size)
        self.reload_tileset()

    def reload_tileset(self):
        self.tiles_list.clear()
        self.list_widget.clear()

        if self.tileset_pixmap.isNull():
            return

        w = self.tileset_pixmap.width()
        h = self.tileset_pixmap.height()
        ts = self.tile_size
        cols = w // ts
        rows = h // ts

        # Kafelki numerujemy wierszami: od lewej do prawej, potem kolejny wiersz
        tile_id = 0
        for r in range(rows):
            for c in range(cols):
                # Wycinamy z obrazka kwadrat ts x ts zaczynający się w punkcie (c*ts, r*ts)
                tile_pm = self.tileset_pixmap.copy(c * ts, r * ts, ts, ts)
                self.tiles_list.append(tile_pm)

                item = QListWidgetItem(f"ID: {tile_id}")
                item.setIcon(QIcon(tile_pm))
                item.setData(Qt.ItemDataRole.UserRole, tile_id)
                self.list_widget.addItem(item)
                tile_id += 1

        # Po wczytaniu nowego tilesetu wybrany jest pierwszy kafelek
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
            self.selected_tile_id = 0

    def filter_tiles(self, text: str):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    def on_item_clicked(self, item: QListWidgetItem):
        # Płótno odczytuje selected_tile_id przy malowaniu
        self.selected_tile_id = item.data(Qt.ItemDataRole.UserRole)

    def get_tile_pixmap(self, tile_id: int) -> Optional[QPixmap]:
        if 0 <= tile_id < len(self.tiles_list):
            return self.tiles_list[tile_id]
        return None
