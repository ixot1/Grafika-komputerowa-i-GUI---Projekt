from PySide6.QtGui import QUndoCommand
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
        # Od końca, bo ten sam kafelek mógł zmienić się kilka razy (np. stemplem) - wtedy wraca pierwotna wartość
        for gx, gy, old_tile, _ in reversed(self.changes):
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
        if obj is None:
            return
        # props to np. {"x": 10, "y": 20}; setattr(obj, "x", 10) działa tak samo jak obj.x = 10
        for name, value in props.items():
            setattr(obj, name, value)

    def redo(self):
        self._apply_props(self.new_props)

    def undo(self):
        self._apply_props(self.old_props)
