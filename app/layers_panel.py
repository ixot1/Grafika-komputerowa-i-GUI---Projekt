from PySide6.QtWidgets import QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout, QInputDialog, QMessageBox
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
