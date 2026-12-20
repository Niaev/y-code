"""Read and write Y Code representations through one sequence of glyphs."""

from utils.alphabet import glyph_values
from utils.handle_binary import format_bits, pack_file, parse_bits, unpack_file
from utils.handle_images import CELL, parse_svg, render_png, render_svg
from utils.handle_matrix import Point, find_starts, place_glyphs, read_glyphs

SOURCES = ('glyphs', 'bits', 'yc', 'svg')
TARGETS = (*SOURCES, 'png')
UNRECOGNIZED = 'Not a recognized Y Code format. Choose --from glyphs, bits, yc or svg.'


def _decimal(text: str) -> bytes:
    """Read whitespace-separated decimal glyphs, including zero."""
    tokens = text.split()
    if any(not token.isdecimal() for token in tokens):
        raise ValueError('Expected decimal glyphs between 0 and 127.')
    return glyph_values(int(token) for token in tokens)


def _numbers(text: str) -> bytes:
    """Detect numeric input only when one spelling is possible."""
    if not text.strip():
        return b''
    if not any(char.isdigit() for char in text):
        raise ValueError(UNRECOGNIZED)
    if any(char in '23456789' for char in text):
        return _decimal(text)
    # Decimal glyphs never carry leading zeros, so 0000110 can only be bits.
    if any(len(token) > 1 and token.startswith('0') for token in text.split()):
        return parse_bits(text)
    try:
        decimal = _decimal(text)
    except ValueError:
        return parse_bits(text)
    try:
        parse_bits(text)
    except ValueError:
        return decimal
    raise ValueError('Ambiguous input. Choose --from bits or --from glyphs.')


def read_encoded(data: bytes, source: str | None = None) -> tuple[str | None, bytes]:
    """Return the recorded reading, if any, and the exact glyphs."""
    if source is not None and source not in SOURCES:
        raise ValueError(f'Unknown input format {source!r}.')
    if source is None:
        if data.startswith(b'YC'):
            source = 'yc'
        elif data.lstrip().startswith(b'<'):
            source = 'svg'
        elif data.startswith(b'\x89PNG'):
            raise ValueError('PNG is for export only.')
    if source == 'yc':
        return unpack_file(data)
    if source == 'svg':
        return None, read_glyphs(parse_svg(data))
    try:
        text = data.decode('ascii')
    except UnicodeDecodeError as error:
        if source == 'bits':
            raise ValueError('Expected binary digits and whitespace.') from error
        if source == 'glyphs':
            raise ValueError('Expected decimal glyphs between 0 and 127.') from error
        raise ValueError(UNRECOGNIZED) from error
    if source == 'bits':
        return None, parse_bits(text)
    if source == 'glyphs':
        return None, _decimal(text)
    return None, _numbers(text)


def find_svg_start(data: bytes) -> tuple[Point, bytes]:
    """Return the only complete reading, or report all competing starts."""
    candidates = find_starts(parse_svg(data))
    first = next(candidates, None)
    if first is None:
        raise ValueError('No valid start reads every glyph.')
    alternatives = [point for point, _ in candidates]
    if alternatives:
        positions = ', '.join(map(str, [first[0], *alternatives]))
        raise ValueError(
            f'Multiple valid starts: {positions}. '
            'The drawing alone cannot identify the intended reading.'
        )
    return first


def write_encoded(values: bytes, target: str, mode: str | None = None,
                  cell_size: int = CELL, remove_circle: bool = False) -> bytes:
    """Keep the exact glyphs and retain a known reading when writing a .yc file."""
    if target == 'yc':
        return pack_file(values, mode if mode is not None else 'glyphs')
    if target == 'bits':
        return format_bits(values).encode('ascii')
    if target == 'glyphs':
        return ' '.join(map(str, glyph_values(values))).encode('ascii')
    if target in ('svg', 'png'):
        draw = render_svg if target == 'svg' else render_png
        return draw(place_glyphs(values), cell_size, remove_circle)
    raise ValueError(f'Unknown output format {target!r}.')
