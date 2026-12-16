"""Seven-bit groups on paper and version 2 Y Code files."""

from collections.abc import Iterable
from struct import Struct

from utils.alphabet import glyph_values

MODES = ('text', 'glyphs', 'binary')
HEADER = Struct('>2sBBQ')
VERSION = 2


def _regroup(data: bytes, width: int, output_width: int, pad: bool) -> bytes:
    """Read bits from the most significant end, keeping only the partial group."""
    result = bytearray()
    bits = size = 0
    for value in data:
        bits = (bits << width) | value
        size += width
        while size >= output_width:
            size -= output_width
            result.append(bits >> size)
            bits &= (1 << size) - 1
    if size and pad:
        result.append(bits << (output_width - size))
    elif bits:
        raise ValueError('Nonzero padding bits.')
    return bytes(result)


def bytes_to_glyphs(data: bytes) -> bytes:
    """Split arbitrary bytes into seven-bit glyphs for a drawing."""
    return _regroup(data, 8, 7, pad=True)


def _check_binary_tail(values: bytes) -> None:
    """Validate the last seven-bit group without reconstructing the message."""
    leftover = len(values) * 7 % 8
    if leftover == 7:
        raise ValueError('Impossible number of glyphs for a binary message.')
    if leftover and values[-1] & ((1 << leftover) - 1):
        raise ValueError('Nonzero padding in the final binary glyph.')


def glyphs_to_bytes(glyphs: Iterable[int]) -> bytes:
    """Recover whole bytes from a drawing, including all trailing zeros."""
    values = glyph_values(glyphs)
    _check_binary_tail(values)
    return _regroup(values, 7, 8, pad=False)


def pack_file(glyphs: Iterable[int], mode: str) -> bytes:
    """Store exact glyphs with their intended reading in the header."""
    if mode not in MODES:
        raise ValueError(f'Unknown file mode {mode!r}.')
    values = glyph_values(glyphs)
    if mode == 'binary':
        _check_binary_tail(values)
    header = HEADER.pack(b'YC', VERSION, MODES.index(mode), len(values))
    return header + _regroup(values, 7, 8, pad=True)


def unpack_file(frame: bytes) -> tuple[str, bytes]:
    """Check a frame and return its mode and exact glyph sequence."""
    if len(frame) < HEADER.size:
        raise ValueError('Incomplete Y Code header.')
    signature, version, mode_id, count = HEADER.unpack_from(frame)
    if signature != b'YC':
        raise ValueError('Invalid Y Code signature.')
    if version != VERSION:
        raise ValueError(f'Unknown Y Code version {version}.')
    if mode_id >= len(MODES):
        raise ValueError(f'Unknown Y Code mode {mode_id}.')
    mode = MODES[mode_id]
    size = (7 * count + 7) // 8
    if len(frame) - HEADER.size != size:
        raise ValueError('Payload size does not match the header.')
    payload = frame[HEADER.size:]

    # Seven padding bits can look like a whole extra glyph. Check them
    # against the count before discarding that group.
    padding = size * 8 - count * 7
    if padding and payload[-1] & ((1 << padding) - 1):
        raise ValueError('Nonzero padding bits.')
    values = _regroup(payload, 8, 7, pad=False)[:count]
    if mode == 'binary':
        _check_binary_tail(values)
    return mode, values


def format_bits(glyphs: Iterable[int]) -> str:
    """Write one seven-bit group per glyph, in reading order."""
    return ' '.join(f'{value:07b}' for value in glyph_values(glyphs))


def parse_bits(text: str) -> bytes:
    """Read binary glyph values or a continuous sequence of seven-bit groups."""
    groups = text.split()
    if len(groups) == 1 and len(groups[0]) > 7:
        stream = groups[0]
        if len(stream) % 7:
            raise ValueError('A continuous bit string needs seven bits per glyph.')
        groups = [stream[i:i + 7] for i in range(0, len(stream), 7)]
    values = bytearray()
    for index, group in enumerate(groups, 1):
        if len(group) > 7 or any(bit not in '01' for bit in group):
            raise ValueError(f'Expected one to seven binary digits in group {index}.')
        values.append(int(group, 2))
    return bytes(values)
