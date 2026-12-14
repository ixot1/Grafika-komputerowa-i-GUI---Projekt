from app.tools import is_pattern_empty, pattern_from_tileset_rect


def test_pattern_from_tileset_rect_single_tile():
    # Tileset ma 4 kolumny; kafelek w kolumnie 2, wierszu 1 ma numer 1 * 4 + 2 = 6
    assert pattern_from_tileset_rect(4, 2, 1, 2, 1) == [[6]]


def test_pattern_from_tileset_rect_block():
    # Prostokąt 2x2 w lewym górnym rogu tilesetu o 4 kolumnach
    assert pattern_from_tileset_rect(4, 0, 0, 1, 1) == [[0, 1], [4, 5]]


def test_pattern_without_tiles_is_empty():
    assert is_pattern_empty([])
    assert is_pattern_empty([[-1, -1], [-1, -1]])


def test_pattern_with_any_tile_is_not_empty():
    assert not is_pattern_empty([[-1, -1], [-1, 0]])
    assert not is_pattern_empty([[3]])
