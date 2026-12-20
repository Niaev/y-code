"""Write and follow a path on an unbounded square grid."""

from collections.abc import Collection, Iterable, Iterator, Mapping
from typing import NamedTuple

from utils.alphabet import ROTATION, STEPS, check_glyph

Point = tuple[int, int]
Jumps = dict[tuple[Point, int], Point]


class Sheet(NamedTuple):
    """Occupied cells and the coordinates circled on the drawing."""

    cells: Mapping[Point, int]
    starts: tuple[Point, ...]


def _next_cell(point: Point, value: int, occupied: Collection[Point], jumps: Jumps) -> Point:
    """Skip only cells already visited, always along the original stem."""
    rotation = value & ROTATION
    dx, dy = STEPS[rotation]
    x, y = point
    target = (x + dx, y + dy)
    if target not in occupied:
        return target

    # Visited cells stay visited. Remember each run in this direction
    # so a path bouncing back and forth needn't cross it one cell at a time.
    crossed = []
    while target in occupied:
        key = (target, rotation)
        crossed.append(key)
        x, y = target
        target = jumps.get(key, (x + dx, y + dy))
    for key in crossed:
        jumps[key] = target
    return target


def place_glyphs(glyphs: Iterable[int]) -> Sheet:
    """Place the first glyph at the origin and circle it if present."""
    cells = {}
    jumps = {}
    point = (0, 0)
    for value in glyphs:
        cells[point] = check_glyph(value)
        point = _next_cell(point, value, cells, jumps)
    return Sheet(cells, ((0, 0),) if cells else ())


def check_point(point: Point) -> Point:
    """Check a grid position before indexing or looking it up."""
    if not isinstance(point, tuple) or len(point) != 2 or any(type(n) is not int for n in point):
        raise ValueError(f'Invalid cell coordinates {point!r}.')
    return point


def _follow(cells: Mapping[Point, int], point: Point) -> tuple[Point, bytearray]:
    visited = set()
    jumps = {}
    result = bytearray()
    while point in cells:
        value = check_glyph(cells[point])
        result.append(value)
        visited.add(point)
        point = _next_cell(point, value, visited, jumps)
    return point, result


def read_glyphs(sheet: Sheet) -> bytes:
    """Recover reading order from the start circle and the occupied cells.

    Arguments:
        sheet: A possibly translated or unordered drawing.
    Returns:
        Exact glyphs, including spaces, optional dots and silent moves.
    """
    cells, starts = sheet
    if not cells and not starts:
        return b''
    if len(starts) != 1:
        raise ValueError('Expected exactly one starting circle.')
    point = check_point(starts[0])
    if point not in cells:
        raise ValueError('The starting circle is on a blank cell.')
    for cell in cells:
        check_point(cell)

    end, result = _follow(cells, point)
    if len(result) != len(cells):
        raise ValueError(f'The path ended at {end} with {len(cells) - len(result)} unread glyphs.')
    return bytes(result)


def find_starts(sheet: Sheet) -> Iterator[tuple[Point, bytes]]:
    """Yield every complete reading of an unmarked sheet in row order."""
    cells, starts = sheet
    if starts:
        raise ValueError('Start discovery requires a sheet without starting circles.')
    for point, value in cells.items():
        check_point(point)
        check_glyph(value)
    for point in sorted(cells, key=lambda point: (point[1], point[0])):
        _, result = _follow(cells, point)
        if len(result) == len(cells):
            yield point, bytes(result)
