import unittest
from itertools import product
from random import Random

from utils.handle_matrix import Sheet, find_starts, place_glyphs, read_glyphs
from utils.handle_text import encode_text

STEPS = ((0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1))


class MatrixTests(unittest.TestCase):
    def test_find_starts(self) -> None:
        for cells, expected in (
            ({}, []),
            ({(3, -2): 0}, [((3, -2), b'\x00')]),
            ({(0, 0): 14, (2, 0): 10}, []),  # A blank cell stops either reading.
            ({(2, -2): 9, (1, -2): 8, (1, -1): 69}, [((1, -2), bytes([8, 69, 9]))]),
            ({(0, 1): 12, (0, 0): 8, (0, -1): 16}, [
                ((0, -1), bytes([16, 8, 12])), ((0, 0), bytes([8, 12, 16])),
            ]),
            ({(1, 0): 10, (0, 0): 14}, [((0, 0), bytes([14, 10])), ((1, 0), bytes([10, 14]))]),
        ):
            with self.subTest(cells=cells):
                self.assertEqual(list(find_starts(Sheet(cells, ()))), expected)

    def test_find_starts_rejects_malformed_sheets(self) -> None:
        for sheet in (
            Sheet({(0, 0): 8}, ((0, 0),)),
            Sheet({(0, 0): 8, (True, 2): 12}, ()),
            Sheet({(0, 0): 8, (1, 0): 128}, ()),
        ):
            with self.subTest(sheet=sheet), self.assertRaises(ValueError):
                list(find_starts(sheet))

    def test_find_starts_on_every_two_by_two_layout(self) -> None:
        points = ((-1, -1), (0, -1), (-1, 0), (0, 0))
        for values in product((None, *range(8)), repeat=4):
            cells = {point: value for point, value in zip(points, values) if value is not None}
            expected = []
            for start in cells:
                remaining = cells.copy()
                result = []
                point = start
                # A straight line through the grid contains at most two cells.
                # On reaching a read cell, the next step would leave the grid.
                while point in remaining:
                    value = remaining.pop(point)
                    result.append(value)
                    dx, dy = STEPS[value]
                    point = (point[0] + dx, point[1] + dy)
                if not remaining:
                    expected.append((start, bytes(result)))
            actual = list(find_starts(Sheet(dict(reversed(cells.items())), ())))
            self.assertEqual(actual, expected, f'Cells {cells}')

    def test_vectors(self) -> None:
        for text, values, points in (
            ('abc', [8, 9, 10], [(0, 0), (0, 1), (-1, 2)]),
            ('aei', [8, 12, 16], [(0, 0), (0, 1), (0, -1)]),
            ('Hebr', [79, 12, 9, 25], [(0, 0), (1, 1), (1, 0), (0, 1)]),
            ('a b', [8, 4, 9], [(0, 0), (0, 1), (0, -1)]),
            ('  b', [6, 2, 9], [(0, 0), (1, 0), (-1, 0)]),
            ('¨a', [54, 2, 8], [(0, 0), (1, 0), (-1, 0)]),
            ('a{ne}b', [8, 69, 9], [(0, 0), (0, 1), (1, 0)]),
        ):
            with self.subTest(text=text):
                expected = Sheet(dict(zip(points, values)), ((0, 0),))
                self.assertEqual(encode_text(text), bytes(values))
                self.assertEqual(place_glyphs(values), expected)
                shifted = {(x - 6, y + 7): value for (x, y), value in reversed(expected.cells.items())}
                self.assertEqual(read_glyphs(Sheet(shifted, ((-6, 7),))), bytes(values))

    def test_toward_start_uses_the_nearest_angle(self) -> None:
        for diagonal, straight, direction in ((2, 3, 2), (3, 2, 3)):
            with self.subTest(diagonal=diagonal, straight=straight):
                text = '{se}' * diagonal + '{e}' * straight + ' '
                values = bytes([71] * diagonal + [70] * straight + [direction])
                self.assertEqual(encode_text(text, space_mode='toward-start'), values)
                self.assertEqual(place_glyphs(values).cells[(5, diagonal)], direction)

    def test_toward_start_points_back_in_all_eight_directions(self) -> None:
        for move, silent, space in (
            ('s', 64, 4), ('sw', 65, 5), ('w', 66, 6), ('nw', 67, 7),
            ('n', 68, 0), ('ne', 69, 1), ('e', 70, 2), ('se', 71, 3),
        ):
            with self.subTest(move=move):
                self.assertEqual(encode_text('{' + move + '} '), bytes([silent, space]))

    def test_empty_and_zero(self) -> None:
        self.assertEqual(place_glyphs([]), Sheet({}, ()))
        self.assertEqual(read_glyphs(Sheet({}, ())), b'')
        for value in (0, 64):
            with self.subTest(value=value):
                expected = Sheet({(0, 0): value}, ((0, 0),))
                self.assertEqual(place_glyphs([value]), expected)
                self.assertEqual(read_glyphs(expected), bytes([value]))

    def test_malformed(self) -> None:
        start = ((0, 0),)
        for sheet in (
            Sheet({}, start), Sheet({(0, 0): 8}, ()), Sheet({(0, 0): 8}, start * 2),
            Sheet({(0, 1): 8}, start), Sheet({(0, 0): 8, (0, 2): 9}, start),
            Sheet({(0, 0): 128}, start), Sheet({(0.0, 0): 8}, start),
        ):
            with self.subTest(sheet=sheet), self.assertRaises(ValueError):
                read_glyphs(sheet)
        with self.assertRaises(ValueError):
            place_glyphs([-1])

    def test_long_jumps_and_sparse_diagonal(self) -> None:
        values = bytes([8, 12]) * 10000
        sheet = place_glyphs(values)
        self.assertEqual(sheet.cells[(0, 10000)], 12)
        self.assertEqual(sheet.cells[(0, -9999)], 8)
        self.assertEqual(read_glyphs(sheet), values)
        diagonal = place_glyphs([15] * 1000)
        self.assertEqual(diagonal.cells, {(n, n): 15 for n in range(1000)})
        self.assertEqual(read_glyphs(diagonal), bytes([15] * 1000))

    def test_dense_path_against_single_steps(self) -> None:
        values = bytes(Random(7).choices(range(128), k=5000))
        cells = {}
        x = y = 0
        for value in values:
            cells[x, y] = value
            dx, dy = STEPS[value % 8]
            while (x, y) in cells:
                x, y = x + dx, y + dy
        self.assertEqual(place_glyphs(values).cells, cells)
        self.assertEqual(read_glyphs(Sheet(cells, ((0, 0),))), values)
