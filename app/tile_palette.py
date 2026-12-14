from PySide6.QtWidgets import QWidget, QVBoxLayout, QComboBox, QPushButton, QFileDialog, QHBoxLayout, QLabel, QScrollArea
from PySide6.QtGui import QPixmap, QPainter, QColor, QImage, QPen, QMouseEvent
from PySide6.QtCore import Qt, Signal
from typing import Optional
from app.localization import LocalizationManager
from app.tools import pattern_from_tileset_rect

# Rozmiar jednego kafelka w palecie na ekranie (px). Małe kafelki (16 px) są powiększane,
# żeby dało się w nie trafić myszą.
PALETTE_TILE_SIZE = 32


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


class TilesetView(QLabel):
    """Obrazek całego tilesetu z siatką. Kliknięcie wybiera jeden kafelek,
    a przeciągnięcie myszą - prostokąt kafelków (np. całe drzewo)."""

    # Zaznaczony prostokąt w kratkach tilesetu: lewa, góra, prawa, dół (włącznie)
    selection_finished = Signal(int, int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cols = 0
        self.rows = 0
        self.drag_start = None          # kratka, w której wciśnięto przycisk
        self.selection = (0, 0, 0, 0)   # aktualnie zaznaczony prostokąt
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

    def set_tileset(self, pixmap: QPixmap, cols: int, rows: int):
        """Pokazuje tileset przeskalowany tak, żeby każdy kafelek miał PALETTE_TILE_SIZE pikseli."""
        self.cols = cols
        self.rows = rows
        width = cols * PALETTE_TILE_SIZE
        height = rows * PALETTE_TILE_SIZE
        # FastTransformation nie rozmywa pikseli (ważne przy grafice pixel-art)
        scaled = pixmap.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio,
                               Qt.TransformationMode.FastTransformation)
        self.setPixmap(scaled)
        self.setFixedSize(width, height)
        self.selection = (0, 0, 0, 0)

    def cell_at(self, event: QMouseEvent) -> tuple:
        """Zamienia pozycję myszy na kratkę tilesetu (kolumna, wiersz), nie wychodząc poza obrazek."""
        col = int(event.position().x() // PALETTE_TILE_SIZE)
        row = int(event.position().y() // PALETTE_TILE_SIZE)
        col = max(0, min(col, self.cols - 1))
        row = max(0, min(row, self.rows - 1))
        return col, row

    def mousePressEvent(self, event: QMouseEvent):
        if self.cols == 0:
            return
        self.drag_start = self.cell_at(event)
        col, row = self.drag_start
        self.selection = (col, row, col, row)
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.drag_start is None:
            return
        start_col, start_row = self.drag_start
        col, row = self.cell_at(event)
        self.selection = (min(start_col, col), min(start_row, row), max(start_col, col), max(start_row, row))
        self.update()  # przerysuj żółtą ramkę

    def mouseReleaseEvent(self, event: QMouseEvent):
        if self.drag_start is None:
            return
        self.drag_start = None
        x1, y1, x2, y2 = self.selection
        self.selection_finished.emit(x1, y1, x2, y2)

    def paintEvent(self, event):
        super().paintEvent(event)  # najpierw sam obrazek tilesetu
        painter = QPainter(self)

        # Delikatna siatka, żeby było widać granice kafelków
        painter.setPen(QPen(QColor(0, 0, 0, 60), 1))
        for c in range(self.cols + 1):
            x = c * PALETTE_TILE_SIZE
            painter.drawLine(x, 0, x, self.rows * PALETTE_TILE_SIZE)
        for r in range(self.rows + 1):
            y = r * PALETTE_TILE_SIZE
            painter.drawLine(0, y, self.cols * PALETTE_TILE_SIZE, y)

        # Żółta ramka wokół zaznaczonych kafelków
        x1, y1, x2, y2 = self.selection
        painter.setPen(QPen(QColor("#ffd400"), 3))
        painter.drawRect(x1 * PALETTE_TILE_SIZE, y1 * PALETTE_TILE_SIZE,
                         (x2 - x1 + 1) * PALETTE_TILE_SIZE, (y2 - y1 + 1) * PALETTE_TILE_SIZE)
        painter.end()


class TilePaletteWidget(QWidget):
    tileset_imported = Signal(str)
    tile_size_changed = Signal(int)
    # Wybrane kafelki jako wzór (lista wierszy z numerami kafelków); jeden kafelek = [[id]]
    pattern_selected = Signal(list)

    def __init__(self, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.loc = loc
        self.tile_size = 32
        # Pusta ścieżka oznacza domyślny (wygenerowany) tileset
        self.tileset_path: str = ""
        self.tileset_pixmap: QPixmap = generate_fallback_tileset(self.tile_size)
        # Kafelek używany przez ołówek, prostokąt i wypełnianie
        self.selected_tile_id: int = 0
        # Wycięte kafelki: indeks na liście = numer kafelka (używa ich płótno i eksport PNG)
        self.tiles_list: list[QPixmap] = []
        self.cols = 0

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

        # Obrazek tilesetu w polu z paskami przewijania (duże tilesety się nie mieszczą)
        self.tileset_view = TilesetView()
        self.tileset_view.selection_finished.connect(self.on_selection_finished)
        scroll = QScrollArea()
        scroll.setWidget(self.tileset_view)
        layout.addWidget(scroll)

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
        """Tnie obrazek tilesetu na kafelki i pokazuje go w palecie."""
        self.tiles_list.clear()
        ts = self.tile_size
        self.cols = self.tileset_pixmap.width() // ts
        rows = self.tileset_pixmap.height() // ts

        # Kafelki numerujemy wierszami: od lewej do prawej, potem kolejny wiersz
        for r in range(rows):
            for c in range(self.cols):
                # Wycinamy z obrazka kwadrat ts x ts zaczynający się w punkcie (c*ts, r*ts)
                self.tiles_list.append(self.tileset_pixmap.copy(c * ts, r * ts, ts, ts))

        # W palecie pokazujemy tylko pełne kafelki (bez niepełnych końcówek po prawej i na dole)
        full_part = self.tileset_pixmap.copy(0, 0, self.cols * ts, rows * ts)
        self.tileset_view.set_tileset(full_part, self.cols, rows)
        self.selected_tile_id = 0

    def on_selection_finished(self, x1: int, y1: int, x2: int, y2: int):
        pattern = pattern_from_tileset_rect(self.cols, x1, y1, x2, y2)
        # Lewy górny kafelek zaznaczenia jest kafelkiem dla ołówka, prostokąta i wypełniania
        self.selected_tile_id = pattern[0][0]
        self.pattern_selected.emit(pattern)

    def get_tile_pixmap(self, tile_id: int) -> Optional[QPixmap]:
        if 0 <= tile_id < len(self.tiles_list):
            return self.tiles_list[tile_id]
        return None
