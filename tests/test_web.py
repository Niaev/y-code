"""Known examples shared by the browser and the Python CLI."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from utils.handle_images import parse_svg, render_svg
from utils.handle_matrix import Sheet
from utils.web_app import launch
from utils.web_bridge import dispatch
from utils.web_pages import assemble_pages


def request(action, **data):
    return json.loads(dispatch(json.dumps(dict(action=action, **data))))['result']


class WebTests(unittest.TestCase):
    def test_source_launch_requires_explicit_runtime_setup(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict('os.environ', {'XDG_CACHE_HOME': directory}),
            patch('utils.web_app.WEB', Path(directory) / 'web'),
            patch('utils.web_app.urlopen') as download,
        ):
            with self.assertRaisesRegex(ValueError, r'python3 index\.py web --setup'):
                launch(0, False, 'write')
            download.assert_not_called()

    def test_web_build_routes_keep_shared_navigation_and_original_docs(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            assemble_pages(root, site)
            home = (site / 'index.html').read_text(encoding='utf-8')
            chart = (site / 'alphabet.html').read_text(encoding='utf-8')
            specification = (site / 'specification.html').read_text(encoding='utf-8')
            self.assertIn('role="tablist"', home)
            self.assertNotIn('id="alphabet-chart"', home)
            self.assertIn('id="alphabet-chart"', chart)
            self.assertIn('<section id="alphabet">', chart)
            self.assertIn('data-nav="alphabet" aria-current="page"', chart)
            self.assertIn('data-document="specification"', specification)
            for page in site.glob('*.html'):
                with self.subTest(page=page.name):
                    shell = page.read_text(encoding='utf-8')
                    self.assertEqual(shell.count('id="enter-hologram"'), 1)
                    self.assertEqual(shell.count('id="holo-dialog"'), 1)
            self.assertEqual((site / 'manual/SPECIFICATION.md').read_bytes(),
                             (root / 'SPECIFICATION.md').read_bytes())

    def test_trace_crosses_the_circled_glyph(self):
        result = request('write', text='aei', mode='e', dots='never', seed=0)
        sheet = result['sheet']
        self.assertEqual(sheet, {'cells': [[0, 0, 8], [0, 1, 12], [0, -1, 16]], 'starts': [[0, 0]]})
        self.assertEqual(request('trace', sheet=sheet),
                         {'steps': [[0, 0, 8], [0, 1, 12], [0, -1, 16]], 'end': [0, 2],
                          'text': 'aei', 'unread': 0})

    def test_inserted_character_maps_to_its_glyph_after_a_silent_move(self):
        result = request('write', text='a {ne}ção', prefix='a {ne}ç', dots='never', seed=0)
        self.assertEqual(result['landing'], 4)
        self.assertEqual(result['sheet']['cells'][4][2], 10)

    def test_text_so_far_leaves_an_accent_pending(self):
        self.assertEqual(request('text', values=[53], finish=False), '')
        self.assertEqual(request('text', values=[53], finish=True), '~')
        self.assertEqual(request('text', values=[53, 69, 8], finish=True), 'ã')

    def test_svg_written_by_browser_is_readable_by_cli(self):
        sheet = {'cells': [[0, 0, 8], [0, 1, 69], [1, 0, 9]], 'starts': [[0, 0]]}
        output = request('svg', sheet=sheet)
        self.assertEqual(parse_svg(output.encode('ascii')),
                         Sheet({(0, 0): 8, (0, 1): 69, (1, 0): 9}, ((0, 0),)))

    def test_unmarked_svg_keeps_both_valid_starts(self):
        sheet = Sheet({(0, 0): 16, (0, 1): 8, (0, 2): 12}, ((0, 1),))
        opened = request('open', svg=render_svg(sheet, remove_circle=True).decode('ascii'))
        self.assertEqual(opened['sheet']['starts'], [])
        self.assertEqual(opened['candidates'], [[0, 0], [0, 1]])

    def test_web_export_can_hide_the_start_without_moving_glyphs(self):
        sheet = {'cells': [[0, 1, 8], [0, 2, 12], [0, 0, 16]], 'starts': [[0, 1]]}
        output = request('svg', sheet=sheet, remove_circle=True)
        parsed = parse_svg(output.encode('ascii'))
        self.assertEqual(parsed, Sheet({(0, 1): 8, (0, 2): 12, (0, 0): 16}, ()))
        self.assertEqual(list(parsed.cells), [(0, 0), (0, 1), (0, 2)])
        self.assertEqual(request('open', svg=output)['candidates'], [[0, 0], [0, 1]])

    def test_write_controls_use_standard_space_and_dot_values(self):
        result = request('write', text='0 0', mode='interactive', dots='always', seed=0, spaces=['ne'])
        self.assertEqual(result['spaces'], 1)
        self.assertEqual([value for _, _, value in result['sheet']['cells']], [104, 5, 104])

    def test_writer_defaults_to_toward_start(self):
        mode = request('alphabet')['default_space_mode']
        self.assertEqual(mode, 'toward-start')
        options = dict(text='a b', dots='never', seed=0)
        default = request('write', **options)
        self.assertEqual(default['sheet'], {'cells': [[0, 0, 8], [0, 1, 4], [0, -1, 9]], 'starts': [[0, 0]]})
        self.assertEqual(request('write', mode=mode, **options), default)
        east = request('write', mode='e', **options)
        self.assertEqual(east['sheet'], {'cells': [[0, 0, 8], [0, 1, 6], [1, 1, 9]], 'starts': [[0, 0]]})
