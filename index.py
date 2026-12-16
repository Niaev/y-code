"""Command-line entry point for classical Y Code."""

import argparse
import sys
from pathlib import Path

from utils.alphabet import glyph_values
from utils.handle_binary import (
    MODES, bytes_to_glyphs, format_bits, glyphs_to_bytes, pack_file, parse_bits, unpack_file,
)
from utils.handle_images import CELL, parse_svg, render_png, render_svg
from utils.handle_matrix import place_glyphs, read_glyphs
from utils.handle_text import decode_text, encode_text

READINGS = (*MODES, 'bits')
MODE_HELP = 'text, decimal glyphs, written bits (seven per glyph) or binary (raw bytes)'


def arguments() -> argparse.Namespace:
    """Parse a writing, reading or rendering request."""
    parser = argparse.ArgumentParser(description='Write and read classical Y Code.')
    commands = parser.add_subparsers(dest='command', required=True)
    encode = commands.add_parser('encode', help='Turn a message into SVG, PNG, written bits or a .yc file.')
    source = encode.add_mutually_exclusive_group()
    source.add_argument('message', nargs='?', help='Text, decimal glyphs or written bits.')
    source.add_argument('-i', '--input', type=Path, help='Read a file. Defaults to standard input.')
    encode.add_argument('--mode', choices=READINGS, default='text',
                        help=f'Interpret input as {MODE_HELP}. Defaults to text.')
    encode.add_argument('--errors', choices=('strict', 'ignore'), default='strict')

    decode = commands.add_parser('decode', help='Read a Y Code SVG, written bits or a .yc file.')
    decode.add_argument('--mode', choices=READINGS,
                        help=f'Return {MODE_HELP}. Defaults to the .yc mode or text.')
    render = commands.add_parser(
        'render', help='Redraw existing glyphs at another size or in another image format.',
        description='Draw a .yc file, written bits or a Y Code SVG without changing any glyphs.',
    )
    for command in (decode, render):
        command.add_argument('input', type=Path, help='Input path or - for standard input.')
    for command in (encode, render):
        command.add_argument('--cell-size', type=int, default=CELL,
                             help='Pixels per square (default %(default)s).')
        formats = ('svg', 'png', 'yc', 'bits') if command is encode else ('svg', 'png')
        command.add_argument('-f', '--format', choices=formats,
                             help='Defaults to the output suffix or SVG.')
        command.add_argument('--remove-circle', action='store_true',
                             help='Hide the start in SVG or PNG. Keep a marked copy for decoding.')
    for command in (encode, decode, render):
        command.add_argument('-o', '--output', type=Path,
                             help='Output path. Defaults to standard output.')
    return parser.parse_args()


def _read(path: Path | None) -> bytes:
    if path is None or path == Path('-'):
        return sys.stdin.buffer.read()
    return path.read_bytes()


def _message(args: argparse.Namespace) -> bytes:
    """Return unframed bytes in binary mode and exact glyphs otherwise."""
    if args.mode == 'binary':
        if args.message is not None:
            raise ValueError('Use -i or standard input for binary data.')
        return _read(args.input)
    text = args.message if args.message is not None else _read(args.input).decode('utf-8')
    if args.mode == 'bits':
        return parse_bits(text)
    if args.mode == 'glyphs':
        return glyph_values(int(token) for token in text.split())
    return encode_text(text, args.errors)


def _drawing(data: bytes) -> tuple[str, bytes]:
    if data.startswith(b'YC'):
        return unpack_file(data)
    if data.startswith(b'\x89PNG'):
        raise ValueError('PNG is for export. Read a Y Code SVG or .yc file.')
    if not data.strip() or data.lstrip().startswith((b'0', b'1')):
        return 'text', parse_bits(data.decode('ascii'))
    return 'text', read_glyphs(parse_svg(data))


def _decode(data: bytes, mode: str, reading: str) -> bytes:
    if mode == reading == 'binary':
        return data
    values = bytes_to_glyphs(data) if mode == 'binary' else data
    if reading == 'bits':
        return format_bits(values).encode('ascii')
    if reading == 'glyphs':
        return ' '.join(map(str, values)).encode('ascii')
    if reading == 'binary':
        return glyphs_to_bytes(values)
    return decode_text(values).encode('utf-8')


def _output(args: argparse.Namespace) -> tuple[bytes, bool]:
    """Return output bytes and whether they are intended for terminal display."""
    if args.command == 'encode':
        mode, data = args.mode, _message(args)
    else:
        mode, data = _drawing(_read(args.input))
        if args.command == 'decode':
            reading = args.mode or mode
            return _decode(data, mode, reading), reading != 'binary'

    suffix = args.output.suffix.lower() if args.output else ''
    output_format = args.format or suffix.removeprefix('.')
    if output_format not in ('png', 'bits', 'yc'):
        output_format = 'svg'
    if output_format in ('yc', 'bits'):
        if args.command == 'render' or args.remove_circle:
            raise ValueError('Rendering and --remove-circle require SVG or PNG output.')
    if output_format == 'yc':
        return pack_file(data, 'glyphs' if mode == 'bits' else mode), False
    values = bytes_to_glyphs(data) if mode == 'binary' else data
    if output_format == 'bits':
        return format_bits(values).encode('ascii'), True
    render = render_png if output_format == 'png' else render_svg
    return render(place_glyphs(values), args.cell_size, args.remove_circle), False


def main() -> int:
    args = arguments()
    try:
        output, printable = _output(args)
        if args.output is None or args.output == Path('-'):
            sys.stdout.buffer.write(output)
            if printable and sys.stdout.isatty() and not output.endswith(b'\n'):
                sys.stdout.buffer.write(b'\n')
        else:
            if (args.input and args.input != Path('-') and args.output.exists()
                    and args.output.samefile(args.input)):
                raise ValueError('Choose a different output path to keep the original.')
            args.output.write_bytes(output)
            print(f'[+] Wrote {args.output}', file=sys.stderr)
    except (OSError, ValueError, MemoryError) as error:
        print(f'[-] {str(error) or "Insufficient memory."}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
