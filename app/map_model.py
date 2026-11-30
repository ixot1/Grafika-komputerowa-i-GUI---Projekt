import uuid
from typing import Dict, List, Optional, Any


class Layer:
    def __init__(self, layer_id: str, name: str, visible: bool = True, locked: bool = False):
        self.id = layer_id
        self.name = name
        self.visible = visible
        self.locked = locked

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "visible": self.visible,
            "locked": self.locked
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Layer':
        return cls(
            layer_id=data["id"],
            name=data["name"],
            visible=data.get("visible", True),
            locked=data.get("locked", False)
        )


class MapObject:
    def __init__(
        self,
        obj_id: Optional[str] = None,
        name: str = "Object",
        obj_type: str = "rect",
        x: float = 0.0,
        y: float = 0.0,
        width: float = 32.0,
        height: float = 32.0,
        rotation: float = 0.0,
        scale: float = 1.0,
        visible: bool = True,
        layer_id: str = "",
        color: str = "#3498db",
        image_path: str = ""
    ):
        self.id = obj_id if obj_id else str(uuid.uuid4())
        self.name = name
        self.type = obj_type
        self.x = float(x)
        self.y = float(y)
        self.width = float(width)
        self.height = float(height)
        self.rotation = float(rotation)
        self.scale = float(scale)
        self.visible = visible
        self.layer_id = layer_id
        self.color = color
        self.image_path = image_path

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "rotation": self.rotation,
            "scale": self.scale,
            "visible": self.visible,
            "layer_id": self.layer_id,
            "color": self.color,
            "image_path": self.image_path
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MapObject':
        return cls(
            obj_id=data["id"],
            name=data["name"],
            obj_type=data.get("type", "rect"),
            x=data.get("x", 0.0),
            y=data.get("y", 0.0),
            width=data.get("width", 32.0),
            height=data.get("height", 32.0),
            rotation=data.get("rotation", 0.0),
            scale=data.get("scale", 1.0),
            visible=data.get("visible", True),
            layer_id=data.get("layer_id", ""),
            color=data.get("color", "#3498db"),
            image_path=data.get("image_path", "")
        )

    def duplicate(self, offset_x: float = 0.0, offset_y: float = 0.0) -> 'MapObject':
        """Tworzy kopię obiektu z nowym id, przesuniętą o podany offset (używane przy wklejaniu)."""
        data = self.to_dict()
        data["id"] = str(uuid.uuid4())
        copy = MapObject.from_dict(data)
        copy.x += offset_x
        copy.y += offset_y
        return copy


