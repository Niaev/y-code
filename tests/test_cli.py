import subprocess
import sys
import unittest
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from index import main
from utils.handle_formats import read_encoded, write_encoded

SCRIPT = Path(__file__).resolve().parents[1] / 'index.py'

# The start is (1, 1). The XML lists b, the silent northeast move, then a.
UNMARKED_SVG = b'''<svg xmlns="http://www.w3.org/2000/svg"
 xmlns:xlink="http://www.w3.org/1999/xlink" width="132" height="132" viewBox="0 0 132 132">
<rect width="100%" height="100%" fill="white"/>
<defs>
<g id="g8" transform="rotate(0)">
<path d="M-8 -8L0 0L8 -8M0 0V13" fill="none" stroke="black" stroke-width="1.95"
 stroke-linecap="round" stroke-linejoin="round"/><circle cx="-8" cy="-8" r="2.95"/>
</g>
<g id="g9" transform="rotate(45)">
<path d="M-8 -8L0 0L8 -8M0 0V13" fill="none" stroke="black" stroke-width="1.95"
 stroke-linecap="round" stroke-linejoin="round"/><circle cx="-8" cy="-8" r="2.95"/>
</g>
<g id="g69" transform="rotate(225)">
<path d="M-8 -8L0 0L8 -8M0 0V13" fill="none" stroke="black" stroke-width="1.95"
 stroke-linecap="round" stroke-linejoin="round"/><circle cx="0" cy="0" r="3.25"/>
</g>
</defs>
<use xlink:href="#g9" x="110" y="66"/>
<use xlink:href="#g69" x="66" y="110"/>
<use xlink:href="#g8" x="66" y="66"/>
</svg>'''


