import json
import os
from app.tiled_import import import_tiled_tmj


def _write_tmj(tmp_path, data: dict) -> str:
    file_path = os.path.join(tmp_path, "map.tmj").replace("\\", "/")
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return file_path


def test_import_simple_map(tmp_path):
    path = _write_tmj(tmp_path, {
        "width": 2, "height": 2, "tilewidth": 16, "orientation": "orthogonal",
        "layers": [{"type": "tilelayer", "name": "Ground", "data": [1, 0, 0, 3]}]
    })
    model, warnings = import_tiled_tmj(path)

    assert warnings == []
    assert model.tile_size == 16
    assert model.layers[0].name == "Ground"
    # W Tiled 0 oznacza pusty kafelek, a numeracja zaczyna się od 1
    assert model.get_tile(model.layers[0].id, 0, 0) == 0
    assert model.get_tile(model.layers[0].id, 1, 0) == -1
    assert model.get_tile(model.layers[0].id, 1, 1) == 2


def test_import_warns_about_unsupported_features(tmp_path):
    path = _write_tmj(tmp_path, {
        "width": 2, "height": 2, "tilewidth": 16, "orientation": "isometric",
        "layers": [
            {"type": "tilelayer", "name": "Ground", "data": [1, 1, 1, 1]},
            {"type": "tilelayer", "name": "Packed", "encoding": "base64", "data": "AQAAAA=="},
            {"type": "objectgroup", "name": "Spawns", "objects": []},
            {"type": "imagelayer", "name": "Sky"}
        ]
    })
    model, warnings = import_tiled_tmj(path)

    assert set(warnings) == {
        "tiled_warn_orientation", "tiled_warn_encoded",
        "tiled_warn_object_layers", "tiled_warn_other_layers"
    }
    # Zaimportowana jest tylko zwykła warstwa kafelków
    assert [layer.name for layer in model.layers] == ["Ground"]


def test_import_without_tile_layers_creates_empty_layer(tmp_path):
    path = _write_tmj(tmp_path, {"width": 3, "height": 3, "layers": []})
    model, _ = import_tiled_tmj(path)

    assert len(model.layers) == 1
    assert model.active_layer_id == model.layers[0].id
