import os

from PySide6.QtWidgets import (QMainWindow, QDockWidget, QFileDialog, QMessageBox, QInputDialog, QApplication)
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QUndoStack
from PySide6.QtCore import Qt

from app.map_model import MapModel
from app.canvas import CanvasView
from app.minimap import MinimapView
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
from app.commands import CommandPaintTiles, CommandModifyObjectProps, CommandAddObject, CommandRemoveObject

# Autorzy wyświetlani w oknie "O programie"
AUTHORS = ["Jakub Włodarski"]


class MapForgeMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.loc = LocalizationManager(self.settings.get("language", "PL"))
        self.undo_stack = QUndoStack(self)

        self.map_model = MapModel()
        # Ścieżka pliku, do którego zapisuje "Zapisz" (None = projekt jeszcze niezapisany)
        self.current_file_path = None
        # True, gdy są zmiany, których nie zapisano do pliku (wtedy w tytule jest "*")
        self.is_modified = False
        self.tool_manager = ToolManager()

        self.init_ui()
        self.update_window_title()
        apply_theme(QApplication.instance(), self.settings.get("theme", "dark"))

    def init_ui(self):
        self.resize(1280, 800)

        self.palette_widget = TilePaletteWidget(self)

        self.canvas_view = CanvasView(self.map_model, self.tool_manager, self.palette_widget, self)
        self.setCentralWidget(self.canvas_view)

        self.canvas_view.cursor_moved.connect(self.on_cursor_moved)
        self.canvas_view.zoom_changed.connect(self.on_zoom_changed)
        self.canvas_view.map_modified.connect(self.on_map_modified)
        self.canvas_view.object_selected.connect(self.on_object_selected)
        self.canvas_view.object_moved.connect(self.on_object_moved)
        self.canvas_view.object_added.connect(self.on_object_added)
        self.canvas_view.selection_transform_requested.connect(self.on_transform_selected)
        # Skopiowane obiekty (Kopiuj/Wklej)
        self.object_clipboard = []

        self.palette_widget.tileset_imported.connect(self.on_tileset_imported)
        self.palette_widget.tile_size_changed.connect(self.on_tile_size_changed)

        self.toolbar = EditorToolBar(self.tool_manager, self.loc, self)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        self.status_bar = EditorStatusBar(self.loc, self)
        self.setStatusBar(self.status_bar)
        self.toolbar.tool_changed.connect(self.status_bar.update_tool)

        self.dock_palette = QDockWidget(self.loc.get("tileset_palette"), self)
        self.dock_palette.setWidget(self.palette_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock_palette)

        self.properties_widget = PropertiesPanelWidget(self.map_model, self.loc, self)
        self.dock_props = QDockWidget(self.loc.get("properties"), self)
        self.dock_props.setWidget(self.properties_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_props)

        self.layers_widget = LayersPanelWidget(self.map_model, self.loc, self)
        self.dock_layers = QDockWidget(self.loc.get("layer_manager"), self)
        self.dock_layers.setWidget(self.layers_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_layers)

        self.minimap = MinimapView(self.canvas_view, self)
        self.dock_minimap = QDockWidget(self.loc.get("minimap"), self)
        self.dock_minimap.setWidget(self.minimap)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock_minimap)
        self.dock_minimap.setVisible(self.settings.get("minimap_visible", True))

        self.layers_widget.layer_changed.connect(self.canvas_view.redraw_scene)
        self.layers_widget.layer_changed.connect(lambda: self.set_modified(True))
        self.properties_widget.property_changed.connect(self.canvas_view.redraw_scene)
        self.properties_widget.property_changed.connect(lambda: self.set_modified(True))
        # Po cofnięciu/ponowieniu model się zmienia, więc trzeba przerysować mapę
        self.skip_redraw_on_push = False
        self.undo_stack.indexChanged.connect(self.on_undo_index_changed)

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

        act_save_as = QAction(self.loc.get("save_as"), self)
        act_save_as.setShortcut(QKeySequence("Ctrl+Shift+S"))
        act_save_as.triggered.connect(self.on_save_project_as)
        menu_file.addAction(act_save_as)

        menu_file.addSeparator()
        act_tileset = QAction(self.loc.get("import_tileset"), self)
        act_tileset.triggered.connect(self.palette_widget.on_import_clicked)
        menu_file.addAction(act_tileset)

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

        menu_edit.addSeparator()
        act_copy = QAction(self.loc.get("copy"), self)
        act_copy.setShortcut(QKeySequence("Ctrl+C"))
        act_copy.triggered.connect(self.on_copy)
        menu_edit.addAction(act_copy)

        act_paste = QAction(self.loc.get("paste"), self)
        act_paste.setShortcut(QKeySequence("Ctrl+V"))
        act_paste.triggered.connect(self.on_paste)
        menu_edit.addAction(act_paste)

        act_delete = QAction(self.loc.get("delete"), self)
        act_delete.setShortcut(QKeySequence("Del"))
        act_delete.triggered.connect(self.on_delete_selected)
        menu_edit.addAction(act_delete)

        act_select_all = QAction(self.loc.get("select_all"), self)
        act_select_all.setShortcut(QKeySequence("Ctrl+A"))
        act_select_all.triggered.connect(self.on_select_all)
        menu_edit.addAction(act_select_all)

        menu_view = mb.addMenu(self.loc.get("view"))
        act_zoom_in = QAction(self.loc.get("zoom_in"), self)
        # Ctrl+= działa na klawiaturze bez wciskania Shift (ten sam klawisz co "+")
        act_zoom_in.setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        act_zoom_in.triggered.connect(lambda: self.canvas_view.zoom_by(1.15))
        menu_view.addAction(act_zoom_in)

        act_zoom_out = QAction(self.loc.get("zoom_out"), self)
        act_zoom_out.setShortcut(QKeySequence("Ctrl+-"))
        act_zoom_out.triggered.connect(lambda: self.canvas_view.zoom_by(0.85))
        menu_view.addAction(act_zoom_out)

        act_fit = QAction(self.loc.get("fit_window"), self)
        act_fit.setShortcut(QKeySequence("Ctrl+0"))
        act_fit.triggered.connect(self.canvas_view.fit_map)
        menu_view.addAction(act_fit)

        menu_view.addSeparator()
        act_grid = QAction(self.loc.get("toggle_grid"), self)
        act_grid.setCheckable(True)
        act_grid.setChecked(True)
        act_grid.triggered.connect(self.on_toggle_grid)
        menu_view.addAction(act_grid)

        # Gotowa akcja z panelu: zaznaczona, gdy panel jest widoczny; klik pokazuje/ukrywa minimapę
        act_minimap = self.dock_minimap.toggleViewAction()
        act_minimap.setText(self.loc.get("toggle_minimap"))
        act_minimap.toggled.connect(self.on_minimap_toggled)
        menu_view.addAction(act_minimap)

        act_snap = QAction(self.loc.get("snap_to_grid"), self)
        act_snap.setCheckable(True)
        act_snap.toggled.connect(lambda checked: setattr(self.canvas_view, "snap_to_grid", checked))
        menu_view.addAction(act_snap)

        menu_settings = mb.addMenu(self.loc.get("settings"))
        menu_theme = menu_settings.addMenu(self.loc.get("theme"))
        # QActionGroup sprawia, że zaznaczona może być tylko jedna opcja naraz
        theme_group = QActionGroup(self)
        for theme_name, loc_key in [("dark", "theme_dark"), ("light", "theme_light"), ("contrast", "theme_contrast")]:
            act = QAction(self.loc.get(loc_key), self)
            act.setCheckable(True)
            act.setChecked(self.settings.get("theme") == theme_name)
            act.triggered.connect(lambda checked, t=theme_name: self.on_theme_selected(t))
            theme_group.addAction(act)
            menu_theme.addAction(act)

        menu_language = menu_settings.addMenu(self.loc.get("language"))
        language_group = QActionGroup(self)
        for lang, loc_key in [("PL", "lang_pl"), ("EN", "lang_en")]:
            act = QAction(self.loc.get(loc_key), self)
            act.setCheckable(True)
            act.setChecked(self.loc.lang == lang)
            act.triggered.connect(lambda checked, l=lang: self.on_language_selected(l))
            language_group.addAction(act)
            menu_language.addAction(act)

        menu_help = mb.addMenu(self.loc.get("help"))
        act_about = QAction(self.loc.get("about"), self)
        act_about.triggered.connect(self.on_about)
        menu_help.addAction(act_about)

    def on_cursor_moved(self, gx: int, gy: int):
        self.status_bar.update_coords(gx, gy)

    def on_zoom_changed(self, zoom: int):
        self.status_bar.update_zoom(zoom)

    def on_map_modified(self, changes: list):
        cmd = CommandPaintTiles(self.map_model, self.map_model.active_layer_id, changes)
        # Płótno już samo zaktualizowało namalowane kafelki, więc przy push() nie przebudowujemy sceny
        self.skip_redraw_on_push = True
        self.undo_stack.push(cmd)
        self.skip_redraw_on_push = False

    def on_undo_index_changed(self):
        self.set_modified(True)
        if not self.skip_redraw_on_push:
            self.canvas_view.redraw_scene()
        # Jeśli pokazywany obiekt zniknął z mapy (usunięcie, cofnięcie dodania), pokazujemy właściwości mapy
        current = self.properties_widget.current_object
        if current is not None and current not in self.map_model.objects:
            self.properties_widget.show_map_properties()

    def on_object_added(self, map_obj):
        self.undo_stack.push(CommandAddObject(self.map_model, map_obj))
        self.canvas_view.select_objects([map_obj.id])

    def on_delete_selected(self):
        obj_ids = self.canvas_view.selected_object_ids()
        if not obj_ids:
            return
        # Makro łączy usunięcie kilku obiektów w jeden krok cofania
        self.undo_stack.beginMacro(self.loc.get("delete"))
        for obj_id in obj_ids:
            map_obj = self.map_model.get_object_by_id(obj_id)
            if map_obj:
                self.undo_stack.push(CommandRemoveObject(self.map_model, map_obj))
        self.undo_stack.endMacro()

    def on_copy(self):
        self.object_clipboard = []
        for obj_id in self.canvas_view.selected_object_ids():
            map_obj = self.map_model.get_object_by_id(obj_id)
            if map_obj:
                # Zapisujemy kopię, żeby późniejsze zmiany oryginału nie zmieniały schowka
                self.object_clipboard.append(map_obj.duplicate())

    def on_paste(self):
        if not self.object_clipboard:
            return
        # Wklejone obiekty przesuwamy o jeden kafelek, żeby nie leżały dokładnie na oryginałach
        ts = self.map_model.tile_size
        pasted = [obj.duplicate(ts, ts) for obj in self.object_clipboard]
        self.undo_stack.beginMacro(self.loc.get("paste"))
        for map_obj in pasted:
            self.undo_stack.push(CommandAddObject(self.map_model, map_obj))
        self.undo_stack.endMacro()
        self.canvas_view.select_objects([obj.id for obj in pasted])

    def on_transform_selected(self, dx: float, dy: float, d_rotation: float):
        """Przesuwa i/lub obraca zaznaczone obiekty (klawisze strzałek i R)."""
        obj_ids = self.canvas_view.selected_object_ids()
        if not obj_ids:
            return
        self.undo_stack.beginMacro(self.loc.get("modify_objects"))
        for obj_id in obj_ids:
            map_obj = self.map_model.get_object_by_id(obj_id)
            if map_obj is None:
                continue
            old_props = {"x": map_obj.x, "y": map_obj.y, "rotation": map_obj.rotation}
            new_props = {"x": map_obj.x + dx, "y": map_obj.y + dy, "rotation": (map_obj.rotation + d_rotation) % 360}
            self.undo_stack.push(CommandModifyObjectProps(self.map_model, obj_id, old_props, new_props))
        self.undo_stack.endMacro()
        # Odświeżamy pola w panelu, jeśli pokazuje jeden ze zmienionych obiektów
        current = self.properties_widget.current_object
        if current is not None and current.id in obj_ids:
            self.properties_widget.show_object_properties(current)

    def on_select_all(self):
        self.canvas_view.select_objects([obj.id for obj in self.map_model.objects])

    def set_modified(self, modified: bool):
        self.is_modified = modified
        self.update_window_title()

    def update_window_title(self):
        if self.current_file_path:
            name = os.path.basename(self.current_file_path)
        else:
            name = self.loc.get("untitled")
        star = "*" if self.is_modified else ""
        self.setWindowTitle(f"{star}{name} — {self.loc.get('app_title')}")

    def maybe_save(self) -> bool:
        """Pyta, czy zapisać zmiany. Zwraca False, jeśli użytkownik anulował dalszą akcję."""
        if not self.is_modified:
            return True
        answer = QMessageBox.question(
            self, self.loc.get("app_title"), self.loc.get("unsaved_changes"),
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.on_save_project()
        return answer == QMessageBox.StandardButton.Discard

    def closeEvent(self, event):
        if self.maybe_save():
            event.accept()
        else:
            event.ignore()

    def on_object_selected(self, map_obj):
        # None oznacza, że nic nie jest zaznaczone - wtedy pokazujemy właściwości mapy
        if map_obj is None:
            self.properties_widget.show_map_properties()
        else:
            self.properties_widget.show_object_properties(map_obj)

    def on_object_moved(self, obj_id: str, new_x: float, new_y: float):
        map_obj = self.map_model.get_object_by_id(obj_id)
        if map_obj is None:
            return
        old_props = {"x": map_obj.x, "y": map_obj.y}
        new_props = {"x": new_x, "y": new_y}
        # push() od razu wykonuje redo(), więc nowa pozycja trafia do modelu
        self.undo_stack.push(CommandModifyObjectProps(self.map_model, obj_id, old_props, new_props))
        # Odświeżamy pola X/Y, jeśli panel pokazuje właśnie ten obiekt
        if self.properties_widget.current_object is map_obj:
            self.properties_widget.show_object_properties(map_obj)

    def on_theme_selected(self, theme_name: str):
        apply_theme(QApplication.instance(), theme_name)
        self.settings["theme"] = theme_name
        save_settings(self.settings)

    def on_language_selected(self, lang: str):
        if lang == self.loc.lang:
            return
        self.settings["language"] = lang
        save_settings(self.settings)
        # Teksty interfejsu są ustawiane przy starcie, więc nowy język działa po ponownym uruchomieniu.
        # Komunikat pokazujemy już w wybranym języku.
        new_loc = LocalizationManager(lang)
        QMessageBox.information(self, new_loc.get("language"), new_loc.get("restart_required"))

    def on_about(self):
        text = (
            f"<h3>MapForge 2D</h3>"
            f"<p>{self.loc.get('about_description')}</p>"
            f"<p><b>{self.loc.get('authors')}:</b><br>{'<br>'.join(AUTHORS)}</p>"
        )
        QMessageBox.about(self, self.loc.get("about"), text)

    def on_minimap_toggled(self, visible: bool):
        self.settings["minimap_visible"] = visible
        save_settings(self.settings)

    def on_toggle_grid(self, checked: bool):
        self.canvas_view.grid_visible = checked
        self.canvas_view.redraw_scene()

    def on_new_project(self):
        if not self.maybe_save():
            return
        w, ok1 = QInputDialog.getInt(self, "Szerokość", "Szerokość siatki:", 40, 5, 500)
        if not ok1: return
        h, ok2 = QInputDialog.getInt(self, "Wysokość", "Wysokość siatki:", 30, 5, 500)
        if not ok2: return

        # Nowy projekt zachowuje aktualny tileset i rozmiar kafelka z palety
        new_model = MapModel(width=w, height=h, tile_size=self.palette_widget.tile_size)
        new_model.tileset_path = self.palette_widget.tileset_path
        self.set_map_model(new_model)

    def set_map_model(self, map_model: MapModel, file_path=None):
        """Podmienia model mapy we wszystkich panelach (nowy projekt, otwarcie, import)."""
        self.map_model = map_model
        self.current_file_path = file_path
        self.canvas_view.map_model = map_model
        self.layers_widget.map_model = map_model
        self.properties_widget.map_model = map_model
        # Komendy na stosie dotyczą starego modelu, więc trzeba je usunąć
        self.undo_stack.clear()
        self.load_tileset_for_model()
        self.canvas_view.redraw_scene()
        self.layers_widget.refresh_layers()
        self.properties_widget.show_map_properties()
        # Wyczyszczenie stosu undo ustawiło flagę zmian, a świeży projekt jest niezmieniony
        self.set_modified(False)

    def load_tileset_for_model(self):
        """Ustawia w palecie rozmiar kafelka i tileset zapisany w modelu."""
        self.palette_widget.set_tile_size(self.map_model.tile_size)
        path = self.map_model.tileset_path
        if not path:
            self.palette_widget.use_fallback_tileset()
        elif not os.path.exists(path) or not self.palette_widget.load_tileset(path):
            QMessageBox.warning(self, self.loc.get("warning"), self.loc.get("tileset_missing", path=path))
            self.palette_widget.use_fallback_tileset()

    def on_tileset_imported(self, path: str):
        pm = self.palette_widget.tileset_pixmap
        ts = self.palette_widget.tile_size
        # Jeśli obrazek nie dzieli się na całe kafelki, końcówki po prawej/na dole zostaną pominięte
        if pm.width() % ts != 0 or pm.height() % ts != 0:
            QMessageBox.warning(self, self.loc.get("warning"),
                                self.loc.get("tileset_size_mismatch", w=pm.width(), h=pm.height(), ts=ts))
        self.map_model.tileset_path = path
        self.canvas_view.redraw_scene()
        self.set_modified(True)

    def on_tile_size_changed(self, size: int):
        self.map_model.tile_size = size
        self.canvas_view.redraw_scene()
        self.set_modified(True)

    def on_save_project(self) -> bool:
        """Zapisuje do bieżącego pliku. Zwraca True, jeśli projekt został zapisany."""
        if self.current_file_path is None:
            return self.on_save_project_as()
        return self.save_to_file(self.current_file_path)

    def on_save_project_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(self, self.loc.get("save_as"), "", "JSON MapForge (*.json)")
        if not path:
            return False
        return self.save_to_file(path)

    def save_to_file(self, path: str) -> bool:
        if not save_project_to_json(self.map_model, path):
            QMessageBox.critical(self, self.loc.get("error"), self.loc.get("save_failed", path=path))
            return False
        self.current_file_path = path
        self.set_modified(False)
        self.status_bar.showMessage(self.loc.get("project_saved", path=path), 3000)
        return True

    def on_open_project(self):
        if not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Otwórz projekt", "", "JSON MapForge (*.json)")
        if path:
            try:
                self.set_map_model(load_project_from_json(path), path)
            except Exception as e:
                QMessageBox.critical(self, "Błąd", f"Nie udało się wczytać pliku: {e}")

    def on_export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "Eksportuj do PNG", "", "Obraz PNG (*.png)")
        if path:
            export_map_to_png(self.map_model, self.palette_widget, path)
            QMessageBox.information(self, "Eksport", "Mapa wyeksportowana pomyślnie!")

    def on_import_tiled(self):
        if not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Importuj Tiled TMJ", "", "Tiled Map (*.tmj *.json)")
        if path:
            try:
                model, warnings = import_tiled_tmj(path)
            except Exception as e:
                QMessageBox.critical(self, self.loc.get("error"), str(e))
                return
            self.set_map_model(model)
            if warnings:
                lines = [self.loc.get("tiled_warn_header")] + [f"• {self.loc.get(key)}" for key in warnings]
                QMessageBox.warning(self, self.loc.get("warning"), "\n".join(lines))
