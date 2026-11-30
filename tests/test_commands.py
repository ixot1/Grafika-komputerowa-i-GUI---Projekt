from app.map_model import MapModel, MapObject
from app.commands import CommandModifyObjectProps


def test_move_object_command_undo_redo():
    model = MapModel(width=10, height=10)
    obj = MapObject(name="Box", x=10, y=20)
    model.add_object(obj)

    cmd = CommandModifyObjectProps(model, obj.id, {"x": 10, "y": 20}, {"x": 50, "y": 60})
    cmd.redo()
    assert (obj.x, obj.y) == (50, 60)

    cmd.undo()
    assert (obj.x, obj.y) == (10, 20)
