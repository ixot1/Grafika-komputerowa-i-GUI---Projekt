import json
from app.map_model import MapModel, Layer


def import_tiled_tmj(file_path: str) -> MapModel:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    width = data.get("width", 40)
    height = data.get("height", 30)
    tile_size = data.get("tilewidth", 32)
    map_name = file_path.split("/")[-1].replace(".tmj", "").replace(".json", "")

    model = MapModel(name=map_name, width=width, height=height, tile_size=tile_size)
    model.layers.clear()
    model.grid_data.clear()

    raw_layers = data.get("layers", [])
    for idx, r_layer in enumerate(raw_layers):
        if r_layer.get("type") == "tilelayer":
            layer_id = f"tiled_layer_{idx}"
            layer_name = r_layer.get("name", f"Layer {idx}")
            visible = r_layer.get("visible", True)
            
            layer = Layer(layer_id, layer_name, visible=visible)
            model.layers.append(layer)

            raw_data = r_layer.get("data", [])
            grid_2d = []
            for gy in range(height):
                row = []
                for gx in range(width):
                    val = raw_data[gy * width + gx] - 1
                    row.append(val if val >= 0 else -1)
                grid_2d.append(row)
            model.grid_data[layer_id] = grid_2d

    if model.layers:
        model.active_layer_id = model.layers[0].id

    return model