class CommandTests(unittest.TestCase):
    def invoke_cli(self, *args: str, data: bytes = b'') -> subprocess.CompletedProcess[bytes]:
        # Keep site packages disabled when the suite runs without them.
        flags = ['-S'] if sys.flags.no_site else []
        return subprocess.run(
            [sys.executable, *flags, str(SCRIPT), *args], input=data, capture_output=True, timeout=10,
        )

    def run_cli(self, *args: str, data: bytes = b'', error: str = '') -> bytes:
        result = self.invoke_cli(*args, data=data)
        if error:
            self.assertNotEqual(result.returncode, 0, (args, result.stdout, result.stderr))
            self.assertEqual(result.stdout, b'')
            self.assertIn(error.encode(), result.stderr)
            self.assertNotIn(b'Traceback', result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_pipes(self) -> None:
        svg = self.run_cli('encode', data='ação{sw}\r\n¿Qué?'.encode())
        self.assertTrue(svg.startswith(b'<svg'))
        self.assertEqual(self.run_cli('decode', '-', data=svg), 'ação\n¿Qué?'.encode())
        blank = self.run_cli('encode', '')
        self.assertEqual(self.run_cli('decode', '-', data=blank), b'')
        self.assertEqual(self.run_cli('encode', 'abc', '--to', 'glyphs'), b'8 9 10')
        self.assertEqual(self.run_cli('encode', '--from', 'binary', '--to', 'glyphs',
                                      data=b'abc'), b'48 88 76 48')

    def test_readings(self) -> None:
        frame = self.run_cli('convert', '-', '--to', 'yc', data=b'40 64')
        self.assertEqual(frame, bytes.fromhex('59430201 0000000000000002 5100'))
        self.run_cli('decode', '-', data=frame, error='--to text or --to binary')
        self.assertEqual(self.run_cli('decode', '-', '--to', 'binary', data=frame), b'Q')
        svg = self.run_cli('convert', '-', data=frame)
        self.assertEqual(self.run_cli('decode', '-', data=svg), b'0')
        self.assertEqual(self.run_cli('decode', '-', '--to', 'binary', data=svg), b'Q')
        self.assertEqual(self.run_cli('convert', '-', '--to', 'glyphs', data=svg), b'40 64')
        self.assertEqual(self.run_cli('convert', '-', '--to', 'bits', data=svg), b'0101000 1000000')

    def test_files(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'bytes.bin'
            frame = source.with_suffix('.yc')
            svg = source.with_suffix('.svg')
            binary = source.with_name('restored.bin')
            source.write_bytes(bytes(range(256)) + b'\0\0')
            self.run_cli('encode', '-i', str(source), error='--from binary')
            self.run_cli('encode', '--from', 'binary', '-i', str(source), '-o', str(frame))
            self.assertEqual(self.run_cli('decode', '-i', str(frame)), source.read_bytes())
            self.run_cli('convert', '-i', str(frame), '-o', str(svg))
            self.run_cli('decode', str(svg), '-o', str(binary))
            self.assertEqual(binary.read_bytes(), source.read_bytes())

    def test_convert_refuses_to_overwrite_input(self) -> None:
        original = bytes.fromhex('59430202 0000000000000002 5100')
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'source.yc'
            source.write_bytes(original)
            alias = source.with_name('alias.yc')
            alias.hardlink_to(source)
            for output in (source, alias):
                with self.subTest(output=output.name):
                    self.run_cli('convert', str(source), '--to', 'bits', '-o', str(output),
                                 error='different output')
                    self.assertEqual(source.read_bytes(), original)
                    self.assertEqual(alias.read_bytes(), original)

    def test_convert_yc_preserves_recorded_reading(self) -> None:
        # The same payload has three distinct readings depending on the mode byte.
        for mode, decoded in (('00', b'0'), ('01', None), ('02', b'Q')):
            with self.subTest(mode=mode):
                frame = bytes.fromhex(f'594302{mode} 0000000000000002 5100')
                converted = self.run_cli('convert', '--to', 'yc', data=frame)
                self.assertEqual(converted, frame)
                if decoded is None:
                    self.run_cli('decode', data=converted, error='stores exact glyphs')
                else:
                    self.assertEqual(self.run_cli('decode', data=converted), decoded)

    def test_binary_requires_explicit_input_and_can_restore_any_suffix(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'input.bin'
            output = Path(directory) / 'restored.png'
            source.write_bytes(b'abc')
            self.run_cli('encode', '-i', str(source), error='--from binary')
            self.assertEqual(self.run_cli('encode', '--from', 'text', '-i', str(source),
                                          '--to', 'glyphs'), b'8 9 10')
            data = b'\x89PNG\r\n\x1a\n\x00\xff\x00'
            frame = self.run_cli('encode', '--from', 'binary', '--to', 'yc', data=data)
            self.run_cli(
                'decode', '-o', str(output), data=frame,
                error='The .png extension selects an encoded format. '
                      'Use convert, or choose --to binary or --to text.',
            )
            upper = Path(directory) / 'Back.SVG'
            self.run_cli(
                'decode', '-o', str(upper), data=frame,
                error='The .SVG extension selects an encoded format. '
                      'Use convert, or choose --to binary or --to text.',
            )
            self.run_cli('decode', '--to', 'binary', '-o', str(output), data=frame)
            self.assertEqual(output.read_bytes(), data)

    def test_yc_reading_mismatch_requires_explicit_target(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            binary_yc = bytes.fromhex('59430202 0000000000000002 5100')
            text_yc = bytes.fromhex('59430200 0000000000000002 5100')
            glyphs_yc = bytes.fromhex('59430201 0000000000000002 5100')

            txt = root / 'restored.txt'
            self.run_cli(
                'decode', '-o', str(txt), data=binary_yc,
                error='This .yc file records a binary reading, while .txt selects text. '
                      'Choose --to binary or --to text.',
            )
            self.run_cli('decode', '--to', 'binary', '-o', str(txt), data=binary_yc)
            self.assertEqual(txt.read_bytes(), b'Q')
            self.run_cli('decode', '--to', 'text', '-o', str(txt), data=binary_yc)
            self.assertEqual(txt.read_bytes(), b'0')

            bin_out = root / 'note.BIN'
            self.run_cli(
                'decode', '-o', str(bin_out), data=text_yc,
                error='This .yc file records a text reading, while .BIN selects binary. '
                      'Choose --to text or --to binary.',
            )
            self.run_cli('decode', '--to', 'text', '-o', str(bin_out), data=text_yc)
            self.assertEqual(bin_out.read_bytes(), b'0')
            self.run_cli('decode', '--to', 'binary', '-o', str(bin_out), data=text_yc)
            self.assertEqual(bin_out.read_bytes(), b'Q')

            # Matching extensions and exact-glyph .yc files need no --to override.
            matching_txt = root / 'match.txt'
            matching_bin = root / 'match.bin'
            self.run_cli('decode', '-o', str(matching_txt), data=text_yc)
            self.assertEqual(matching_txt.read_bytes(), b'0')
            self.run_cli('decode', '-o', str(matching_bin), data=binary_yc)
            self.assertEqual(matching_bin.read_bytes(), b'Q')

            exact_txt = root / 'exact.txt'
            exact_bin = root / 'exact.bin'
            self.run_cli('decode', '-o', str(exact_txt), data=glyphs_yc)
            self.assertEqual(exact_txt.read_bytes(), b'0')
            self.run_cli('decode', '-o', str(exact_bin), data=glyphs_yc)
            self.assertEqual(exact_bin.read_bytes(), b'Q')

    def test_written_bits(self) -> None:
        bits = self.run_cli('encode', 'aei', '--to', 'bits')
        self.assertEqual(bits, b'0001000 0001100 0010000')
        self.assertEqual(self.run_cli('decode', '-', data=bits), b'aei')
        svg = self.run_cli('convert', '-', data=bits)
        self.assertEqual(self.run_cli('convert', '-', '--to', 'bits', data=svg), bits)
        empty = self.run_cli('encode', '', '--to', 'bits')
        self.assertEqual(self.run_cli('decode', '-', data=empty), b'')

    def test_ambiguous_numbers_and_overrides(self) -> None:
        self.run_cli('decode', '-', data=b'111 110', error='--from bits or --from glyphs')
        self.run_cli('convert', '-', data=b'0 1', error='Ambiguous')

        # Glyphs 0 to 7 written as bits are also small decimal numbers.
        spaces = self.run_cli('encode', '  ', '--to', 'bits')
        self.assertEqual(spaces, b'0000110 0000010')
        self.assertEqual(self.run_cli('decode', '-', data=spaces), b'  ')
        self.assertEqual(self.run_cli('convert', '-', '--to', 'glyphs', data=b'0000000'), b'0')
        self.assertEqual(self.run_cli('convert', '-', '--from', 'glyphs', '--to', 'bits',
                                      data=b'0000110'), b'1101110')
        with TemporaryDirectory() as directory:
            bits = Path(directory) / 'message.bits'
            glyphs = bits.with_suffix('.glyphs')
            bits.write_text('111 110')
            self.run_cli('encode', '-i', str(bits), error='convert')
            self.run_cli('convert', str(bits), '-o', str(glyphs))
            self.assertEqual(glyphs.read_bytes(), b'7 6')
            self.run_cli('convert', str(bits), '--from', 'glyphs', '--to', 'bits',
                         '-o', str(glyphs))
            self.assertEqual(glyphs.read_bytes(), b'1101111 1101110')
            self.assertEqual(self.run_cli('decode', '--from', 'glyphs', str(bits)), b'76')
            self.assertEqual(self.run_cli('decode', str(bits)), b'  ')

    def test_errors(self) -> None:
        self.run_cli('decode', '-', data=b'YC', error='Incomplete')
        self.run_cli('decode', '-', data=b'00010x0', error='binary digits')
        self.run_cli('decode', '-', data=b'\xff\xd8\xff',
                     error='Not a recognized Y Code format. Choose --from')
        self.run_cli('decode', '-', data=b'hello world',
                     error='Not a recognized Y Code format. Choose --from')
        self.run_cli('decode', '-', '--from', 'bits', data=b'\xff', error='binary digits')
        self.run_cli('decode', '-', '--from', 'glyphs', data=b'\xff', error='decimal glyphs')
        self.run_cli('encode', 'a#', error='Unsupported')
        self.run_cli('encode', '{north}', '--errors', 'ignore', error='movement')
        self.run_cli('convert', '-', '--from', 'glyphs', data=b'128', error='Invalid glyph')
        self.run_cli('convert', '-', '--from', 'bits', data=b'12', error='binary digits')
        self.run_cli('encode', 'a', '--cell-size', '0', error='positive')
        self.run_cli('encode', 'a', '--from', 'binary', error='standard input')
        self.run_cli('encode', '--from', 'binary', '--errors', 'ignore', error='--errors')
        self.run_cli('convert', '-', '--to', 'bits', '--cell-size', '1', error='SVG or PNG')
        frame = self.run_cli('encode', 'a#b', '--errors', 'ignore', '--to', 'yc')
        self.assertEqual(self.run_cli('decode', '-', data=frame), b'ab')

    def test_command_boundaries(self) -> None:
        for args in (
            ('render', '-'), ('encode', '--mode', 'binary'), ('encode', '--format', 'svg'),
            ('encode', '--from', 'glyphs'), ('decode', '--to', 'bits'),
            ('decode', '--cell-size', '16'), ('decode', '--from', 'png'),
            ('convert', '--to', 'text'), ('convert', '--errors', 'ignore'),
        ):
            with self.subTest(args=args):
                self.run_cli(*args, error='error:')

    def test_optional_png(self) -> None:
        installed = find_spec('PIL') is not None
        for args in [('encode', 'aei'), ('convert', '-')]:
            png = self.run_cli(*args, '--to', 'png', data=b'8 12 16',
                               error='' if installed else 'Pillow')
            if installed:
                self.assertTrue(png.startswith(b'\x89PNG'))
                self.run_cli('decode', '-', data=png, error='export only')

    def test_remove_circle(self) -> None:
        marked = self.run_cli('encode', 'aei')
        hidden = self.run_cli('encode', 'aei', '--remove-circle')
        self.assertEqual(self.run_cli('convert', '-', '--remove-circle', data=marked), hidden)
        self.run_cli('decode', '-', data=hidden, error='starting circle')
        self.run_cli('encode', 'aei', '--to', 'yc', '--remove-circle', error='SVG or PNG')

    def test_find_start_in_svg(self) -> None:
        self.run_cli('decode', data=UNMARKED_SVG, error='starting circle')
        result = self.invoke_cli('decode', '--find-start', data=UNMARKED_SVG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'ab')
        self.assertEqual(result.stderr.decode(), '[+] Found — 3 glyphs, 3 starts tested, 1 valid start.\n'
                                                 '    Start: (1, 1).\n')
        self.assertEqual(self.run_cli('convert', '-', '--find-start', '--to', 'glyphs',
                                      data=UNMARKED_SVG), b'8 69 9')
        marked = self.run_cli('convert', '-', '--find-start', data=UNMARKED_SVG)
        self.assertEqual(self.run_cli('decode', '-', data=marked), b'ab')
        self.run_cli('decode', '-', '--find-start', data=marked, error='without starting circles')

    def test_find_start_failures_leave_output_untouched(self) -> None:
        ambiguous = self.run_cli('encode', 'aei', '--remove-circle')
        disconnected = UNMARKED_SVG.replace(b'#g9" x="110" y="66"', b'#g9" x="22" y="22"')
        empty = self.run_cli('encode', '', '--remove-circle')
        failures = (
            ('ambiguous', ambiguous,
             'Ambiguous — 3 glyphs, 3 starts tested, 2 valid starts.\n'
             '    Valid starts: (0, 0), (0, 1).\n'
             '    The drawing alone cannot identify the intended reading.'),
            ('disconnected', disconnected, 'No valid start — 3 glyphs, 3 starts tested, 0 valid starts.'),
            ('empty', empty, 'No valid start — 0 glyphs, 0 starts tested, 0 valid starts.'),
        )
        with TemporaryDirectory() as directory:
            existing = Path(directory) / 'existing'
            missing = Path(directory) / 'missing'
            existing.write_bytes(b'keep this file')
            for command in ('decode', 'convert'):
                for problem, drawing, error in failures:
                    with self.subTest(command=command, problem=problem):
                        self.run_cli(command, '-', '--find-start', data=drawing, error=error)
                        self.run_cli(command, '-', '--find-start', '-o', str(missing),
                                     data=drawing, error=error)
                        self.assertFalse(missing.exists())
                        self.run_cli(command, '-', '--find-start', '-o', str(existing),
                                     data=drawing, error=error)
                        self.assertEqual(existing.read_bytes(), b'keep this file')

    def test_find_start_requires_svg(self) -> None:
        self.run_cli('convert', '-', '--from', 'bits', '--find-start', data=b'0001000',
                     error='--find-start requires an unmarked Y Code SVG.')

    def test_writer_options(self) -> None:
        self.assertEqual(self.run_cli('encode', 'a 0\n  b', '--space-mode', 'clockwise',
                                      '--optional-dots', 'always', '--to', 'glyphs'),
                         b'8 6 104 120 7 0 9')
        for args in (('--space-mode', 'e'), ('--optional-dots', 'never')):
            self.run_cli('encode', '--from', 'binary', *args, error='require text input')
        for command, option, choice in (
            ('decode', '--space-mode', 'n'), ('convert', '--optional-dots', 'random'),
        ):
            self.run_cli(command, option, choice, error='unrecognized arguments')

    def test_default_and_eastward_spaces_in_text_frames(self) -> None:
        header = '59430200 0000000000000003'
        toward_start = bytes.fromhex(f'{header} 101048')
        east = bytes.fromhex(f'{header} 101848')
        self.assertEqual(self.run_cli('encode', 'a b', '--to', 'yc'), toward_start)
        self.assertEqual(self.run_cli('encode', 'a b', '--space-mode', 'e', '--to', 'yc'), east)
        for frame, glyphs in ((toward_start, b'8 4 9'), (east, b'8 6 9')):
            with self.subTest(glyphs=glyphs):
                self.assertEqual(self.run_cli('decode', '-', data=frame), b'a b')
                self.assertEqual(self.run_cli('convert', '-', '--to', 'glyphs', data=frame), glyphs)

    def test_interactive_space_prompts(self) -> None:
        args = ('--space-mode', 'interactive', '--to', 'glyphs')
        result = self.invoke_cli('encode', 'a  b', *args, data=b'north\nn\nsw\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'8 4 1 9')
        self.assertEqual(result.stderr.count(b'Space direction'), 3)
        self.assertIn(b'Choose one of the listed directions', result.stderr)
        self.run_cli('encode', 'a b', *args, error='Input ended while choosing a space direction')
        self.run_cli('encode', '-i', '-', *args, data=b'a b', error='stdin can answer prompts')
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'message.txt'
            path.write_text('a b', encoding='utf-8')
            self.assertEqual(self.run_cli('encode', '-i', str(path), *args, data=b'se\n'), b'8 7 9')

    def test_terminal(self) -> None:
        for argv, source, expected in (
            (['index.py', 'decode', '-'], b'0001000', b'a\n'),
            (['index.py', 'decode', '-'], b'0001000 0111000', b'a\n'),
            (['index.py', 'decode', '-'], b'', b''),
            (['index.py', 'encode', 'a', '--to', 'bits'], b'', b'0001000\n'),
            (['index.py', 'encode', 'a', '--to', 'glyphs'], b'', b'8\n'),
            (['index.py', 'encode', '', '--to', 'bits'], b'', b''),
            (['index.py', 'decode', '-'], bytes.fromhex('59430202 0000000000000002 5100'), b'Q'),
        ):
            with self.subTest(argv=argv, source=source), patch.object(sys, 'argv', argv), \
                    patch('sys.stdin') as stdin, patch('sys.stdout') as stdout:
                stdin.buffer = BytesIO(source)
                stdout.buffer = BytesIO()
                stdout.isatty.return_value = True
                self.assertEqual(main(), 0)
                self.assertEqual(stdout.buffer.getvalue(), expected)


class FormatTests(unittest.TestCase):
    def test_every_conversion_preserves_every_glyph(self) -> None:
        values = bytes(range(128))
        formats = ('bits', 'glyphs', 'yc', 'svg')
        for source in formats:
            data = write_encoded(values, source)
            mode, original = read_encoded(data, source)
            self.assertEqual(original, values)
            for target in formats:
                with self.subTest(source=source, target=target):
                    encoded = write_encoded(original, target, mode)
                    self.assertEqual(read_encoded(encoded, target)[1], values)

    def test_only_yc_retains_the_reading(self) -> None:
        for mode in ('text', 'binary', 'glyphs'):
            values = bytes([40, 64])
            for target in ('bits', 'glyphs', 'yc', 'svg'):
                data = write_encoded(values, target, mode)
                self.assertEqual(read_encoded(data), (mode if target == 'yc' else None, values))

    def test_unknown_source_checked_before_decoding(self) -> None:
        for data in (b'\xff', b'8 9', b'YC'):
            with self.subTest(data=data), \
                    self.assertRaisesRegex(ValueError, 'Unknown input format'):
                read_encoded(data, 'bogus')
