import os

from PySide6.QtWidgets import (QMainWindow, QDockWidget, QFileDialog, QMessageBox, QInputDialog, QApplication)
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QUndoStack
from PySide6.QtCore import Qt

from app.map_model import MapModel, MapObject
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

# Autorzy wyświetlani w oknie "O programie" (alfabetycznie według nazwiska)
AUTHORS = [
    "Filip Frąszczak",
    "Michał Gębka",
    "Rafał Majchrowski",
    "Jakub Włodarski",
    "Mateusz Wróbel",
]


class MapForgeMainWindow(QMainWindow):
    """Główne okno: tworzy panele i menu oraz łączy je ze sobą przez sygnały.
    Metody są pogrupowane w sekcje tak jak menu: Plik, Edycja, Widok, Ustawienia."""

    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.loc = LocalizationManager(self.settings.get("language", "PL"))
        self.undo_stack = QUndoStack(self)
        self.tool_manager = ToolManager()
        self.map_model = MapModel()

        # Ścieżka pliku, do którego zapisuje "Zapisz" (None = projekt jeszcze niezapisany)
        self.current_file_path = None
        # True, gdy są zmiany, których nie zapisano do pliku (wtedy w tytule jest "*")
        self.is_modified = False
        # Skopiowane obiekty (Kopiuj/Wklej)
        self.object_clipboard = []
        # True na chwilę, gdy wrzucamy na stos namalowane kafelki (patrz on_map_modified)
        self.skip_redraw_on_push = False

        self.resize(1280, 800)
        self.create_panels()
        self.connect_signals()
        self.create_menus()
        self.update_window_title()
        apply_theme(QApplication.instance(), self.settings.get("theme", "dark"))

    # ================================================================
    # Budowa okna: panele, sygnały, menu
    # ================================================================

    def create_panels(self):
        self.palette_widget = TilePaletteWidget(self.loc, self)

        self.canvas_view = CanvasView(self.map_model, self.tool_manager, self.palette_widget, self)
        self.setCentralWidget(self.canvas_view)

        self.toolbar = EditorToolBar(self.tool_manager, self.loc, self)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        self.status_bar = EditorStatusBar(self.loc, self)
        self.setStatusBar(self.status_bar)

        self.properties_widget = PropertiesPanelWidget(self.map_model, self.loc, self)
        self.layers_widget = LayersPanelWidget(self.map_model, self.loc, self)
        self.minimap = MinimapView(self.canvas_view, self)

        # Panele boczne (można je przeciągać i zamykać)
        self.add_dock(self.palette_widget, "tileset_palette", Qt.DockWidgetArea.LeftDockWidgetArea)
        self.dock_minimap = self.add_dock(self.minimap, "minimap", Qt.DockWidgetArea.LeftDockWidgetArea)
        self.dock_minimap.setVisible(self.settings.get("minimap_visible", True))
        self.add_dock(self.properties_widget, "properties", Qt.DockWidgetArea.RightDockWidgetArea)
        self.add_dock(self.layers_widget, "layer_manager", Qt.DockWidgetArea.RightDockWidgetArea)

    def add_dock(self, widget, title_key: str, area) -> QDockWidget:
        """Wstawia widget jako panel boczny z tytułem z tłumaczeń."""
        dock = QDockWidget(self.loc.get(title_key), self)
        dock.setWidget(widget)
        self.addDockWidget(area, dock)
        return dock

    def connect_signals(self):
        # Płótno -> okno główne
        self.canvas_view.cursor_moved.connect(self.status_bar.update_coords)
        self.canvas_view.zoom_changed.connect(self.status_bar.update_zoom)
        self.canvas_view.map_modified.connect(self.on_map_modified)
        self.canvas_view.object_selected.connect(self.on_object_selected)
        self.canvas_view.object_moved.connect(self.on_object_moved)
        self.canvas_view.add_object_requested.connect(self.on_add_object_requested)
        self.canvas_view.selection_transform_requested.connect(self.on_transform_selected)
        self.canvas_view.status_message.connect(self.show_status_message)

        # Panele -> okno główne
        self.toolbar.tool_changed.connect(self.status_bar.update_tool)
        self.palette_widget.tileset_imported.connect(self.on_tileset_imported)
        self.palette_widget.tile_size_changed.connect(self.on_tile_size_changed)
        self.palette_widget.pattern_selected.connect(self.on_palette_pattern_selected)
        self.layers_widget.layer_changed.connect(self.on_panel_changed)
        self.properties_widget.property_changed.connect(self.on_panel_changed)

        # Po każdej zmianie na stosie cofania (nowa zmiana, Ctrl+Z, Ctrl+Y) odświeżamy widok
        self.undo_stack.indexChanged.connect(self.on_undo_index_changed)

    def show_status_message(self, loc_key: str):
        """Pokazuje na pasku stanu przetłumaczony komunikat przez 6 sekund.
        W tekście można użyć {layer} - wstawi się nazwa aktywnej warstwy."""
        layer = self.map_model.get_layer_by_id(self.map_model.active_layer_id)
        layer_name = layer.name if layer else ""
        self.status_bar.showMessage(self.loc.get(loc_key, layer=layer_name), 6000)

    def add_menu_action(self, menu, loc_key: str, slot, shortcut: str = "") -> QAction:
        """Tworzy pozycję menu z tekstem z tłumaczeń, podpina ją pod funkcję slot i dodaje skrót."""
        act = QAction(self.loc.get(loc_key), self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(slot)
        menu.addAction(act)
        return act

    def create_menus(self):
        mb = self.menuBar()

        # --- Plik ---
        menu_file = mb.addMenu(self.loc.get("file"))
        self.add_menu_action(menu_file, "new_project", self.on_new_project, "Ctrl+N")
        self.add_menu_action(menu_file, "open_project", self.on_open_project, "Ctrl+O")
        self.add_menu_action(menu_file, "save", self.on_save_project, "Ctrl+S")
        self.add_menu_action(menu_file, "save_as", self.on_save_project_as, "Ctrl+Shift+S")
        menu_file.addSeparator()
        self.add_menu_action(menu_file, "import_tileset", self.palette_widget.on_import_clicked)
        self.add_menu_action(menu_file, "import_tiled", self.on_import_tiled)
        self.add_menu_action(menu_file, "export_png", self.on_export_png)
        menu_file.addSeparator()
        self.add_menu_action(menu_file, "exit", self.close)

        # --- Edycja ---
        menu_edit = mb.addMenu(self.loc.get("edit"))
        # Cofnij/Ponów to gotowe akcje ze stosu cofania (same się wyszarzają, gdy nie ma czego cofnąć)
        act_undo = self.undo_stack.createUndoAction(self, self.loc.get("undo"))
        act_undo.setShortcut(QKeySequence("Ctrl+Z"))
        menu_edit.addAction(act_undo)
        act_redo = self.undo_stack.createRedoAction(self, self.loc.get("redo"))
        act_redo.setShortcut(QKeySequence("Ctrl+Y"))
        menu_edit.addAction(act_redo)
        menu_edit.addSeparator()
        self.add_menu_action(menu_edit, "copy", self.on_copy, "Ctrl+C")
        self.add_menu_action(menu_edit, "paste", self.on_paste, "Ctrl+V")
        self.add_menu_action(menu_edit, "delete", self.on_delete_selected, "Del")
        self.add_menu_action(menu_edit, "select_all", self.on_select_all, "Ctrl+A")

        # --- Widok ---
        menu_view = mb.addMenu(self.loc.get("view"))
        act_zoom_in = self.add_menu_action(menu_view, "zoom_in", self.canvas_view.zoom_in)
        # Ctrl+= działa na klawiaturze bez wciskania Shift (ten sam klawisz co "+")
        act_zoom_in.setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        self.add_menu_action(menu_view, "zoom_out", self.canvas_view.zoom_out, "Ctrl+-")
        self.add_menu_action(menu_view, "fit_window", self.canvas_view.fit_map, "Ctrl+0")
        menu_view.addSeparator()
        # Pozycje z "ptaszkiem": po kliknięciu funkcja dostaje True (zaznaczone) albo False
        act_grid = self.add_menu_action(menu_view, "toggle_grid", self.on_toggle_grid)
        act_grid.setCheckable(True)
        act_grid.setChecked(True)
        # Gotowa akcja z panelu: zaznaczona, gdy panel jest widoczny; klik pokazuje/ukrywa minimapę
        act_minimap = self.dock_minimap.toggleViewAction()
        act_minimap.setText(self.loc.get("toggle_minimap"))
        act_minimap.toggled.connect(self.on_minimap_toggled)
        menu_view.addAction(act_minimap)
        act_snap = self.add_menu_action(menu_view, "snap_to_grid", self.on_toggle_snap)
        act_snap.setCheckable(True)

        # --- Ustawienia ---
        menu_settings = mb.addMenu(self.loc.get("settings"))
        menu_theme = menu_settings.addMenu(self.loc.get("theme"))
        themes = [("dark", "theme_dark"), ("light", "theme_light"), ("contrast", "theme_contrast")]
        self.add_choice_actions(menu_theme, themes, self.settings.get("theme"), self.on_theme_selected)
        menu_language = menu_settings.addMenu(self.loc.get("language"))
        languages = [("PL", "lang_pl"), ("EN", "lang_en")]
        self.add_choice_actions(menu_language, languages, self.loc.lang, self.on_language_selected)

        # --- Pomoc ---
        menu_help = mb.addMenu(self.loc.get("help"))
        self.add_menu_action(menu_help, "about", self.on_about)

    def add_choice_actions(self, menu, choices: list, current_value: str, slot):
        """Dodaje do menu listę opcji, z których zaznaczona może być tylko jedna (np. motywy).
        choices to lista par (wartość, klucz tłumaczenia). Po kliknięciu slot dostaje klikniętą akcję,
        a jej wartość odczytuje przez action.data()."""
        group = QActionGroup(self)
        group.triggered.connect(slot)
        for value, loc_key in choices:
            act = QAction(self.loc.get(loc_key), self)
            act.setCheckable(True)
            act.setChecked(value == current_value)
            act.setData(value)
            group.addAction(act)
            menu.addAction(act)

    # ================================================================
    # Plik: nowy, otwórz, zapisz, import, eksport
    # ================================================================

    def on_new_project(self):
        if not self.maybe_save():
            return
        # getInt(okno, tytuł, opis, wartość domyślna, minimum, maksimum); ok = False po kliknięciu Anuluj
        w, ok = QInputDialog.getInt(self, self.loc.get("new_project"), self.loc.get("map_width"), 40, 5, 500)
        if not ok:
            return
        h, ok = QInputDialog.getInt(self, self.loc.get("new_project"), self.loc.get("map_height"), 30, 5, 500)
        if not ok:
            return

        # Nowy projekt zachowuje aktualny tileset i rozmiar kafelka z palety
        new_model = MapModel(width=w, height=h, tile_size=self.palette_widget.tile_size)
        new_model.tileset_path = self.palette_widget.tileset_path
        self.set_map_model(new_model)

    def on_open_project(self):
        if not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, self.loc.get("open_project"), "", "JSON MapForge (*.json)")
        if not path:
            return
        try:
            self.set_map_model(load_project_from_json(path), path)
        except Exception as e:
            QMessageBox.critical(self, self.loc.get("error"), self.loc.get("load_failed", error=e))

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

    def on_import_tiled(self):
        if not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, self.loc.get("import_tiled"), "", "Tiled (*.tmj *.json)")
        if not path:
            return
        try:
            model, warnings = import_tiled_tmj(path)
        except Exception as e:
            QMessageBox.critical(self, self.loc.get("error"), str(e))
            return
        self.set_map_model(model)
        if warnings:
            lines = [self.loc.get("tiled_warn_header")]
            for key in warnings:
                lines.append(f"• {self.loc.get(key)}")
            QMessageBox.warning(self, self.loc.get("warning"), "\n".join(lines))

    def on_export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, self.loc.get("export_png"), "", "PNG (*.png)")
        if not path:
            return
        if export_map_to_png(self.map_model, self.palette_widget, path):
            QMessageBox.information(self, self.loc.get("export_png"), self.loc.get("export_done"))
        else:
            QMessageBox.critical(self, self.loc.get("error"), self.loc.get("export_failed", path=path))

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
        self.status_bar.update_map_size(map_model.width, map_model.height, map_model.tile_size)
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

    def on_palette_pattern_selected(self, pattern: list):
        """W palecie zaznaczono kafelki. Kilka kafelków -> malujemy nimi Stemplem.
        Jeden kafelek -> zwykłe malowanie (ze Stempla przełączamy na Ołówek)."""
        if len(pattern) > 1 or len(pattern[0]) > 1:
            self.tool_manager.clipboard_stamp = pattern
            self.toolbar.select_tool(ToolType.STAMP)
            self.show_status_message("stamp_pattern_saved")
        elif self.tool_manager.active_tool == ToolType.STAMP:
            self.toolbar.select_tool(ToolType.PENCIL)

    def on_tile_size_changed(self, size: int):
        self.map_model.tile_size = size
        self.canvas_view.redraw_scene()
        self.status_bar.update_map_size(self.map_model.width, self.map_model.height, size)
        self.set_modified(True)

    # ================================================================
    # Niezapisane zmiany: gwiazdka w tytule i pytanie "Zapisać zmiany?"
    # ================================================================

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
        # Qt wywołuje tę metodę przy zamykaniu okna; event.ignore() przerywa zamykanie
        if self.maybe_save():
            event.accept()
        else:
            event.ignore()

    # ================================================================
    # Edycja: kopiuj, wklej, usuń, zaznacz wszystko
    # ================================================================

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
        # Makro łączy kilka komend w jeden krok cofania
        self.undo_stack.beginMacro(self.loc.get("paste"))
        for map_obj in pasted:
            self.undo_stack.push(CommandAddObject(self.map_model, map_obj))
        self.undo_stack.endMacro()
        self.canvas_view.select_objects([obj.id for obj in pasted])

    def on_delete_selected(self):
        obj_ids = self.canvas_view.selected_object_ids()
        if not obj_ids:
            return
        self.undo_stack.beginMacro(self.loc.get("delete"))
        for obj_id in obj_ids:
            map_obj = self.map_model.get_object_by_id(obj_id)
            if map_obj:
                self.undo_stack.push(CommandRemoveObject(self.map_model, map_obj))
        self.undo_stack.endMacro()

    def on_select_all(self):
        self.canvas_view.select_objects([obj.id for obj in self.map_model.objects])

    # ================================================================
    # Zmiany mapy i obiektów (sygnały z płótna i paneli)
    # ================================================================

    def on_map_modified(self, changes: list):
        """Płótno skończyło malowanie - zapisujemy zmiany kafelków jako jeden krok cofania."""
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

    def on_panel_changed(self):
        """Coś zmieniono w panelu warstw lub właściwości: przerysowujemy mapę i oznaczamy zmiany."""
        self.canvas_view.redraw_scene()
        self.set_modified(True)

    def on_add_object_requested(self, x: float, y: float):
        """Narzędzie Dodawanie obiektu kliknęło w punkt (x, y) - tworzymy tam nowy obiekt."""
        map_obj = MapObject(name=self.loc.get("object"), x=x, y=y, layer_id=self.map_model.active_layer_id)
        self.undo_stack.push(CommandAddObject(self.map_model, map_obj))
        self.canvas_view.select_objects([map_obj.id])

    def on_object_selected(self, map_obj):
        # None oznacza, że nic nie jest zaznaczone - wtedy pokazujemy właściwości mapy
        if map_obj is None:
            self.properties_widget.show_map_properties()
        else:
            self.properties_widget.show_object_properties(map_obj)

    def on_object_moved(self, obj_id: str, new_x: float, new_y: float):
        """Obiekt został przeciągnięty myszą - zapisujemy nową pozycję w modelu (z cofaniem)."""
        map_obj = self.map_model.get_object_by_id(obj_id)
        if map_obj is None:
            return
        old_props = {"x": map_obj.x, "y": map_obj.y}
        new_props = {"x": new_x, "y": new_y}
        # push() od razu wykonuje redo(), więc nowa pozycja trafia do modelu
        self.undo_stack.push(CommandModifyObjectProps(self.map_model, obj_id, old_props, new_props))
        self.refresh_properties_panel([obj_id])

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
        self.refresh_properties_panel(obj_ids)

    def refresh_properties_panel(self, changed_ids: list):
        """Odświeża pola panelu właściwości, jeśli pokazuje on jeden ze zmienionych obiektów."""
        current = self.properties_widget.current_object
        if current is not None and current.id in changed_ids:
            self.properties_widget.show_object_properties(current)

    # ================================================================
    # Widok: siatka, przyciąganie, minimapa
    # ================================================================

    def on_toggle_grid(self, checked: bool):
        self.canvas_view.grid_visible = checked
        self.canvas_view.redraw_scene()

    def on_toggle_snap(self, checked: bool):
        self.canvas_view.snap_to_grid = checked

    def on_minimap_toggled(self, visible: bool):
        self.settings["minimap_visible"] = visible
        save_settings(self.settings)

    # ================================================================
    # Ustawienia i pomoc
    # ================================================================

    def on_theme_selected(self, action: QAction):
        theme_name = action.data()
        apply_theme(QApplication.instance(), theme_name)
        self.settings["theme"] = theme_name
        save_settings(self.settings)

    def on_language_selected(self, action: QAction):
        lang = action.data()
        if lang == self.loc.lang:
            return
        self.settings["language"] = lang
        save_settings(self.settings)
        # Teksty interfejsu są ustawiane przy starcie, więc nowy język działa po ponownym uruchomieniu.
        # Komunikat pokazujemy już w wybranym języku.
        new_loc = LocalizationManager(lang)
        QMessageBox.information(self, new_loc.get("language"), new_loc.get("restart_required"))

    def on_about(self):
        authors = "<br>".join(AUTHORS)
        text = (
            f"<h3>MapForge 2D</h3>"
            f"<p>{self.loc.get('about_description')}</p>"
            f"<p><b>{self.loc.get('authors')}:</b><br>{authors}</p>"
        )
        QMessageBox.about(self, self.loc.get("about"), text)
