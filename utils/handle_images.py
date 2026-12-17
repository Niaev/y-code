"""Draw a completed Y Code sheet with the proportions of the alphabet chart."""

from io import BytesIO
from math import cos, radians, sin
from typing import TYPE_CHECKING, NamedTuple
from xml.etree import ElementTree as ET

from utils.alphabet import A, B, C, D, ROTATION, check_glyph
from utils.handle_matrix import Point, Sheet, check_point

if TYPE_CHECKING:
    from PIL import Image

CELL = 44
DOTS = ((A, -8, -8, 2.95), (B, 8, -8, 2.95), (C, 0, 13, 2.95), (D, 0, 0, 3.25))
LINE = 1.95
RING = 19
RING_WIDTH = 1.25
SVG = 'http://www.w3.org/2000/svg'
XLINK = 'http://www.w3.org/1999/xlink'
MAX_EDGE = 65535
MAX_PIXELS = 256 * 1024 * 1024  # One byte per pixel on the grayscale canvas.


class Bounds(NamedTuple):
    left: int
    top: int
    columns: int
    rows: int


def _bounds(sheet: Sheet, cell_size: int) -> Bounds:
    if type(cell_size) is not int or cell_size < 1:
        raise ValueError('Cell size must be a positive integer.')
    cells, starts = sheet
    if not starts and not cells:
        return Bounds(0, 0, 1, 1)
    if len(starts) != 1:
        raise ValueError('Expected one starting circle on an occupied cell.')
    left, top = check_point(starts[0])
    if (left, top) not in cells:
        raise ValueError('Expected one starting circle on an occupied cell.')
    right, bottom = left, top
    for point, value in cells.items():
        check_glyph(value)
        x, y = check_point(point)
        left, right = min(left, x), max(right, x)
        top, bottom = min(top, y), max(bottom, y)
    return Bounds(left, top, right - left + 1, bottom - top + 1)


def _symbol(value: int) -> str:
    angle = (value & ROTATION) * 45
    dots = ''.join(
        f'<circle cx="{x}" cy="{y}" r="{radius}"/>'
        for bit, x, y, radius in DOTS if value & bit
    )
    return (
        f'<g id="g{value}" transform="rotate({angle})">'
        f'<path d="M-8 -8L0 0L8 -8M0 0V13" fill="none" stroke="black" stroke-width="{LINE}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>{dots}</g>'
    )


def render_svg(sheet: Sheet, cell_size: int = CELL, remove_circle: bool = False) -> bytes:
    """Draw each distinct glyph once and place copies at the occupied cells.

    Arguments:
        sheet: The completed layout, including its start.
        cell_size: Display width of a square in pixels.
        remove_circle: Remove starting point circle.
    Returns:
        An SVG document with a resolution-independent viewBox.
    """
    left, top, columns, rows = _bounds(sheet, cell_size)
    lines = [
        f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}" width="{columns * cell_size}" '
        f'height="{rows * cell_size}" viewBox="0 0 {columns * CELL} {rows * CELL}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<defs>',
    ]
    lines.extend(_symbol(value) for value in sorted(set(sheet.cells.values())))
    lines.append('</defs>')
    # An unmarked puzzle shouldn't give away the path through XML order.
    cells = sheet.cells.items()
    for (x, y), value in (sorted(cells) if remove_circle else cells):
        cx = (x - left) * CELL + CELL // 2
        cy = (y - top) * CELL + CELL // 2
        lines.append(f'<use xlink:href="#g{value}" x="{cx}" y="{cy}"/>')

    if sheet.starts and not remove_circle:
        x, y = sheet.starts[0]
        cx = (x - left) * CELL + CELL // 2
        cy = (y - top) * CELL + CELL // 2
        lines.append(f'<circle cx="{cx}" cy="{cy}" r="{RING}" fill="none" '
                     f'stroke="black" stroke-width="{RING_WIDTH}"/>')

    lines.append('</svg>\n')
    return '\n'.join(lines).encode('ascii')


def _position(node: ET.Element, prefix: str) -> Point:
    x = int(node.get(prefix + 'x', ''))
    y = int(node.get(prefix + 'y', ''))
    if x % CELL != CELL // 2 or y % CELL != CELL // 2:
        raise ValueError('Misaligned cell in SVG.')
    return x // CELL, y // CELL


