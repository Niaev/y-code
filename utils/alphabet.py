"""The seven bits of a glyph, from the stem to the junction dot."""

from collections.abc import Iterable

ROTATION = 7
A, B, C, D = 8, 16, 32, 64
DIRECTIONS = ('s', 'sw', 'w', 'nw', 'n', 'ne', 'e', 'se')
STEPS = ((0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1))

# Each row runs clockwise from south. Combining marks stand for prefixes.
BASE = (
    '        '
    'abcdefgh'
    'ijklmnop'
    'qrstuvwx'
    "yz.,?!-'"
    '01234567'
    '89\u0301\u0300\u0302\u0303\u0308\u0327'
    '\n:;"()/@'
)
PREFIXES = BASE[50:56]
LITERALS = dict(zip(PREFIXES, '´`^~¨¸'))
CHANGES = {
    ' ': '', '.': '…', '?': '¿', '!': '¡', '-': '—', '(': '[', ')': ']',
    **{mark: LITERALS[mark] for mark in PREFIXES[1:4]},
}
ALPHABET = tuple(BASE) + tuple(CHANGES.get(char, char.upper()) for char in BASE)
OPTIONAL_DOT_VALUES = frozenset(value for value in range(D) if ALPHABET[value] == ALPHABET[value + D])


def check_glyph(value: int) -> int:
    """Check a seven-bit value before using it as an index."""
    if type(value) is not int or not 0 <= value < len(ALPHABET):
        raise ValueError(f'Invalid glyph {value!r}. Expected an integer from 0 to 127.')
    return value


def glyph_values(values: Iterable[int]) -> bytes:
    """Keep a compact, checked copy of a sequence in reading order."""
    if isinstance(values, bytes) and max(values, default=0) < len(ALPHABET):
        return values
    return bytes(check_glyph(value) for value in values)
