import unittest
from random import Random
from unicodedata import normalize
from unittest.mock import Mock

from utils.alphabet import ALPHABET
from utils.handle_text import decode_text, encode_text


class TextTests(unittest.TestCase):
    def test_vectors(self) -> None:
        for values, expected in (
            ([], ''), ([0], ' '), ([64], ''), ([8, 55, 10, 53, 8, 22], 'ação'),
            ([100, 88, 28, 50, 12, 36], '¿Qué?'), ([50, 69, 8], 'á'), ([50, 41], '´1'),
            ([50, 50, 8], '´á'), ([50, 6, 8], '´a'), ([50], '´'), ([117, 8], '~a'),
            ([54, 2, 8], '¨a'), ([40, 104], '00'), ([50, 116, 8], '´^a'), ([55, 56, 10], '¸\nc'),
        ):
            with self.subTest(values=values):
                self.assertEqual(decode_text(values), expected)

    def test_canonical_values(self) -> None:
        for text, expected in (
            ('', []), ('{s}', [64]), ('"a"', [59, 8, 59]), ('a\r\n\rb', [8, 56, 56, 9]),
            ('ação', [8, 55, 10, 53, 8, 22]), ('¿Qué?', [100, 88, 28, 50, 12, 36]),
            ('´a ¨¸ ', [50, 6, 8, 3, 54, 0, 55, 3, 7]), ('^~', [116, 117]),
            ('…¿¡—[]', [98, 100, 101, 102, 124, 125]), ('  0\n', [6, 2, 40, 56]),
        ):
            with self.subTest(text=text):
                self.assertEqual(encode_text(text), bytes(expected))
        self.assertEqual(encode_text('`'), bytes([115]))

    def test_alphabet(self) -> None:
        base = ' ' * 8 + 'abcdefghijklmnopqrstuvwxyz' + ".,?!-'" + '0123456789'
        base += '\u0301\u0300\u0302\u0303\u0308\u0327\n:;"()/@'
        dotted = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' + "…,¿¡—'" + '0123456789'
        dotted += '\u0301`^~\u0308\u0327\n:;"[]/@'
        expected = (*base, *([''] * 8), *dotted)
        self.assertEqual(ALPHABET, expected)
        standalone_accents = {
            50: '´', 51: '`', 52: '^', 53: '~', 54: '¨', 55: '¸', 114: '´', 118: '¨', 119: '¸',
        }
        for value, char in enumerate(expected):
            with self.subTest(value=value):
                self.assertEqual(decode_text([value]), standalone_accents.get(value, char))

    def test_accents(self) -> None:
        rows = ('áéíóú', 'àèìòù', 'âêîôû', 'ãẽĩõũñ', 'äëïöü', 'ç')
        for prefix, row in enumerate(rows, 50):
            for char in row + row.upper():
                pair = normalize('NFD', char)
                values = bytes([prefix, 8 + ord(pair[0].lower()) - ord('a') + 64 * char.isupper()])
                with self.subTest(char=char):
                    self.assertEqual(encode_text(char), values)
                    self.assertEqual(encode_text(pair), values)
                    self.assertEqual(decode_text(values), char)
        self.assertEqual(decode_text([114, 69, 64, 72, 118, 12, 119, 10]), 'Áëç')
        self.assertEqual(decode_text([50, 10, 53, 32]), '´c~y')

    def test_spaces_and_moves(self) -> None:
        self.assertEqual(encode_text('{s}{sw}{w}{nw}{n}{ne}{e}{se}'), bytes(range(64, 72)))
        self.assertEqual(decode_text(range(8)), ' ' * 8)
        for rotation in range(8):
            self.assertEqual(decode_text([50, rotation, 6, 8]), '´ a')
        text = '\n "Y Code"  0123456789\n@a... — [] / : ; \n'
        self.assertEqual(decode_text(encode_text(text)), text)

    def test_space_modes(self) -> None:
        for direction, value in zip(('s', 'sw', 'w', 'nw', 'n', 'ne', 'e', 'se'), range(8)):
            with self.subTest(direction=direction):
                self.assertEqual(encode_text('a  b', space_mode=direction), bytes([8, value, value, 9]))
        for mode, rotations in (
            ('clockwise', [6, 7, 0, 1, 2, 3, 4, 5, 6]),
            ('counterclockwise', [6, 5, 4, 3, 2, 1, 0, 7, 6]),
        ):
            with self.subTest(mode=mode):
                self.assertEqual(encode_text(' ' * 9, space_mode=mode), bytes(rotations))
                self.assertEqual(encode_text('´a{ne}\r\n  ', space_mode=mode),
                                 bytes([50, rotations[0], 8, 69, 56, *rotations[1:3]]))

        directions = iter(('n', 'sw', 'w'))
        values = encode_text('´a{ne}  ', space_mode='interactive', choose_space=directions.__next__)
        self.assertEqual(values, bytes([50, 4, 8, 69, 1, 2]))
        self.assertEqual(list(directions), [])
        self.assertEqual(decode_text(values), '´a  ')
        with self.assertRaisesRegex(ValueError, 'direction chooser'):
            encode_text(' ', space_mode='interactive')
        with self.assertRaisesRegex(ValueError, 'Invalid space direction'):
            encode_text(' ', space_mode='interactive', choose_space=lambda: 'north')
        with self.assertRaisesRegex(ValueError, 'Unknown space mode'):
            encode_text('', space_mode='north')

    def test_optional_dot_policies(self) -> None:
        interchangeable = ',\'0123456789áäç\n:;"/@'
        dotted = [99, 103, *range(104, 114), 114, 8, 118, 8, 119, 10, 120, 121, 122, 123, 126, 127]
        self.assertEqual(encode_text(interchangeable, optional_dots='always'), bytes(dotted))
        self.assertEqual(decode_text(dotted), interchangeable)
        unchanged = ' aA{ne}…¿¡—[]^`~'
        expected = bytes([6, 8, 72, 69, 98, 100, 101, 102, 124, 125, 116, 115, 117])
        self.assertEqual(encode_text(unchanged, optional_dots='always'), expected)
        with self.assertRaisesRegex(ValueError, 'Unknown optional-dot policy'):
            encode_text('', optional_dots='sometimes')

    def test_random_dots_choose_independently_for_repeated_glyphs(self) -> None:
        rng = Mock(spec=Random)
        rng.getrandbits.side_effect = (1, 0, 0, 1, 1, 0)
        text = 'A 00,,áá{ne}^'
        values = encode_text(text, optional_dots='random', rng=rng)
        self.assertEqual(values, bytes([72, 4, 104, 40, 35, 99, 114, 8, 50, 8, 69, 116]))
        self.assertEqual(decode_text(values), 'A 00,,áá^')
        self.assertEqual(rng.getrandbits.call_count, 6)

        rng.getrandbits.reset_mock()
        self.assertEqual(encode_text(text, optional_dots='never', rng=rng),
                         bytes([72, 4, 40, 40, 35, 35, 50, 8, 50, 8, 69, 116]))
        rng.getrandbits.assert_not_called()

    def test_invalid_escapes(self) -> None:
        for errors in ('strict', 'ignore'):
            for escape in ('{NE}', '{north}', '{}', '{s', '}', '{#n}', '{ n}', '{n}e}'):
                with self.subTest(escape=escape, errors=errors), self.assertRaises(ValueError):
                    encode_text('a' + escape, errors)
            with self.assertRaisesRegex(ValueError, 'position 3'):
                encode_text('a{n{s}}', errors)

    def test_unsupported_input(self) -> None:
        for char in '#\t“”’ý\u0301':
            with self.assertRaisesRegex(ValueError, 'position 3'):
                encode_text('a\r\n' + char + '#')
        with self.assertRaisesRegex(ValueError, 'U\\+0023.*position 1'):
            encode_text('a#b')
        with self.assertRaisesRegex(ValueError, 'U\\+0063 U\\+0301.*position 1'):
            encode_text('ac\u0301b')
        self.assertEqual(encode_text('a#b', 'ignore'), bytes([8, 9]))
        self.assertEqual(encode_text('“a”\t# {s}\r', 'ignore'), bytes([8, 4, 64, 56]))
        for sample in (
            'ć', 'c\u0301', 'ý', 'y\u0301', 'č', 'c\u030c', 'q\u0301',
            'ệ', 'ê\u0323', 'e\u0302\u0323', 'e\u0323\u0302',
            'á\u0308', 'a\u0301\u0308', '1\ufe0f\u20e3', '´\u0301',
            '\u212a', '\u037e',
        ):
            with self.subTest(sample=sample):
                with self.assertRaisesRegex(ValueError, 'position 1'):
                    encode_text('a' + sample + 'b')
                self.assertEqual(encode_text(sample, 'ignore'), b'')
                self.assertEqual(encode_text('a' + sample + 'b', 'ignore'), bytes([8, 9]))
        with self.assertRaisesRegex(ValueError, 'U\\+0301.*position 0'):
            encode_text('\u0301\u0308')
        self.assertEqual(encode_text('\u0301\u0308', 'ignore'), b'')
        self.assertEqual(encode_text('a \u0301b', 'ignore'), bytes([8, 4, 9]))
        self.assertEqual(encode_text('a\n\u0301b', 'ignore'), bytes([8, 56, 9]))
        self.assertEqual(encode_text('a\r\n\u0301b', 'ignore'), bytes([8, 56, 9]))
        self.assertEqual(encode_text('{s}\u0301a', 'ignore'), bytes([64, 8]))
        with self.assertRaises(ValueError):
            encode_text('a', 'normalize')
        for bad in (-1, 128, True, 'a'):
            with self.assertRaises(ValueError):
                decode_text([bad])
