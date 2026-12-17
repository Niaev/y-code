import unittest
from unicodedata import normalize

from utils.alphabet import ALPHABET
from utils.handle_text import decode_text, encode_text


class TextTests(unittest.TestCase):
    def test_vectors(self) -> None:
        for values, expected in (
            ([], ''), ([0], ' '), ([64], ''), ([8, 55, 10, 53, 8, 22], 'ação'),
            ([100, 88, 28, 50, 12, 36], '¿Qué?'), ([50, 69, 8], 'á'), ([50, 41], '´1'),
            ([50, 50, 8], '´á'), ([50, 6, 8], '´a'), ([50], '´'), ([117, 8], '~a'),
            ([40, 104], '00'), ([50, 116, 8], '´^a'), ([55, 56, 10], '¸\nc'),
        ):
            with self.subTest(values=values):
                self.assertEqual(decode_text(values), expected)

    def test_canonical_values(self) -> None:
        for text, expected in (
            ('', []), ('{s}', [64]), ('"a"', [59, 8, 59]), ('a\r\n\rb', [8, 56, 56, 9]),
            ('ação', [8, 55, 10, 53, 8, 22]), ('¿Qué?', [100, 88, 28, 50, 12, 36]),
            ('´a ¨¸ ', [50, 6, 8, 6, 54, 6, 55, 6, 6]), ('^~', [116, 117]),
            ('…¿¡—[]', [98, 100, 101, 102, 124, 125]), ('  0\n', [6, 6, 40, 56]),
        ):
            self.assertEqual(list(encode_text(text)), expected)
        self.assertEqual(encode_text('`'), bytes([115]))

    def test_alphabet(self) -> None:
        base = ' ' * 8 + 'abcdefghijklmnopqrstuvwxyz' + ".,?!-'" + '0123456789'
        base += '\u0301\u0300\u0302\u0303\u0308\u0327\n:;"()/@'
        dotted = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' + "…,¿¡—'" + '0123456789'
        dotted += '\u0301`^~\u0308\u0327\n:;"[]/@'
        self.assertEqual(ALPHABET, (*base, *([''] * 8), *dotted))
        pairs = [i for i in range(64) if ALPHABET[i] == ALPHABET[i + 64]]
        self.assertEqual(len(pairs), 21)
        for value in pairs:
            self.assertEqual(decode_text([value, 8]), decode_text([value + 64, 8]))
        for value in range(128):
            text = decode_text([value])
            self.assertEqual(decode_text(encode_text(text)), text)

    def test_accents(self) -> None:
        rows = ('áéíóú', 'àèìòù', 'âêîôû', 'ãẽĩõũñ', 'äëïöü', 'ç')
        for prefix, row in enumerate(rows, 50):
            for char in row + row.upper():
                pair = normalize('NFD', char)
                values = bytes([prefix, 8 + ord(pair[0].lower()) - ord('a') + 64 * char.isupper()])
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
        self.assertEqual(encode_text('“a”\t# {s}\r', 'ignore'), bytes([8, 6, 64, 56]))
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
        self.assertEqual(encode_text('a \u0301b', 'ignore'), bytes([8, 6, 9]))
        self.assertEqual(encode_text('a\n\u0301b', 'ignore'), bytes([8, 56, 9]))
        self.assertEqual(encode_text('a\r\n\u0301b', 'ignore'), bytes([8, 56, 9]))
        self.assertEqual(encode_text('{s}\u0301a', 'ignore'), bytes([64, 8]))
        with self.assertRaises(ValueError):
            encode_text('a', 'normalize')
        for bad in (-1, 128, True, 'a'):
            with self.assertRaises(ValueError):
                decode_text([bad])
