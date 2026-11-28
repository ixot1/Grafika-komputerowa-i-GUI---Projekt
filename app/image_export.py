from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import Qt
from app.map_model import MapModel
from app.tile_palette import TilePaletteWidget


def export_map_to_png(map_model: MapModel, palette: TilePaletteWidget, file_path: str) -> bool:
    ts = map_model.tile_size
    img_w = map_model.width * ts
    img_h = map_model.height * ts

    img = QImage(img_w, img_h, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    for layer in map_model.layers:
        if not layer.visible:
            continue
        grid = map_model.grid_data.get(layer.id, [])
        for gy in range(map_model.height):
            for gx in range(map_model.width):
                tile_id = grid[gy][gx]
                if tile_id >= 0:
                    pm = palette.get_tile_pixmap(tile_id)
                    if pm:
                        painter.drawPixmap(gx * ts, gy * ts, pm)

    for obj in map_model.objects:
        if not obj.visible:
            continue
        painter.fillRect(int(obj.x), int(obj.y), int(obj.width), int(obj.height), QColor(obj.color))

    painter.end()

    return img.save(file_path, "PNG")
