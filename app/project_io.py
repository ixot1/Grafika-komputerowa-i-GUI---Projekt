import json
from app.map_model import MapModel


def save_project_to_json(map_model: MapModel, file_path: str) -> bool:
    try:
        data = map_model.to_dict()
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving project: {e}")
        return False


def load_project_from_json(file_path: str) -> MapModel:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return MapModel.from_dict(data)
