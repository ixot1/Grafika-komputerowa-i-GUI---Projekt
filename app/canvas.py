from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsPixmapItem, QGraphicsItem
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QMouseEvent, QWheelEvent, QTransform
from PySide6.QtCore import Qt, Signal, QRectF
from app.map_model import MapModel, MapObject
from app.tools import ToolManager, ToolType
from app.tile_palette import TilePaletteWidget

# Wartości zValue (kafelki mają zValue równe numerowi warstwy, więc są najniżej)
OBJECTS_Z = 100
GRID_Z = 200
PREVIEW_Z = 999

class CanvasView(QGraphicsView):
    cursor_moved = Signal(int, int)
    zoom_changed = Signal(int)
    object_selected = Signal(object)
    object_moved = Signal(str, float, float)
    object_added = Signal(object)
    # Przesunięcie (dx, dy) i obrót zaznaczonych obiektów z klawiatury
    selection_transform_requested = Signal(float, float, float)
    map_modified = Signal(list)

    def __init__(self, map_model: MapModel, tool_manager: ToolManager, palette: TilePaletteWidget, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.tool_manager = tool_manager
        self.palette = palette

        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.scene.selectionChanged.connect(self.on_selection_changed)

        self.zoom_level: float = 1.0
        self.grid_visible: bool = True
        self.snap_to_grid: bool = False
        self.is_panning: bool = False
        self.pan_start_pos = None

        self.drag_start_grid = None
        self.preview_rect_item = None
        self.hover_rect_item = None
        # Stempel: początek zaznaczania wzoru (prawy przycisk) i ostatnia kratka, w której stemplowano
        self.stamp_select_start = None
        self.last_stamp_cell = None

        self.current_stroke_changes = []
        # Elementy sceny dla obiektów: id obiektu -> QGraphicsRectItem
        self.object_items = {}
        # Elementy sceny dla kafelków: (id warstwy, gx, gy) -> QGraphicsPixmapItem
        self.tile_items = {}

        self.setMouseTracking(True)
        # Płótno dostaje fokus po kliknięciu, żeby działały klawisze R i strzałki
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self.redraw_scene()

    def redraw_scene(self):
        # Zapamiętujemy zaznaczone obiekty, żeby po przebudowie sceny dalej były zaznaczone
        selected_ids = self.selected_object_ids()
        ts = self.map_model.tile_size
        mw_px = self.map_model.width * ts
        mh_px = self.map_model.height * ts
        # Rozmiar sceny ustawiamy przed blokadą sygnałów, bo minimapa nasłuchuje jego zmian
        self.scene.setSceneRect(0, 0, mw_px, mh_px)

        # Blokujemy sygnały sceny, żeby czyszczenie nie było traktowane jak odznaczenie przez użytkownika
        self.scene.blockSignals(True)
        self.scene.clear()
        self.object_items = {}
        self.tile_items = {}

        bg = self.scene.addRect(0, 0, mw_px, mh_px, QPen(Qt.PenStyle.NoPen), QBrush(QColor("#1e1e1e")))
        bg.setZValue(-100)

        # Kolejność rysowania ustalamy przez zValue (kafelki: numer warstwy, obiekty, siatka, podgląd),
        # bo kafelki dodawane później przez update_tile() trafiają na koniec sceny
        for layer_index, layer in enumerate(self.map_model.layers):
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
                            pix_item.setZValue(layer_index)
                            self.tile_items[(layer.id, gx, gy)] = pix_item

        for obj in self.map_model.objects:
            if not obj.visible:
                continue
            # Obiekty z ukrytej warstwy też są ukryte
            obj_layer = self.map_model.get_layer_by_id(obj.layer_id)
            if obj_layer is not None and not obj_layer.visible:
                continue
            item = QGraphicsRectItem(0, 0, obj.width, obj.height)
            item.setPos(obj.x, obj.y)
            item.setRotation(obj.rotation)
            item.setScale(obj.scale)
            item.setPen(QPen(QColor("#ffffff"), 2))
            item.setBrush(QBrush(QColor(obj.color)))
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
            item.setData(0, obj.id)
            item.setZValue(OBJECTS_Z)
            self.scene.addItem(item)
            self.object_items[obj.id] = item
            if obj.id in selected_ids:
                item.setSelected(True)

        if self.grid_visible:
            grid_pen = QPen(QColor(255, 255, 255, 40), 1)
            for x in range(0, mw_px + 1, ts):
                self.scene.addLine(x, 0, x, mh_px, grid_pen).setZValue(GRID_Z)
            for y in range(0, mh_px + 1, ts):
                self.scene.addLine(0, y, mw_px, y, grid_pen).setZValue(GRID_Z)

        self.hover_rect_item = self.scene.addRect(0, 0, ts, ts, QPen(QColor(255, 255, 0, 180), 2))
        self.hover_rect_item.setZValue(1000)
        self.scene.blockSignals(False)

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
                # Przy stemplu ramka kursora ma rozmiar wzoru
                stamp = self.tool_manager.clipboard_stamp
                if self.tool_manager.active_tool == ToolType.STAMP and stamp:
                    self.hover_rect_item.setRect(0, 0, len(stamp[0]) * ts, len(stamp) * ts)
                else:
                    self.hover_rect_item.setRect(0, 0, ts, ts)

        if self.stamp_select_start and event.buttons() & Qt.MouseButton.RightButton:
            self._show_preview_rect(self.stamp_select_start, (gx, gy))
            return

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
                self._show_preview_rect(self.drag_start_grid, (gx, gy))
            elif tool == ToolType.STAMP and self.last_stamp_cell is not None and (gx, gy) != self.last_stamp_cell:
                self._apply_stamp_at(gx, gy)

    def _show_preview_rect(self, start: tuple, end: tuple):
        """Rysuje półprzezroczysty prostokąt od kratki start do kratki end (podgląd zaznaczenia)."""
        ts = self.map_model.tile_size
        x1, x2 = min(start[0], end[0]), max(start[0], end[0])
        y1, y2 = min(start[1], end[1]), max(start[1], end[1])
        self._remove_preview_rect()
        self.preview_rect_item = self.scene.addRect(
            x1 * ts, y1 * ts, (x2 - x1 + 1) * ts, (y2 - y1 + 1) * ts,
            QPen(QColor(0, 255, 255, 200), 2), QBrush(QColor(0, 255, 255, 50))
        )
        self.preview_rect_item.setZValue(PREVIEW_Z)

    def _remove_preview_rect(self):
        if self.preview_rect_item:
            self.scene.removeItem(self.preview_rect_item)
            self.preview_rect_item = None

    def mousePressEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())
        ts = self.map_model.tile_size
        gx = int(scene_pos.x() // ts)
        gy = int(scene_pos.y() // ts)

        if event.button() == Qt.MouseButton.MiddleButton or self.tool_manager.active_tool == ToolType.PAN:
            self.is_panning = True
            self.pan_start_pos = event.pos()
            return

        # Stempel: prawym przyciskiem zaznaczamy prostokąt, który stanie się wzorem
        if event.button() == Qt.MouseButton.RightButton and self.tool_manager.active_tool == ToolType.STAMP:
            self.stamp_select_start = (gx, gy)
            self._show_preview_rect((gx, gy), (gx, gy))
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
            elif tool == ToolType.STAMP:
                self._apply_stamp_at(gx, gy)
            elif tool == ToolType.BUCKET:
                changes = self.map_model.flood_fill(self.map_model.active_layer_id, gx, gy, self.palette.selected_tile_id)
                if changes:
                    full_changes = [(c[0], c[1], c[2], self.palette.selected_tile_id) for c in changes]
                    self.update_tiles(self.map_model.active_layer_id, full_changes)
                    self.map_modified.emit(full_changes)
            elif tool == ToolType.ADD_OBJECT:
                new_obj = MapObject(name="Obiekt", x=scene_pos.x(), y=scene_pos.y(), layer_id=self.map_model.active_layer_id)
                # Dodanie do modelu robi okno główne przez komendę undo
                self.object_added.emit(new_obj)

        # Zaznaczanie i przeciąganie obiektów (obsługiwane przez Qt) tylko narzędziem Zaznaczanie
        if self.tool_manager.active_tool == ToolType.SELECT:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.MiddleButton or self.tool_manager.active_tool == ToolType.PAN:
            self.is_panning = False

        if event.button() == Qt.MouseButton.RightButton and self.stamp_select_start:
            self._finish_stamp_selection(event)

        if event.button() == Qt.MouseButton.LeftButton:
            tool = self.tool_manager.active_tool
            self.last_stamp_cell = None
            if tool == ToolType.SELECT:
                self._emit_moved_objects()
            elif tool in (ToolType.PENCIL, ToolType.ERASER, ToolType.STAMP) and self.current_stroke_changes:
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

                self._remove_preview_rect()
                self.drag_start_grid = None
                if rect_changes:
                    self.update_tiles(self.map_model.active_layer_id, rect_changes)
                    self.map_modified.emit(rect_changes)

    def _finish_stamp_selection(self, event: QMouseEvent):
        """Zapisuje zaznaczony prostokąt kafelków aktywnej warstwy jako wzór stempla."""
        scene_pos = self.mapToScene(event.pos())
        ts = self.map_model.tile_size
        sx, sy = self.stamp_select_start
        ex, ey = int(scene_pos.x() // ts), int(scene_pos.y() // ts)
        # Ograniczamy prostokąt do granic mapy
        x1 = max(0, min(sx, ex))
        y1 = max(0, min(sy, ey))
        x2 = min(self.map_model.width - 1, max(sx, ex))
        y2 = min(self.map_model.height - 1, max(sy, ey))
        if x1 <= x2 and y1 <= y2:
            self.tool_manager.clipboard_stamp = self.map_model.copy_region(self.map_model.active_layer_id, x1, y1, x2, y2)
        self.stamp_select_start = None
        self._remove_preview_rect()

    def _apply_stamp_at(self, gx: int, gy: int):
        """Maluje wzór stempla tak, że jego lewy górny róg jest w kratce (gx, gy)."""
        self.last_stamp_cell = (gx, gy)
        for dy, row in enumerate(self.tool_manager.clipboard_stamp):
            for dx, tile_id in enumerate(row):
                # Puste pola wzoru (-1) nie nadpisują mapy
                if tile_id >= 0:
                    self._apply_tile_at(gx + dx, gy + dy, tile_id)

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

    def _emit_moved_objects(self):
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

    def _apply_tile_at(self, gx: int, gy: int, tile_id: int):
        if not self.map_model.is_valid_coord(gx, gy):
            return
        old_tile = self.map_model.get_tile(self.map_model.active_layer_id, gx, gy)
        if old_tile != tile_id:
            self.map_model.set_tile(self.map_model.active_layer_id, gx, gy, tile_id)
            self.current_stroke_changes.append((gx, gy, old_tile, tile_id))
            self.update_tile(self.map_model.active_layer_id, gx, gy)

    def update_tile(self, layer_id: str, gx: int, gy: int):
        """Odświeża na scenie jeden kafelek zamiast przebudowywać całą scenę (dużo szybsze)."""
        old_item = self.tile_items.pop((layer_id, gx, gy), None)
        if old_item is not None:
            self.scene.removeItem(old_item)

        layer = self.map_model.get_layer_by_id(layer_id)
        if layer is None or not layer.visible:
            return
        pm = self.palette.get_tile_pixmap(self.map_model.get_tile(layer_id, gx, gy))
        if pm is None:
            return

        ts = self.map_model.tile_size
        pix_item = self.scene.addPixmap(pm)
        pix_item.setPos(gx * ts, gy * ts)
        pix_item.setZValue(self.map_model.layers.index(layer))
        self.tile_items[(layer_id, gx, gy)] = pix_item

    def update_tiles(self, layer_id: str, changes: list):
        for change in changes:
            self.update_tile(layer_id, change[0], change[1])

    def keyPressEvent(self, event):
        # Klawisze działają tylko, gdy są zaznaczone obiekty; inaczej strzałki przewijają widok jak zwykle
        if not self.selected_object_ids():
            super().keyPressEvent(event)
            return

        ts = self.map_model.tile_size
        moves = {
            Qt.Key.Key_Left: (-ts, 0),
            Qt.Key.Key_Right: (ts, 0),
            Qt.Key.Key_Up: (0, -ts),
            Qt.Key.Key_Down: (0, ts),
        }
        if event.key() == Qt.Key.Key_R:
            self.selection_transform_requested.emit(0, 0, 90)
        elif event.key() in moves:
            dx, dy = moves[event.key()]
            self.selection_transform_requested.emit(dx, dy, 0)
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        angle = event.angleDelta().y()
        factor = 1.15 if angle > 0 else 0.85
        self.zoom_by(factor)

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
