import unittest
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from utils.handle_images import parse_svg, render_png, render_svg
from utils.handle_matrix import Sheet, place_glyphs, read_glyphs

IMAGES = Path(__file__).resolve().parents[1] / 'imgs'
HREF = '{http://www.w3.org/1999/xlink}href'


class ImageTests(unittest.TestCase):
    def test_geometry_matches_chart_and_logo(self) -> None:
        chart = ET.parse(IMAGES / 'alphabet.svg')
        logo = ET.parse(IMAGES / 'y-code.svg')
        sheet = place_glyphs(range(128))
        root = ET.fromstring(render_svg(sheet))
        self.assertEqual(len(root[1]), 128)
        self.assertEqual(len(root.findall('{*}use')), 128)
        self.assertEqual(len(root.findall('{*}circle')), 1)
        self.assertEqual(read_glyphs(parse_svg(render_svg(sheet))), bytes(range(128)))
        for value, symbol in enumerate(root[1]):
            sample = chart.find(f".//*[@id='v{value}']")[0]
            self.assertEqual(symbol.get('id'), f'g{value}')
            self.assertTrue(sample.get('transform').endswith(symbol.get('transform')))
            self.assertEqual(len(sample), len(symbol))
            for ref, actual in zip(sample, symbol):
                expected = chart.find(f".//*[@id='{ref.get(HREF)[1:]}']")
                self.assertEqual(actual.tag, expected.tag)
                keys = ('cx', 'cy', 'r', 'd', 'stroke-width', 'stroke-linecap', 'stroke-linejoin')
                for key in keys:
                    self.assertEqual(actual.get(key, '0'), expected.get(key, '0'))
        rotations = [group.get('transform') for group in root[1][-8:]]
        self.assertEqual([node.get('transform') for node in logo.findall('{*}use')], rotations)
        for node in logo.findall('{*}use'):
            self.assertEqual(node.get(HREF), '#full')
        full = logo.find(".//*[@id='full']")
        self.assertEqual(len(full), 5)
        for actual, expected in zip(full, root[1][-1]):
            for key in ('cx', 'cy', 'r', 'd', 'stroke-width'):
                self.assertEqual(actual.get(key, '0'), expected.get(key, '0'))

    def test_sparse_and_repeated(self) -> None:
        data = render_svg(place_glyphs([11] * 1000), cell_size=16)
        root = ET.fromstring(data)
        self.assertEqual(root.get('width'), '16000')
        self.assertEqual(root.get('height'), '16000')
        self.assertEqual(root.get('viewBox'), '0 0 44000 44000')
        self.assertEqual(len(root[1]), 1)
        self.assertEqual(len(root.findall('{*}use')), 1000)
        self.assertEqual(read_glyphs(parse_svg(data)), bytes([11] * 1000))

    def test_start_and_order(self) -> None:
        blank = render_svg(place_glyphs([]))
        self.assertNotIn(b'<circle', blank)
        self.assertEqual(read_glyphs(parse_svg(blank)), b'')
        sheet = Sheet({(6, 4): 16, (6, 6): 12, (6, 5): 8}, ((6, 5),))
        self.assertEqual(read_glyphs(parse_svg(render_svg(sheet))), bytes([8, 12, 16]))
        for value in (0, 64):
            drawing = render_svg(place_glyphs([value]))
            self.assertEqual(read_glyphs(parse_svg(drawing)), bytes([value]))

    def test_bad_svg(self) -> None:
        data = render_svg(place_glyphs([8, 8]))
        for bad in (
            b'', b'<svg/>', data[:-12], data.replace(b'rotate(0)', b'rotate(45)'),
            data.replace(b'#g8', b'#g0'), data.replace(b'y="66"', b'y="22"'),
            data.replace(b'x="22"', b'x="21"'), data.replace(b'cy="22"', b'cy="110"'),
            data.replace(b'<use ', b'<use transform="translate(44 0)" '),
            data.replace(b'r="19"', b'r="0"'),
            b'<!DOCTYPE svg>' + data,
        ):
            with self.subTest(data=bad), self.assertRaises(ValueError):
                read_glyphs(parse_svg(bad))
        with self.assertRaises(ValueError):
            render_svg(Sheet({(0, 0): 0}, ()))
        with self.assertRaises(ValueError):
            render_svg(place_glyphs([]), 0)
        for bad_sheet in (
            Sheet({123: 8}, (123,)),
            Sheet({(0,): 8}, ((0,),)),
            Sheet({(0, 0, 0): 8}, ((0, 0, 0),)),
            Sheet({(0, 0): 8}, ([0, 0],)),
            Sheet({(1, 0): 8}, ((1.0, 0),)),
            Sheet({(1, 0): 8}, ((True, 0),)),
            Sheet({(0, 0): 8, 'bad': 9}, ((0, 0),)),
        ):
            for render in (render_svg, render_png):
                with self.subTest(sheet=bad_sheet, render=render.__name__), \
                        self.assertRaisesRegex(ValueError, 'Invalid cell coordinates'):
                    render(bad_sheet)

    def test_png_limits_before_allocation(self) -> None:
        for value, length, size in ((15, 1000, 44), (8, 2000, 44), (8, 1, 513), (8, 1, 0)):
            with self.assertRaisesRegex(ValueError, 'PNG|Cell size'):
                render_png(place_glyphs([value] * length), size)

    @unittest.skipUnless(find_spec('PIL'), 'PNG export needs Pillow')
    def test_png(self) -> None:
        from PIL import Image

        blank = Image.open(BytesIO(render_png(place_glyphs([]))))
        self.assertEqual(blank.getextrema(), (255, 255))
        cells = {(i % 16, i // 16): i for i in range(128)}
        image = Image.open(BytesIO(render_png(Sheet(cells, ((0, 0),)), 32)))
        self.assertEqual(image.format, 'PNG')
        self.assertEqual(image.size, (512, 256))
        tiles = set()
        for x, y in cells:
            tile = image.crop((32 * x, 32 * y, 32 * (x + 1), 32 * (y + 1)))
            tiles.add(tile.tobytes())
            self.assertEqual(tile.getpixel((16, 2)) < 128, (x, y) == (0, 0))
        self.assertEqual(len(tiles), 128)

    def test_hide_only_start(self) -> None:
        sheet = place_glyphs([8, 12, 16])
        hidden = parse_svg(render_svg(sheet, remove_circle=True))
        self.assertEqual(hidden.cells, parse_svg(render_svg(sheet)).cells)
        self.assertEqual(list(hidden.cells), [(0, 0), (0, 1), (0, 2)])
        reversed_sheet = Sheet(dict(reversed(sheet.cells.items())), sheet.starts)
        self.assertEqual(render_svg(sheet, remove_circle=True),
                         render_svg(reversed_sheet, remove_circle=True))
        self.assertEqual(hidden.starts, ())
        with self.assertRaisesRegex(ValueError, 'starting circle'):
            read_glyphs(hidden)
        blank = place_glyphs([])
        self.assertEqual(render_svg(blank, remove_circle=True), render_svg(blank))

    @unittest.skipUnless(find_spec('PIL'), 'PNG export needs Pillow')
    def test_hidden_png(self) -> None:
        from PIL import Image

        sheet = place_glyphs([8, 8])
        marked = Image.open(BytesIO(render_png(sheet, 32)))
        plain = Image.open(BytesIO(render_png(sheet, 32, remove_circle=True)))
        tile = marked.crop((0, 32, 32, 64)).tobytes()
        self.assertEqual(plain.tobytes(), tile * 2)
        self.assertNotEqual(marked.tobytes(), plain.tobytes())