class MapModel:
    def __init__(self, name: str = "New Map", width: int = 40, height: int = 30, tile_size: int = 32):
        self.name = name
        self.width = width
        self.height = height
        self.tile_size = tile_size
        self.tileset_path: str = ""

        self.layers: List[Layer] = [
            Layer("layer_terrain", "Teren"),
            Layer("layer_objects", "Obiekty"),
            Layer("layer_decorations", "Dekoracje")
        ]
        self.active_layer_id: str = self.layers[0].id

        self.grid_data: Dict[str, List[List[int]]] = {}
        for layer in self.layers:
            self._init_layer_grid(layer.id)

        self.objects: List[MapObject] = []

    def _init_layer_grid(self, layer_id: str):
        self.grid_data[layer_id] = [[-1 for _ in range(self.width)] for _ in range(self.height)]

    def is_valid_coord(self, gx: int, gy: int) -> bool:
        return 0 <= gx < self.width and 0 <= gy < self.height

    def set_tile(self, layer_id: str, gx: int, gy: int, tile_id: int) -> bool:
        if not self.is_valid_coord(gx, gy):
            return False
        if layer_id not in self.grid_data:
            return False
        self.grid_data[layer_id][gy][gx] = tile_id
        return True

    def get_tile(self, layer_id: str, gx: int, gy: int) -> int:
        if not self.is_valid_coord(gx, gy) or layer_id not in self.grid_data:
            return -1
        return self.grid_data[layer_id][gy][gx]

    def copy_region(self, layer_id: str, x1: int, y1: int, x2: int, y2: int) -> List[List[int]]:
        """Zwraca kafelki z prostokąta (włącznie z krawędziami) jako listę wierszy - wzór dla stempla."""
        return [[self.get_tile(layer_id, gx, gy) for gx in range(x1, x2 + 1)] for gy in range(y1, y2 + 1)]

    def add_layer(self, name: str) -> Layer:
        new_id = f"layer_{str(uuid.uuid4())[:8]}"
        layer = Layer(new_id, name)
        self.layers.append(layer)
        self._init_layer_grid(new_id)
        return layer

    def remove_layer(self, layer_id: str) -> bool:
        if len(self.layers) <= 1:
            return False
        self.layers = [l for l in self.layers if l.id != layer_id]
        if layer_id in self.grid_data:
            del self.grid_data[layer_id]
        if self.active_layer_id == layer_id:
            self.active_layer_id = self.layers[0].id
        return True

    def move_layer(self, layer_id: str, offset: int) -> bool:
        """Przesuwa warstwę w liście o offset (+1 = wyżej, czyli rysowana nad następną warstwą)."""
        layer = self.get_layer_by_id(layer_id)
        if layer is None:
            return False
        index = self.layers.index(layer)
        new_index = index + offset
        if not 0 <= new_index < len(self.layers):
            return False
        self.layers[index], self.layers[new_index] = self.layers[new_index], self.layers[index]
        return True

    def get_layer_by_id(self, layer_id: str) -> Optional[Layer]:
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        return None

    def add_object(self, obj: MapObject):
        if not obj.layer_id:
            obj.layer_id = self.active_layer_id
        self.objects.append(obj)

    def remove_object(self, obj_id: str):
        self.objects = [o for o in self.objects if o.id != obj_id]

    def get_object_by_id(self, obj_id: str) -> Optional[MapObject]:
        for o in self.objects:
            if o.id == obj_id:
                return o
        return None

    def resize_map(self, new_width: int, new_height: int, new_tile_size: int):
        old_w, old_h = self.width, self.height
        self.width = new_width
        self.height = new_height
        self.tile_size = new_tile_size

        for layer_id in list(self.grid_data.keys()):
            new_grid = [[-1 for _ in range(new_width)] for _ in range(new_height)]
            for gy in range(min(old_h, new_height)):
                for gx in range(min(old_w, new_width)):
                    new_grid[gy][gx] = self.grid_data[layer_id][gy][gx]
            self.grid_data[layer_id] = new_grid

    def flood_fill(self, layer_id: str, start_gx: int, start_gy: int, fill_tile_id: int) -> List[tuple[int, int, int]]:
        if not self.is_valid_coord(start_gx, start_gy):
            return []
        
        target_tile = self.get_tile(layer_id, start_gx, start_gy)
        if target_tile == fill_tile_id:
            return []

        changes = []
        queue = [(start_gx, start_gy)]
        visited = set()

        while queue:
            gx, gy = queue.pop(0)
            if (gx, gy) in visited:
                continue
            visited.add((gx, gy))

            if not self.is_valid_coord(gx, gy):
                continue

            current_tile = self.get_tile(layer_id, gx, gy)
            if current_tile == target_tile:
                changes.append((gx, gy, current_tile))
                self.grid_data[layer_id][gy][gx] = fill_tile_id

                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nx, ny = gx + dx, gy + dy
                    if (nx, ny) not in visited:
                        queue.append((nx, ny))

        return changes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": "1.0",
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "tile_size": self.tile_size,
            "tileset_path": self.tileset_path,
            "active_layer_id": self.active_layer_id,
            "layers": [l.to_dict() for l in self.layers],
            "grid_data": self.grid_data,
            "objects": [o.to_dict() for o in self.objects]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MapModel':
        model = cls(
            name=data.get("name", "Loaded Map"),
            width=data.get("width", 40),
            height=data.get("height", 30),
            tile_size=data.get("tile_size", 32)
        )
        model.tileset_path = data.get("tileset_path", "")
        model.layers = [Layer.from_dict(l) for l in data.get("layers", [])]
        model.active_layer_id = data.get("active_layer_id", model.layers[0].id if model.layers else "")
        model.grid_data = data.get("grid_data", {})
        model.objects = [MapObject.from_dict(o) for o in data.get("objects", [])]
        return model
