import subprocess
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / 'index.py'


class CommandTests(unittest.TestCase):
    def run_cli(self, *args: str, data: bytes = b'', success: bool = True) -> bytes:
        result = subprocess.run([sys.executable, str(SCRIPT), *args], input=data, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b'')
            self.assertIn(b'[-]', result.stderr)
            self.assertNotIn(b'Traceback', result.stderr)
        return result.stdout

    def test_pipes(self) -> None:
        svg = self.run_cli('encode', data='ação{sw}\r\n¿Qué?'.encode())
        self.assertTrue(svg.startswith(b'<svg'))
        self.assertEqual(self.run_cli('decode', '-', data=svg), 'ação\n¿Qué?'.encode())
        blank = self.run_cli('encode', '')
        self.assertEqual(self.run_cli('decode', '-', data=blank), b'')

    def test_three_readings(self) -> None:
        frame = self.run_cli('encode', '--mode', 'glyphs', '40 64', '-f', 'yc')
        self.assertEqual(self.run_cli('decode', '-', data=frame), b'40 64')
        svg = self.run_cli('render', '-', data=frame)
        for mode, output in (('text', b'0'), ('glyphs', b'40 64'), ('binary', b'Q')):
            self.assertEqual(self.run_cli('decode', '-', '--mode', mode, data=svg), output)
        self.assertEqual(self.run_cli('decode', '-', data=svg), b'0')

    def test_files(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'bytes'
            frame = source.with_suffix('.yc')
            svg = source.with_suffix('.svg')
            source.write_bytes(bytes(range(256)) + b'\0\0')
            self.run_cli('encode', '--mode', 'binary', '-i', str(source), '-o', str(frame))
            self.assertEqual(self.run_cli('decode', str(frame)), source.read_bytes())
            self.run_cli('render', str(frame), '-o', str(svg))
            self.assertEqual(self.run_cli('decode', str(svg), '--mode', 'binary'), source.read_bytes())
            self.run_cli('decode', str(frame), '-o', str(frame), success=False)
            self.assertTrue(frame.read_bytes().startswith(b'YC'))

    def test_errors(self) -> None:
        for args in (
            ('encode', 'a#'), ('encode', '{north}', '--errors', 'ignore'),
            ('encode', '128', '--mode', 'glyphs'), ('decode', '-'),
            ('encode', 'a', '--cell-size', '0'), ('encode', 'a', '--mode', 'binary'),
        ):
            self.run_cli(*args, success=False)
        frame = self.run_cli('encode', 'a#b', '--errors', 'ignore', '-f', 'yc')
        self.assertEqual(self.run_cli('decode', '-', data=frame), b'ab')

    def test_optional_png(self) -> None:
        installed = find_spec('PIL') is not None
        png = self.run_cli('encode', 'aei', '-f', 'png', success=installed)
        if installed:
            self.assertTrue(png.startswith(b'\x89PNG'))
