import json
import os
from app.map_model import MapModel, Layer


def import_tiled_tmj(file_path: str) -> tuple[MapModel, list[str]]:
    """Wczytuje mapę z Tiled (TMJ). Zwraca model i listę kluczy tłumaczeń z ostrzeżeniami
    o elementach, których MapForge nie obsługuje (te elementy są pomijane)."""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    warnings = []
    if data.get("orientation", "orthogonal") != "orthogonal":
        warnings.append("tiled_warn_orientation")

    width = data.get("width", 40)
    height = data.get("height", 30)
    tile_size = data.get("tilewidth", 32)
    # Nazwa mapy = nazwa pliku bez folderu i rozszerzenia, np. "C:/mapy/las.tmj" -> "las"
    map_name = os.path.splitext(os.path.basename(file_path))[0]

    model = MapModel(name=map_name, width=width, height=height, tile_size=tile_size)
    model.layers.clear()
    model.grid_data.clear()

    raw_layers = data.get("layers", [])
    for idx, r_layer in enumerate(raw_layers):
        layer_type = r_layer.get("type")
        if layer_type == "objectgroup":
            _add_warning(warnings, "tiled_warn_object_layers")
            continue
        if layer_type != "tilelayer":
            _add_warning(warnings, "tiled_warn_other_layers")
            continue

        raw_data = r_layer.get("data")
        # Dane zakodowane (base64), skompresowane albo podzielone na fragmenty (mapy nieskończone)
        # nie są zwykłą listą liczb, więc nie umiemy ich odczytać
        if not isinstance(raw_data, list) or len(raw_data) < width * height:
            _add_warning(warnings, "tiled_warn_encoded")
            continue

        layer_id = f"tiled_layer_{idx}"
        layer_name = r_layer.get("name", f"Layer {idx}")
        visible = r_layer.get("visible", True)

        layer = Layer(layer_id, layer_name, visible=visible)
        model.layers.append(layer)

        grid_2d = []
        for gy in range(height):
            row = []
            for gx in range(width):
                val = raw_data[gy * width + gx] - 1
                row.append(val if val >= 0 else -1)
            grid_2d.append(row)
        model.grid_data[layer_id] = grid_2d

    # Mapa musi mieć przynajmniej jedną warstwę, żeby dało się po niej malować
    if not model.layers:
        model.add_layer("Layer 1")

    model.active_layer_id = model.layers[0].id

    return model, warnings


def _add_warning(warnings: list, key: str):
    if key not in warnings:
        warnings.append(key)