def parse_svg(data: bytes) -> Sheet:
    """Read placements and circles from a native SVG, independent of drawing order."""
    if b'<!' in data or b'\0' in data:
        raise ValueError('Expected an unmodified Y Code SVG.')
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, LookupError) as error:
        raise ValueError('Invalid SVG document.') from error
    ns = '{' + SVG + '}'
    if (root.tag != ns + 'svg' or len(root) < 2 or root[0].tag != ns + 'rect'
            or root[1].tag != ns + 'defs' or 'transform' in root.attrib):
        raise ValueError('Expected a Y Code SVG.')
    symbols = {}
    for node in root[1]:
        name = node.get('id', '')
        value = check_glyph(int(name.removeprefix('g')))
        expected = ET.fromstring(f'<svg xmlns="{SVG}">{_symbol(value)}</svg>')[0]
        # Check the drawing itself. An ID alone doesn't establish the value.
        actual_shapes = [(item.tag, item.attrib) for item in node.iter()]
        expected_shapes = [(item.tag, item.attrib) for item in expected.iter()]
        if '#' + name in symbols or actual_shapes != expected_shapes:
            raise ValueError('Invalid SVG glyph definition.')
        symbols['#' + name] = value

    cells = {}
    starts = []
    for node in root[2:]:
        if len(node) or 'transform' in node.attrib:
            raise ValueError('Expected a plain Y Code placement.')
        if node.tag == ns + 'circle':
            if node.get('r') != str(RING):
                raise ValueError('Invalid starting circle.')
            starts.append(_position(node, 'c'))
        elif node.tag == ns + 'use':
            point = _position(node, '')
            ref = node.get('{' + XLINK + '}href')
            if ref not in symbols or point in cells:
                raise ValueError('Undefined or overlapping SVG glyph.')
            cells[point] = symbols[ref]
        else:
            raise ValueError('Unexpected element in Y Code SVG.')
    return Sheet(cells, tuple(starts))


def _tile(value: int, start: bool, size: int) -> 'Image.Image':
    """Draw at a higher resolution to smooth the tips and the junction."""
    from PIL import Image, ImageDraw

    side = size * 4
    scale = side / CELL
    center = (side - 1) / 2
    angle = radians(45 * (value & ROTATION))
    image = Image.new('L', (side, side), 255)
    draw = ImageDraw.Draw(image)

    def disk(x: float, y: float, radius: float, ink: int = 0) -> None:
        r = radius * scale
        draw.ellipse((round(x - r), round(y - r), round(x + r), round(y + r)), fill=ink)

    if start:
        disk(center, center, RING + RING_WIDTH / 2)
        disk(center, center, RING - RING_WIDTH / 2, 255)
    for bit, x, y, radius in DOTS:
        cx = center + scale * (x * cos(angle) - y * sin(angle))
        cy = center + scale * (x * sin(angle) + y * cos(angle))
        draw.line((center, center, cx, cy), fill=0, width=round(LINE * scale))
        disk(cx, cy, radius if value & bit else LINE / 2)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def render_png(sheet: Sheet, cell_size: int = CELL, remove_circle: bool = False) -> bytes:
    """Export an antialiased grayscale PNG, checking the canvas before allocation."""
    left, top, columns, rows = _bounds(sheet, cell_size)
    width, height = columns * cell_size, rows * cell_size
    if not 8 <= cell_size <= 512:
        raise ValueError('PNG cell size must be between 8 and 512 pixels.')
    if max(width, height) > MAX_EDGE or width * height > MAX_PIXELS:
        raise ValueError(f'PNG canvas too large ({width} x {height}). Use SVG or smaller cells.')
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError(
            'PNG export needs Pillow. Run python3 -m pip install -r reqs.txt.'
        ) from error

    image = Image.new('L', (width, height), 255)
    tiles = {}
    for (x, y), value in sheet.cells.items():
        key = (value, not remove_circle and (x, y) in sheet.starts)
        if key not in tiles:
            tiles[key] = _tile(*key, cell_size)
        image.paste(tiles[key], ((x - left) * cell_size, (y - top) * cell_size))
    result = BytesIO()
    image.save(result, format='PNG')
    return result.getvalue()
