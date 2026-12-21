"""Convert between Unicode text and Y Code glyphs."""

from collections.abc import Callable, Iterable, Iterator
from itertools import count
from random import Random
from unicodedata import category, normalize

from utils.alphabet import ALPHABET, D, DIRECTIONS, LITERALS, OPTIONAL_DOT_VALUES, PREFIXES, check_glyph

SPACE_MODES = (*DIRECTIONS, 'clockwise', 'counterclockwise', 'interactive')
DOT_POLICIES = ('never', 'always', 'random')
SPACE_VALUES = {direction: value for value, direction in enumerate(DIRECTIONS)}

# The first occurrence is the undotted form of each interchangeable pair.
VALUES = {char: ALPHABET.index(char) for char in ALPHABET if char}
VALUES[' '] = SPACE_VALUES['e']
MOVES = {direction: D + value for direction, value in SPACE_VALUES.items()}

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


def _text_glyphs(text: str, errors: str) -> Iterator[int]:
    index = 0
    while index < len(text):
        char = text[index]
        if char == '{':
            move, index = _movement(text, index)
            yield move
            continue
        if char == '}':
            raise ValueError(f'Unmatched closing brace at position {index}.')

        key = _token(text, index)
        if key in SPELLINGS:
            yield from SPELLINGS[key]
        elif errors == 'strict':
            codes = ' '.join(f'U+{ord(item):04X}' for item in key)
            raise ValueError(f'Unsupported character {key!r} ({codes}) at position {index}.')
        index += len(key)


def _chosen_spaces(choose_space: Callable[[], str]) -> Iterator[int]:
    while True:
        direction = choose_space()
        if direction not in DIRECTIONS:
            raise ValueError(f'Invalid space direction {direction!r}.')
        yield SPACE_VALUES[direction]


def encode_text(text: str, errors: str = 'strict', *, space_mode: str = 'e',
                optional_dots: str = 'never', choose_space: Callable[[], str] | None = None,
                rng: Random | None = None) -> bytes:
    """Choose glyphs before spatial placement or bit packing.

    Arguments:
        text: Plain text with optional movement escapes such as {ne}.
        errors: 'strict' reports unsupported input, 'ignore' drops it.
        space_mode: A direction, a rotation cycle, or 'interactive'.
        optional_dots: 'never', 'always' or 'random' for interchangeable pairs.
        choose_space: In interactive mode, return a direction for each space glyph.
        rng: Supply a random generator to reproduce optional-dot choices.
    Returns:
        One byte per glyph, including explicit silent movements.
    """
    if errors not in ('strict', 'ignore'):
        raise ValueError(f'Unknown text policy {errors!r}.')
    if space_mode not in SPACE_MODES:
        raise ValueError(f'Unknown space mode {space_mode!r}.')
    if optional_dots not in DOT_POLICIES:
        raise ValueError(f'Unknown optional-dot policy {optional_dots!r}.')

    if space_mode == 'interactive':
        if choose_space is None:
            raise ValueError('Interactive space mode requires a direction chooser.')
        spaces = _chosen_spaces(choose_space)
    else:
        first = SPACE_VALUES.get(space_mode, SPACE_VALUES['e'])
        step = {'clockwise': 1, 'counterclockwise': -1}.get(space_mode, 0)
        spaces = (rotation % len(DIRECTIONS) for rotation in count(first, step))
    random_bit = None
    if optional_dots == 'random':
        random_bit = (rng if rng is not None else Random()).getrandbits

    result = bytearray()
    for value in _text_glyphs(text, errors):
        if value == VALUES[' ']:
            value = next(spaces)
        elif value in OPTIONAL_DOT_VALUES:
            if optional_dots == 'always' or (random_bit is not None and random_bit(1)):
                value += D
        result.append(value)
    return bytes(result)


def decode_text(glyphs: Iterable[int], *, finish: bool = True) -> str:
    """Read any legal spelling, leaving a final accent pending when stepping."""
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
    if finish and pending:
        result.append(LITERALS[pending])
    return ''.join(result)
