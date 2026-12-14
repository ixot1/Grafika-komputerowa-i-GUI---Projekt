from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsItem
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QMouseEvent, QWheelEvent
from PySide6.QtCore import Qt, Signal
from app.map_model import MapModel
from app.tools import ToolManager, ToolType, is_pattern_empty
from app.tile_palette import TilePaletteWidget

# Kolejność rysowania (zValue): większa wartość = wyżej.
# Kafelki mają zValue równe numerowi warstwy (0, 1, 2...), więc są najniżej.
BACKGROUND_Z = -100
OBJECTS_Z = 100
GRID_Z = 200
PREVIEW_Z = 999
HOVER_Z = 1000


class CanvasView(QGraphicsView):
    """Płótno z mapą. Rysuje kafelki i obiekty oraz obsługuje mysz i klawiaturę.
    Zmiany, które trzeba móc cofnąć, zgłasza sygnałami do okna głównego."""

    cursor_moved = Signal(int, int)
    zoom_changed = Signal(int)
    object_selected = Signal(object)
    object_moved = Signal(str, float, float)
    # Kliknięcie narzędziem Dodawanie obiektu w punkt (x, y); obiekt tworzy okno główne
    add_object_requested = Signal(float, float)
    # Przesunięcie (dx, dy) i obrót zaznaczonych obiektów z klawiatury
    selection_transform_requested = Signal(float, float, float)
    # Lista zmian kafelków (x, y, stary kafelek, nowy kafelek) z jednego pociągnięcia
    map_modified = Signal(list)
    # Podpowiedź dla użytkownika na pasku stanu (klucz tłumaczenia), np. "stamp_no_pattern"
    status_message = Signal(str)

    def __init__(self, map_model: MapModel, tool_manager: ToolManager, palette: TilePaletteWidget, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.tool_manager = tool_manager
        self.palette = palette

        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.scene.selectionChanged.connect(self.on_selection_changed)

        # Widok
        self.zoom_level = 1.0
        self.grid_visible = True
        self.snap_to_grid = False
        self.is_panning = False
        self.pan_start_pos = None

        # Narzędzia
        self.drag_start_grid = None       # róg prostokąta (narzędzie Prostokąt)
        self.stamp_select_start = None    # róg zaznaczanego wzoru stempla (prawy przycisk)
        self.last_stamp_cell = None       # ostatnia kratka, w której postawiono stempel
        self.current_stroke_changes = []  # zmiany kafelków od wciśnięcia do puszczenia przycisku

        # Elementy na scenie
        self.preview_rect_item = None     # półprzezroczysty prostokąt podglądu
        self.hover_rect_item = None       # żółta ramka pod kursorem
        self.object_items = {}            # id obiektu -> QGraphicsRectItem
        self.tile_items = {}              # (id warstwy, gx, gy) -> QGraphicsPixmapItem

        self.setMouseTracking(True)
        # Płótno dostaje fokus po kliknięciu, żeby działały klawisze R i strzałki
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self.redraw_scene()

    # ================================================================
    # Rysowanie sceny
    # ================================================================

    def redraw_scene(self):
        """Buduje całą scenę od nowa na podstawie modelu (tło, kafelki, obiekty, siatka)."""
        # Zapamiętujemy zaznaczone obiekty, żeby po przebudowie sceny dalej były zaznaczone
        selected_ids = self.selected_object_ids()
        ts = self.map_model.tile_size
        map_w = self.map_model.width * ts
        map_h = self.map_model.height * ts
        # Rozmiar sceny ustawiamy przed blokadą sygnałów, bo minimapa nasłuchuje jego zmian
        self.scene.setSceneRect(0, 0, map_w, map_h)

        # Blokujemy sygnały sceny, żeby czyszczenie nie było traktowane jak odznaczenie przez użytkownika
        self.scene.blockSignals(True)
        self.scene.clear()
        self.object_items = {}
        self.tile_items = {}

        background = self.scene.addRect(0, 0, map_w, map_h, QPen(Qt.PenStyle.NoPen), QBrush(QColor("#1e1e1e")))
        background.setZValue(BACKGROUND_Z)

        for layer_index, layer in enumerate(self.map_model.layers):
            if not layer.visible:
                continue
            for gy in range(self.map_model.height):
                for gx in range(self.map_model.width):
                    self.add_tile_item(layer.id, layer_index, gx, gy)

        for obj in self.map_model.objects:
            if self.is_object_visible(obj):
                self.add_object_item(obj, obj.id in selected_ids)

        if self.grid_visible:
            grid_pen = QPen(QColor(255, 255, 255, 40), 1)
            for x in range(0, map_w + 1, ts):
                self.scene.addLine(x, 0, x, map_h, grid_pen).setZValue(GRID_Z)
            for y in range(0, map_h + 1, ts):
                self.scene.addLine(0, y, map_w, y, grid_pen).setZValue(GRID_Z)

        self.hover_rect_item = self.scene.addRect(0, 0, ts, ts, QPen(QColor(255, 255, 0, 180), 2))
        self.hover_rect_item.setZValue(HOVER_Z)
        self.scene.blockSignals(False)

    def add_tile_item(self, layer_id: str, layer_index: int, gx: int, gy: int):
        """Dodaje do sceny obrazek kafelka z kratki (gx, gy). Puste kratki (-1) pomija."""
        pm = self.palette.get_tile_pixmap(self.map_model.get_tile(layer_id, gx, gy))
        if pm is None:
            return
        ts = self.map_model.tile_size
        pix_item = self.scene.addPixmap(pm)
        pix_item.setPos(gx * ts, gy * ts)
        # Numer warstwy jako zValue: wyższa warstwa rysuje się nad niższą
        pix_item.setZValue(layer_index)
        self.tile_items[(layer_id, gx, gy)] = pix_item

    def update_tile(self, layer_id: str, gx: int, gy: int):
        """Odświeża na scenie jeden kafelek zamiast przebudowywać całą scenę (dużo szybsze)."""
        old_item = self.tile_items.pop((layer_id, gx, gy), None)
        if old_item is not None:
            self.scene.removeItem(old_item)

        layer = self.map_model.get_layer_by_id(layer_id)
        if layer is not None and layer.visible:
            self.add_tile_item(layer_id, self.map_model.layers.index(layer), gx, gy)

    def is_object_visible(self, obj) -> bool:
        """Obiekt jest widoczny, jeśli sam jest widoczny i jego warstwa nie jest ukryta."""
        if not obj.visible:
            return False
        layer = self.map_model.get_layer_by_id(obj.layer_id)
        return layer is None or layer.visible

    def add_object_item(self, obj, selected: bool):
        """Dodaje do sceny prostokąt obiektu, który można zaznaczać i przeciągać."""
        item = QGraphicsRectItem(0, 0, obj.width, obj.height)
        item.setPos(obj.x, obj.y)
        item.setRotation(obj.rotation)
        item.setScale(obj.scale)
        item.setPen(QPen(QColor("#ffffff"), 2))
        item.setBrush(QBrush(QColor(obj.color)))
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        # Zapisujemy id obiektu w elemencie sceny, żeby potem wiedzieć, który to obiekt
        item.setData(0, obj.id)
        item.setZValue(OBJECTS_Z)
        self.scene.addItem(item)
        self.object_items[obj.id] = item
        item.setSelected(selected)

    def show_preview_rect(self, start: tuple, end: tuple):
        """Rysuje półprzezroczysty prostokąt od kratki start do kratki end (podgląd zaznaczenia)."""
        ts = self.map_model.tile_size
        x1, x2 = min(start[0], end[0]), max(start[0], end[0])
        y1, y2 = min(start[1], end[1]), max(start[1], end[1])
        self.remove_preview_rect()
        self.preview_rect_item = self.scene.addRect(
            x1 * ts, y1 * ts, (x2 - x1 + 1) * ts, (y2 - y1 + 1) * ts,
            QPen(QColor(0, 255, 255, 200), 2), QBrush(QColor(0, 255, 255, 50))
        )
        self.preview_rect_item.setZValue(PREVIEW_Z)

    def remove_preview_rect(self):
        if self.preview_rect_item:
            self.scene.removeItem(self.preview_rect_item)
            self.preview_rect_item = None

    def update_hover_rect(self, gx: int, gy: int):
        """Przesuwa żółtą ramkę pod kursor. Przy stemplu ramka ma rozmiar wzoru."""
        if self.hover_rect_item is None:
            return
        ts = self.map_model.tile_size
        self.hover_rect_item.setPos(gx * ts, gy * ts)
        stamp = self.tool_manager.clipboard_stamp
        if self.tool_manager.active_tool == ToolType.STAMP and stamp:
            self.hover_rect_item.setRect(0, 0, len(stamp[0]) * ts, len(stamp) * ts)
        else:
            self.hover_rect_item.setRect(0, 0, ts, ts)

    # ================================================================
    # Mysz
    # ================================================================

    def grid_pos(self, event: QMouseEvent) -> tuple:
        """Zamienia pozycję myszy na współrzędne kratki mapy (gx, gy)."""
        scene_pos = self.mapToScene(event.pos())
        ts = self.map_model.tile_size
        return int(scene_pos.x() // ts), int(scene_pos.y() // ts)

    def mousePressEvent(self, event: QMouseEvent):
        gx, gy = self.grid_pos(event)
        tool = self.tool_manager.active_tool

        # Przesuwanie widoku: środkowy przycisk albo narzędzie Przesuwanie widoku
        if event.button() == Qt.MouseButton.MiddleButton or tool == ToolType.PAN:
            self.is_panning = True
            self.pan_start_pos = event.pos()
            return

        # Stempel: prawym przyciskiem zaznaczamy prostokąt, który stanie się wzorem
        if event.button() == Qt.MouseButton.RightButton and tool == ToolType.STAMP:
            self.stamp_select_start = (gx, gy)
            self.show_preview_rect((gx, gy), (gx, gy))
            return

        if event.button() == Qt.MouseButton.LeftButton:
            # Na zablokowanej lub ukrytej warstwie nie malujemy
            layer = self.map_model.get_layer_by_id(self.map_model.active_layer_id)
            if layer and (layer.locked or not layer.visible):
                super().mousePressEvent(event)
                return

            self.current_stroke_changes = []
            if tool == ToolType.PENCIL:
                self.paint_tile(gx, gy, self.palette.selected_tile_id)
            elif tool == ToolType.ERASER:
                self.paint_tile(gx, gy, -1)
            elif tool == ToolType.RECTANGLE:
                self.drag_start_grid = (gx, gy)
            elif tool == ToolType.STAMP:
                self.paint_stamp(gx, gy)
            elif tool == ToolType.BUCKET:
                self.fill_area(gx, gy)
            elif tool == ToolType.ADD_OBJECT:
                scene_pos = self.mapToScene(event.pos())
                self.add_object_requested.emit(scene_pos.x(), scene_pos.y())

        # Zaznaczanie i przeciąganie obiektów (obsługiwane przez Qt) tylko narzędziem Zaznaczanie
        if tool == ToolType.SELECT:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        super().mouseMoveEvent(event)
        gx, gy = self.grid_pos(event)
        tool = self.tool_manager.active_tool

        if self.map_model.is_valid_coord(gx, gy):
            self.cursor_moved.emit(gx, gy)
            self.update_hover_rect(gx, gy)

        if self.stamp_select_start and event.buttons() & Qt.MouseButton.RightButton:
            self.show_preview_rect(self.stamp_select_start, (gx, gy))
            return

        if self.is_panning and self.pan_start_pos:
            # Przewijamy widok o tyle, o ile przesunęła się mysz
            delta = event.pos() - self.pan_start_pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            self.pan_start_pos = event.pos()
            return

        if event.buttons() & Qt.MouseButton.LeftButton:
            if tool == ToolType.PENCIL:
                self.paint_tile(gx, gy, self.palette.selected_tile_id)
            elif tool == ToolType.ERASER:
                self.paint_tile(gx, gy, -1)
            elif tool == ToolType.RECTANGLE and self.drag_start_grid:
                self.show_preview_rect(self.drag_start_grid, (gx, gy))
            elif tool == ToolType.STAMP and self.last_stamp_cell is not None and (gx, gy) != self.last_stamp_cell:
                self.paint_stamp(gx, gy)

    def mouseReleaseEvent(self, event: QMouseEvent):
        super().mouseReleaseEvent(event)
        tool = self.tool_manager.active_tool

        if event.button() == Qt.MouseButton.MiddleButton or tool == ToolType.PAN:
            self.is_panning = False

        if event.button() == Qt.MouseButton.RightButton and self.stamp_select_start:
            self.finish_stamp_selection(self.grid_pos(event))

        if event.button() == Qt.MouseButton.LeftButton:
            self.last_stamp_cell = None
            if tool == ToolType.SELECT:
                self.emit_moved_objects()
            elif tool == ToolType.RECTANGLE and self.drag_start_grid:
                self.fill_rect(self.drag_start_grid, self.grid_pos(event))
                self.drag_start_grid = None
                self.remove_preview_rect()

            # Wszystkie narzędzia malujące zbierają zmiany w current_stroke_changes.
            # Po puszczeniu przycisku wysyłamy je razem, żeby całe pociągnięcie było jednym krokiem cofania.
            if self.current_stroke_changes:
                self.map_modified.emit(self.current_stroke_changes)
                self.current_stroke_changes = []

    # ================================================================
    # Narzędzia malowania kafelków
    # ================================================================

    def paint_tile(self, gx: int, gy: int, tile_id: int):
        """Ustawia kafelek w kratce (gx, gy) aktywnej warstwy i zapamiętuje zmianę do cofania."""
        if not self.map_model.is_valid_coord(gx, gy):
            return
        layer_id = self.map_model.active_layer_id
        old_tile = self.map_model.get_tile(layer_id, gx, gy)
        if old_tile != tile_id:
            self.map_model.set_tile(layer_id, gx, gy, tile_id)
            self.current_stroke_changes.append((gx, gy, old_tile, tile_id))
            self.update_tile(layer_id, gx, gy)

    def fill_rect(self, start: tuple, end: tuple):
        """Narzędzie Prostokąt: maluje wybranym kafelkiem prostokąt od kratki start do kratki end."""
        x1, x2 = min(start[0], end[0]), max(start[0], end[0])
        y1, y2 = min(start[1], end[1]), max(start[1], end[1])
        for gy in range(y1, y2 + 1):
            for gx in range(x1, x2 + 1):
                self.paint_tile(gx, gy, self.palette.selected_tile_id)

    def fill_area(self, gx: int, gy: int):
        """Narzędzie Wypełnianie: zamienia spójny obszar takich samych kafelków na wybrany kafelek."""
        layer_id = self.map_model.active_layer_id
        new_tile = self.palette.selected_tile_id
        # flood_fill sam zmienia model i zwraca listę zmienionych kratek (x, y, stary kafelek)
        for cell_x, cell_y, old_tile in self.map_model.flood_fill(layer_id, gx, gy, new_tile):
            self.current_stroke_changes.append((cell_x, cell_y, old_tile, new_tile))
            self.update_tile(layer_id, cell_x, cell_y)

    def paint_stamp(self, gx: int, gy: int):
        """Narzędzie Stempel: maluje wzór tak, że jego lewy górny róg jest w kratce (gx, gy)."""
        if not self.tool_manager.clipboard_stamp:
            # Nie ma jeszcze wzoru - podpowiadamy, jak go zaznaczyć
            self.status_message.emit("stamp_no_pattern")
            return
        self.last_stamp_cell = (gx, gy)
        for dy, row in enumerate(self.tool_manager.clipboard_stamp):
            for dx, tile_id in enumerate(row):
                # Puste pola wzoru (-1) nie nadpisują mapy
                if tile_id >= 0:
                    self.paint_tile(gx + dx, gy + dy, tile_id)

    def finish_stamp_selection(self, end: tuple):
        """Zapisuje zaznaczony prostokąt kafelków aktywnej warstwy jako wzór stempla."""
        sx, sy = self.stamp_select_start
        ex, ey = end
        # Ograniczamy prostokąt do granic mapy
        x1 = max(0, min(sx, ex))
        y1 = max(0, min(sy, ey))
        x2 = min(self.map_model.width - 1, max(sx, ex))
        y2 = min(self.map_model.height - 1, max(sy, ey))
        self.stamp_select_start = None
        self.remove_preview_rect()
        if x1 > x2 or y1 > y2:
            return  # zaznaczenie całkiem poza mapą

        pattern = self.map_model.copy_region(self.map_model.active_layer_id, x1, y1, x2, y2)
        if is_pattern_empty(pattern):
            # Pustego wzoru nie zapisujemy, żeby nie skasować poprzedniego
            self.status_message.emit("stamp_pattern_empty")
            return
        self.tool_manager.clipboard_stamp = pattern
        self.status_message.emit("stamp_pattern_saved")

    # ================================================================
    # Zaznaczanie i przesuwanie obiektów
    # ================================================================

    def selected_object_ids(self) -> list:
        return [item.data(0) for item in self.scene.selectedItems()]

    def select_objects(self, obj_ids: list):
        self.scene.clearSelection()
        for obj_id in obj_ids:
            item = self.object_items.get(obj_id)
            if item is not None:
                item.setSelected(True)

    def on_selection_changed(self):
        """Wysyła zaznaczony obiekt (albo None po odznaczeniu) do panelu właściwości."""
        selected = self.scene.selectedItems()
        map_obj = None
        if selected:
            map_obj = self.map_model.get_object_by_id(selected[0].data(0))
        self.object_selected.emit(map_obj)

    def emit_moved_objects(self):
        """Po przeciągnięciu porównuje pozycje elementów na scenie z modelem i zgłasza zmiany."""
        # Najpierw zbieramy wszystkie przesunięcia, bo każdy sygnał może przebudować scenę
        moved = []
        ts = self.map_model.tile_size
        for obj in self.map_model.objects:
            item = self.object_items.get(obj.id)
            if item is None:
                continue
            new_x, new_y = item.pos().x(), item.pos().y()
            if self.snap_to_grid:
                # Zaokrąglamy pozycję do najbliższego rogu kratki
                new_x = round(new_x / ts) * ts
                new_y = round(new_y / ts) * ts
            if new_x != obj.x or new_y != obj.y:
                moved.append((obj.id, new_x, new_y))
        for obj_id, new_x, new_y in moved:
            self.object_moved.emit(obj_id, new_x, new_y)

    # ================================================================
    # Klawiatura i przybliżanie
    # ================================================================

    def keyPressEvent(self, event):
        # Klawisze działają tylko, gdy są zaznaczone obiekty; inaczej strzałki przewijają widok jak zwykle
        if not self.selected_object_ids():
            super().keyPressEvent(event)
            return

        ts = self.map_model.tile_size
        key = event.key()
        if key == Qt.Key.Key_R:
            self.selection_transform_requested.emit(0, 0, 90)
        elif key == Qt.Key.Key_Left:
            self.selection_transform_requested.emit(-ts, 0, 0)
        elif key == Qt.Key.Key_Right:
            self.selection_transform_requested.emit(ts, 0, 0)
        elif key == Qt.Key.Key_Up:
            self.selection_transform_requested.emit(0, -ts, 0)
        elif key == Qt.Key.Key_Down:
            self.selection_transform_requested.emit(0, ts, 0)
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        if event.angleDelta().y() > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def zoom_in(self):
        self.zoom_by(1.15)

    def zoom_out(self):
        self.zoom_by(0.85)

    def zoom_by(self, factor: float):
        self.zoom_level *= factor
        self.scale(factor, factor)
        self.zoom_changed.emit(round(self.zoom_level * 100))

    def fit_map(self):
        """Skaluje widok tak, żeby cała mapa zmieściła się w oknie."""
        self.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        # fitInView sam ustawia skalę, więc odczytujemy ją z transformacji widoku
        self.zoom_level = self.transform().m11()
        self.zoom_changed.emit(round(self.zoom_level * 100))
