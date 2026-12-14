from app.tools import is_pattern_empty


def test_pattern_without_tiles_is_empty():
    assert is_pattern_empty([])
    assert is_pattern_empty([[-1, -1], [-1, -1]])


def test_pattern_with_any_tile_is_not_empty():
    assert not is_pattern_empty([[-1, -1], [-1, 0]])
    assert not is_pattern_empty([[3]])
