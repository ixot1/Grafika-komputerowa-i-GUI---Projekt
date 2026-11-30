from PySide6.QtGui import QUndoStack
from app.map_model import MapModel, MapObject
from app.commands import CommandPaintTiles, CommandAddObject, CommandRemoveObject, CommandModifyObjectProps


def test_paint_tiles_undo_redo():
    model = MapModel(width=5, height=5)
    layer_id = model.layers[0].id
    changes = [(0, 0, -1, 3), (1, 0, -1, 4)]

    cmd = CommandPaintTiles(model, layer_id, changes)
    cmd.redo()
    assert model.get_tile(layer_id, 0, 0) == 3
    assert model.get_tile(layer_id, 1, 0) == 4

    cmd.undo()
    assert model.get_tile(layer_id, 0, 0) == -1
    assert model.get_tile(layer_id, 1, 0) == -1


def test_paint_tiles_undo_restores_original_when_tile_changed_twice():
    model = MapModel(width=5, height=5)
    layer_id = model.layers[0].id
    # Ten sam kafelek zmieniony dwa razy w jednym pociągnięciu: -1 -> 1 -> 2
    cmd = CommandPaintTiles(model, layer_id, [(2, 2, -1, 1), (2, 2, 1, 2)])

    cmd.redo()
    assert model.get_tile(layer_id, 2, 2) == 2

    cmd.undo()
    assert model.get_tile(layer_id, 2, 2) == -1


def test_add_object_undo_redo():
    model = MapModel()
    obj = MapObject(name="Chest")

    cmd = CommandAddObject(model, obj)
    cmd.redo()
    assert model.get_object_by_id(obj.id) is obj

    cmd.undo()
    assert model.get_object_by_id(obj.id) is None


def test_remove_object_undo_redo():
    model = MapModel()
    obj = MapObject(name="Chest")
    model.add_object(obj)

    cmd = CommandRemoveObject(model, obj)
    cmd.redo()
    assert model.objects == []

    cmd.undo()
    assert model.get_object_by_id(obj.id) is obj


def test_move_object_command_undo_redo():
    model = MapModel(width=10, height=10)
    obj = MapObject(name="Box", x=10, y=20)
    model.add_object(obj)

    cmd = CommandModifyObjectProps(model, obj.id, {"x": 10, "y": 20}, {"x": 50, "y": 60})
    cmd.redo()
    assert (obj.x, obj.y) == (50, 60)

    cmd.undo()
    assert (obj.x, obj.y) == (10, 20)


def test_undo_stack_macro_undoes_all_commands_at_once():
    model = MapModel()
    first, second = MapObject(name="A"), MapObject(name="B")
    stack = QUndoStack()

    # Tak działa wklejanie kilku obiektów: jedno makro = jeden krok cofania
    stack.beginMacro("Paste")
    stack.push(CommandAddObject(model, first))
    stack.push(CommandAddObject(model, second))
    stack.endMacro()
    assert len(model.objects) == 2

    stack.undo()
    assert model.objects == []

    stack.redo()
    assert len(model.objects) == 2
