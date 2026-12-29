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


class Placement:
    """Accumulate glyphs one at a time so a writer can use the next cell."""

    def __init__(self) -> None:
        self.cells: dict[Point, int] = {}
        self.point: Point = (0, 0)
        self._jumps: Jumps = {}

    def add(self, value: int) -> None:
        self.cells[self.point] = check_glyph(value)
        self.point = _next_cell(self.point, value, self.cells, self._jumps)


def place_glyphs(glyphs: Iterable[int]) -> Sheet:
    """Place the first glyph at the origin and circle it if present."""
    placement = Placement()
    for value in glyphs:
        placement.add(value)
    return Sheet(placement.cells, ((0, 0),) if placement.cells else ())


def check_point(point: Point) -> Point:
    """Check a grid position before indexing or looking it up."""
    if not isinstance(point, tuple) or len(point) != 2 or any(type(n) is not int for n in point):
        raise ValueError(f'Invalid cell coordinates {point!r}.')
    return point


def _follow(cells: Mapping[Point, int], point: Point,
            positions: list[Point] | None = None) -> tuple[Point, bytearray]:
    visited = set()
    jumps = {}
    result = bytearray()
    while point in cells:
        value = check_glyph(cells[point])
        result.append(value)
        if positions is not None:
            positions.append(point)
        visited.add(point)
        point = _next_cell(point, value, visited, jumps)
    return point, result


def _start(sheet: Sheet) -> Point | None:
    cells, starts = sheet
    if not cells and not starts:
        return None
    if len(starts) != 1:
        raise ValueError('Expected exactly one starting circle.')
    point = check_point(starts[0])
    if point not in cells:
        raise ValueError('The starting circle is on a blank cell.')
    for cell in cells:
        check_point(cell)
    return point


def read_glyphs(sheet: Sheet) -> bytes:
    """Recover exact glyphs in reading order from the circle and occupied cells."""
    point = _start(sheet)
    if point is None:
        return b''
    end, result = _follow(sheet.cells, point)
    if len(result) != len(sheet.cells):
        raise ValueError(f'The path ended at {end} with {len(sheet.cells) - len(result)} unread glyphs.')
    return bytes(result)


def trace_glyphs(sheet: Sheet) -> tuple[list[tuple[Point, int]], Point | None]:
    """Return each visited glyph and the blank cell where reading stops."""
    point = _start(sheet)
    if point is None:
        return [], None
    positions: list[Point] = []
    end, glyphs = _follow(sheet.cells, point, positions)
    return list(zip(positions, glyphs)), end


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
