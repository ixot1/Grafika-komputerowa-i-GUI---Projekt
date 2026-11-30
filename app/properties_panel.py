from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFormLayout, QLineEdit, QDoubleSpinBox, QCheckBox, QComboBox, QPushButton, QColorDialog
from PySide6.QtCore import Signal
from app.map_model import MapModel, MapObject
from app.localization import LocalizationManager
from typing import Optional


class PropertiesPanelWidget(QWidget):
    property_changed = Signal()

    def __init__(self, map_model: MapModel, loc: LocalizationManager, parent=None):
        super().__init__(parent)
        self.map_model = map_model
        self.loc = loc
        self.current_object: Optional[MapObject] = None
        self.init_ui()

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(4, 4, 4, 4)

        self.title_label = QLabel()
        self.main_layout.addWidget(self.title_label)

        self.form_layout = QFormLayout()
        self.main_layout.addLayout(self.form_layout)
        self.main_layout.addStretch()

        self.show_map_properties()

    def show_map_properties(self):
        self.current_object = None
        self._clear_form()
        self.title_label.setText(f"<b>{self.loc.get('map_properties')}</b>")

        self.txt_map_name = QLineEdit(self.map_model.name)
        self.txt_map_name.editingFinished.connect(self._on_update_map)

        self.form_layout.addRow(self.loc.get("prop_name"), self.txt_map_name)
        self.form_layout.addRow(self.loc.get("prop_grid_width"), QLabel(str(self.map_model.width)))
        self.form_layout.addRow(self.loc.get("prop_grid_height"), QLabel(str(self.map_model.height)))
        self.form_layout.addRow(self.loc.get("prop_tile_size"), QLabel(str(self.map_model.tile_size)))

    def show_object_properties(self, map_obj: MapObject):
        self.current_object = map_obj
        self._clear_form()
        self.title_label.setText(f"<b>{self.loc.get('object')}: {map_obj.name}</b>")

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

        self.spn_scale = QDoubleSpinBox()
        self.spn_scale.setRange(0.1, 10)
        self.spn_scale.setSingleStep(0.1)
        self.spn_scale.setValue(map_obj.scale)
        self.spn_scale.valueChanged.connect(self._on_update_obj)

        # Lista warstw: wyświetlamy nazwę, a w danych elementu trzymamy id warstwy
        self.cmb_layer = QComboBox()
        for layer in self.map_model.layers:
            self.cmb_layer.addItem(layer.name, layer.id)
        self.cmb_layer.setCurrentIndex(max(0, self.cmb_layer.findData(map_obj.layer_id)))
        self.cmb_layer.currentIndexChanged.connect(self._on_update_obj)

        self.chk_vis = QCheckBox()
        self.chk_vis.setChecked(map_obj.visible)
        self.chk_vis.toggled.connect(self._on_update_obj)

        self.form_layout.addRow(self.loc.get("prop_name"), self.txt_name)
        self.form_layout.addRow(self.loc.get("prop_x"), self.spn_x)
        self.form_layout.addRow(self.loc.get("prop_y"), self.spn_y)
        self.form_layout.addRow(self.loc.get("prop_width"), self.spn_w)
        self.form_layout.addRow(self.loc.get("prop_height"), self.spn_h)
        self.form_layout.addRow(self.loc.get("prop_rotation"), self.spn_rot)
        self.form_layout.addRow(self.loc.get("prop_scale"), self.spn_scale)
        self.form_layout.addRow(self.loc.get("prop_layer"), self.cmb_layer)
        self.form_layout.addRow(self.loc.get("prop_visible"), self.chk_vis)

    def _clear_form(self):
        while self.form_layout.count():
            item = self.form_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _on_update_map(self):
        name = self.txt_map_name.text().strip()
        if name and name != self.map_model.name:
            self.map_model.name = name
            self.property_changed.emit()

    def _on_update_obj(self):
        if not self.current_object:
            return
        self.current_object.name = self.txt_name.text()
        self.current_object.x = self.spn_x.value()
        self.current_object.y = self.spn_y.value()
        self.current_object.width = self.spn_w.value()
        self.current_object.height = self.spn_h.value()
        self.current_object.rotation = self.spn_rot.value()
        self.current_object.scale = self.spn_scale.value()
        self.current_object.layer_id = self.cmb_layer.currentData()
        self.current_object.visible = self.chk_vis.isChecked()
        self.property_changed.emit()
