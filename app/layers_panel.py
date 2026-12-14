from PySide6.QtWidgets import QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout, QInputDialog, QMessageBox
from PySide6.QtCore import Signal, Qt
from app.map_model import MapModel, Layer
from app.localization import LocalizationManager


class LayersPanelWidget(QWidget):
    layer_changed = Signal()

    def __init__(self, map_model: MapModel, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.loc = loc
        self.init_ui()
        self.refresh_layers()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        btn_box = QHBoxLayout()
        # Krótkie napisy na przyciskach (panel jest wąski), pełny opis w dymku
        self.btn_add = QPushButton(f"+ {self.loc.get('add')}")
        self.btn_add.setToolTip(self.loc.get("add_layer"))
        self.btn_add.clicked.connect(self.on_add_layer)
        self.btn_rem = QPushButton(f"- {self.loc.get('delete')}")
        self.btn_rem.setToolTip(self.loc.get("remove_layer"))
        self.btn_rem.clicked.connect(self.on_remove_layer)

        btn_box.addWidget(self.btn_add)
        btn_box.addWidget(self.btn_rem)
        layout.addLayout(btn_box)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        # Checkbox przy warstwie zmienia jej widoczność
        self.list_widget.itemChanged.connect(self.on_item_changed)
        self.list_widget.itemDoubleClicked.connect(self.on_item_double_clicked)
        layout.addWidget(self.list_widget)

        # Przyciski działające na aktywnej (zaznaczonej) warstwie
        edit_box = QHBoxLayout()
        self.btn_lock = QPushButton("🔒")
        self.btn_lock.setToolTip(self.loc.get("layer_lock"))
        self.btn_lock.clicked.connect(self.on_toggle_lock)
        self.btn_up = QPushButton("▲")
        self.btn_up.setToolTip(self.loc.get("layer_up"))
        self.btn_up.clicked.connect(self.on_move_layer_up)
        self.btn_down = QPushButton("▼")
        self.btn_down.setToolTip(self.loc.get("layer_down"))
        self.btn_down.clicked.connect(self.on_move_layer_down)
        self.btn_rename = QPushButton("✏")
        self.btn_rename.setToolTip(self.loc.get("rename_layer"))
        self.btn_rename.clicked.connect(self.on_rename_layer)

        for btn in (self.btn_lock, self.btn_up, self.btn_down, self.btn_rename):
            edit_box.addWidget(btn)
        layout.addLayout(edit_box)

    def refresh_layers(self):
        # Blokujemy sygnały, żeby ustawianie checkboxów nie wywoływało on_item_changed
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        # Lista jest odwrócona: warstwa rysowana na wierzchu jest na górze listy
        for layer in reversed(self.map_model.layers):
            lock_icon = "🔒 " if layer.locked else ""
            item = QListWidgetItem(f"{lock_icon}{layer.name}")
            item.setData(Qt.ItemDataRole.UserRole, layer.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if layer.visible else Qt.CheckState.Unchecked)
            self.list_widget.addItem(item)

            if layer.id == self.map_model.active_layer_id:
                self.list_widget.setCurrentItem(item)
        self.list_widget.blockSignals(False)

    def active_layer(self) -> Layer:
        return self.map_model.get_layer_by_id(self.map_model.active_layer_id)

    def on_item_clicked(self, item: QListWidgetItem):
        layer_id = item.data(Qt.ItemDataRole.UserRole)
        self.map_model.active_layer_id = layer_id
        self.layer_changed.emit()

    def on_item_changed(self, item: QListWidgetItem):
        layer = self.map_model.get_layer_by_id(item.data(Qt.ItemDataRole.UserRole))
        if layer:
            layer.visible = item.checkState() == Qt.CheckState.Checked
            self.layer_changed.emit()

    def on_toggle_lock(self):
        layer = self.active_layer()
        if layer:
            layer.locked = not layer.locked
            self.refresh_layers()
            self.layer_changed.emit()

    def on_move_layer_up(self):
        self.move_active_layer(1)

    def on_move_layer_down(self):
        self.move_active_layer(-1)

    def move_active_layer(self, offset: int):
        if self.map_model.move_layer(self.map_model.active_layer_id, offset):
            self.refresh_layers()
            self.layer_changed.emit()

    def on_item_double_clicked(self, item: QListWidgetItem):
        # Pojedyncze kliknięcie już ustawiło tę warstwę jako aktywną, więc zmieniamy nazwę aktywnej
        self.on_rename_layer()

    def on_rename_layer(self):
        layer = self.active_layer()
        if layer is None:
            return
        name, ok = QInputDialog.getText(self, self.loc.get("rename_layer"), self.loc.get("layer_name"), text=layer.name)
        if ok and name.strip():
            layer.name = name.strip()
            self.refresh_layers()
            self.layer_changed.emit()

    def on_add_layer(self):
        name, ok = QInputDialog.getText(self, self.loc.get("new_layer"), self.loc.get("layer_name"))
        if ok and name:
            self.map_model.add_layer(name)
            self.refresh_layers()
            self.layer_changed.emit()

    def on_remove_layer(self):
        if len(self.map_model.layers) <= 1:
            QMessageBox.warning(self, self.loc.get("error"), self.loc.get("cannot_remove_last_layer"))
            return

        layer = self.active_layer()
        if layer:
            self.map_model.remove_layer(layer.id)
            self.refresh_layers()
            self.layer_changed.emit()
