import pytest
from app.map_model import MapModel, MapObject
from app.project_io import save_project_to_json, load_project_from_json
import os


def test_create_map():
    model = MapModel(name="Test Map", width=20, height=15, tile_size=16)
    assert model.width == 20
    assert model.height == 15
    assert model.tile_size == 16
    assert len(model.layers) == 3


def test_set_and_get_tile():
    model = MapModel(width=10, height=10)
    layer_id = model.layers[0].id
    
    assert model.set_tile(layer_id, 2, 3, 5) is True
    assert model.get_tile(layer_id, 2, 3) == 5

    assert model.set_tile(layer_id, 15, 5, 5) is False
    assert model.get_tile(layer_id, -1, 0) == -1


def test_flood_fill():
    model = MapModel(width=5, height=5)
    layer_id = model.layers[0].id
    
    changes = model.flood_fill(layer_id, 0, 0, 2)
    assert len(changes) == 25
    assert model.get_tile(layer_id, 4, 4) == 2


def test_project_save_load(tmp_path):
    model = MapModel(name="Persist Map", width=10, height=10)
    layer_id = model.layers[0].id
    model.set_tile(layer_id, 1, 1, 42)
    
    obj = MapObject(name="PlayerSpawn", x=100, y=150)
    model.add_object(obj)

    file_path = os.path.join(tmp_path, "test_map.json")
    assert save_project_to_json(model, file_path) is True

    loaded_model = load_project_from_json(file_path)
    assert loaded_model.width == 10
    assert loaded_model.get_tile(loaded_model.layers[0].id, 1, 1) == 42
    assert len(loaded_model.objects) == 1
    assert loaded_model.objects[0].name == "PlayerSpawn"


def test_copy_region():
    model = MapModel(width=5, height=5)
    layer_id = model.layers[0].id
    model.set_tile(layer_id, 1, 1, 7)
    model.set_tile(layer_id, 2, 2, 8)

    assert model.copy_region(layer_id, 1, 1, 2, 2) == [[7, -1], [-1, 8]]


def test_move_layer():
    model = MapModel()
    bottom, middle, top = [layer.id for layer in model.layers]

    assert model.move_layer(bottom, 1) is True
    assert [layer.id for layer in model.layers] == [middle, bottom, top]

    # Najwyższej warstwy nie da się przesunąć wyżej
    assert model.move_layer(top, 1) is False
    assert model.move_layer("missing", 1) is False


def test_duplicate_object():
    obj = MapObject(name="Tree", x=10, y=20, color="#00ff00")
    copy = obj.duplicate(32, 32)

    assert copy.id != obj.id
    assert copy.name == "Tree"
    assert copy.color == "#00ff00"
    assert (copy.x, copy.y) == (42, 52)
    assert (obj.x, obj.y) == (10, 20)


def test_tileset_path_saved_in_project(tmp_path):
    model = MapModel(width=5, height=5, tile_size=16)
    model.tileset_path = "C:/tilesets/forest.png"

    file_path = os.path.join(tmp_path, "map.json")
    save_project_to_json(model, file_path)

    loaded_model = load_project_from_json(file_path)
    assert loaded_model.tileset_path == "C:/tilesets/forest.png"
    assert loaded_model.tile_size == 16
