"""Convert between Unicode text and Y Code glyphs."""

from collections.abc import Iterable
from unicodedata import category, normalize

from utils.alphabet import ALPHABET, D, DIRECTIONS, LITERALS, PREFIXES, check_glyph

# The first occurrence is the undotted form of each interchangeable pair.
VALUES = {char: ALPHABET.index(char) for char in ALPHABET if char}
VALUES[' '] = DIRECTIONS.index('e')
MOVES = {direction: D + index for index, direction in enumerate(DIRECTIONS)}

# Only the combinations in the alphabet are supported, even if Unicode
# has a precomposed letter for another pair.
COMBINATIONS = {
    letter + mark: normalize('NFC', letter + mark)
    for mark, letters in zip(PREFIXES, ('aeiou', 'aeiou', 'aeiou', 'aeioun', 'aeiou', 'c'))
    for letter in letters + letters.upper()
}


def _spellings() -> dict[str, bytes]:
    spellings = {
        char: bytes([value]) for char, value in VALUES.items() if char not in PREFIXES
    }
    for mark, literal in LITERALS.items():
        spellings.setdefault(literal, bytes([VALUES[mark], VALUES[' ']]))
    for pair, composed in COMBINATIONS.items():
        letter, mark = pair
        spellings[composed] = spellings[pair] = bytes([VALUES[mark], VALUES[letter]])
    spellings['\r'] = spellings['\r\n'] = spellings['\n']
    return spellings


SPELLINGS = _spellings()


def _movement(text: str, start: int) -> tuple[int, int]:
    """Read one complete escape, keeping positions in the original input."""
    end = text.find('}', start + 1)
    nested = text.find('{', start + 1, end if end != -1 else len(text))
    if nested != -1:
        raise ValueError(f'Nested movement at position {nested}.')
    if end == -1:
        raise ValueError(f'Unclosed movement at position {start}.')
    direction = text[start + 1:end]
    if direction not in MOVES:
        raise ValueError(f'Invalid movement at position {start}.')
    return MOVES[direction], end + 1


def _token(text: str, start: int) -> str:
    """Read one line break or one base character with any combining marks."""
    if text[start:start + 2] == '\r\n':
        return '\r\n'
    char = text[start]
    if category(char)[0] in ('C', 'Z', 'M'):
        return char
    end = start + 1
    while end < len(text) and category(text[end])[0] == 'M':
        end += 1
    return text[start:end]


def encode_text(text: str, errors: str = 'strict') -> bytes:
    """Write canonical glyphs, inserting only the silent moves requested.

    Arguments:
        text: Plain text with optional movement escapes such as {ne}.
        errors: 'strict' reports unsupported input, 'ignore' drops it.
    Returns:
        One byte per glyph, before spatial placement or bit packing.
    """
    if errors not in ('strict', 'ignore'):
        raise ValueError(f'Unknown text policy {errors!r}.')
    result = bytearray()
    index = 0
    while index < len(text):
        char = text[index]
        if char == '{':
            move, index = _movement(text, index)
            result.append(move)
            continue
        if char == '}':
            raise ValueError(f'Unmatched closing brace at position {index}.')

        key = _token(text, index)
        if key in SPELLINGS:
            result.extend(SPELLINGS[key])
        elif errors == 'strict':
            codes = ' '.join(f'U+{ord(item):04X}' for item in key)
            raise ValueError(f'Unsupported character {key!r} ({codes}) at position {index}.')
        index += len(key)
    return bytes(result)


def decode_text(glyphs: Iterable[int]) -> str:
    """Read any legal spelling, including silent moves and optional dots."""
    result = []
    pending = ''
    for value in glyphs:
        char = ALPHABET[check_glyph(value)]
        if not char:
            continue
        if char in PREFIXES:
            if pending:
                result.append(LITERALS[pending])
            pending = char
        elif pending:
            fallback = LITERALS[pending] + ('' if char == ' ' else char)
            result.append(COMBINATIONS.get(char + pending, fallback))
            pending = ''
        else:
            result.append(char)
    if pending:
        result.append(LITERALS[pending])
    return ''.join(result)
