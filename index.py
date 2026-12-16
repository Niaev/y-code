"""Command-line entry point for classical Y Code."""

import argparse
import sys
from pathlib import Path

from utils.alphabet import glyph_values
from utils.handle_binary import MODES, bytes_to_glyphs, glyphs_to_bytes, pack_file, unpack_file
from utils.handle_images import CELL, parse_svg, render_png, render_svg
from utils.handle_matrix import place_glyphs, read_glyphs
from utils.handle_text import decode_text, encode_text


def arguments() -> argparse.Namespace:
    """Parse a writing, reading or rendering request."""
    parser = argparse.ArgumentParser(description='Write and read classical Y Code.')
    commands = parser.add_subparsers(dest='command', required=True)
    encode = commands.add_parser('encode', help='Write a message as SVG, PNG or a .yc file.')
    source = encode.add_mutually_exclusive_group()
    source.add_argument('message', nargs='?', help='Text or space-separated decimal glyphs.')
    source.add_argument('-i', '--input', type=Path, help='Read a file. Defaults to standard input.')
    encode.add_argument('--mode', choices=MODES, default='text')
    encode.add_argument('--errors', choices=('strict', 'ignore'), default='strict')

    decode = commands.add_parser('decode', help='Read a Y Code SVG or .yc file.')
    decode.add_argument('--mode', choices=MODES, help='Defaults to the file mode or text for SVG.')
    render = commands.add_parser('render', help='Draw an existing .yc file or Y Code SVG.')
    for command in (decode, render):
        command.add_argument('input', type=Path, help='Input path or - for standard input.')
    for command in (encode, render):
        command.add_argument('--cell-size', type=int, default=CELL,
                             help='Pixels per square (default %(default)s).')
        formats = ('svg', 'png', 'yc') if command is encode else ('svg', 'png')
        command.add_argument('-f', '--format', choices=formats,
                             help='Defaults to the output suffix or SVG.')
        command.add_argument('--remove-circle', action='store_true',
                             help='Remove starting point circle.')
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
    if args.mode == 'glyphs':
        return glyph_values(int(token) for token in text.split())
    return encode_text(text, args.errors)


def _drawing(data: bytes) -> tuple[str, bytes]:
    if data.startswith(b'YC'):
        return unpack_file(data)
    if data.startswith(b'\x89PNG'):
        raise ValueError('PNG is for export. Read a Y Code SVG or .yc file.')
    return 'text', read_glyphs(parse_svg(data))


def _decode(data: bytes, mode: str, requested: str | None) -> bytes:
    reading = requested or mode
    if mode == reading == 'binary':
        return data
    values = bytes_to_glyphs(data) if mode == 'binary' else data
    if reading == 'glyphs':
        return ' '.join(map(str, values)).encode('ascii')
    if reading == 'binary':
        return glyphs_to_bytes(values)
    return decode_text(values).encode('utf-8')


def _output(args: argparse.Namespace) -> bytes:
    if args.command == 'encode':
        mode, data = args.mode, _message(args)
    else:
        mode, data = _drawing(_read(args.input))
        if args.command == 'decode':
            return _decode(data, mode, args.mode)

    suffix = args.output.suffix.lower() if args.output else ''
    output_format = args.format or {'.yc': 'yc', '.png': 'png'}.get(suffix, 'svg')
    if output_format == 'yc':
        if args.command == 'render':
            raise ValueError('Choose an SVG or PNG destination for render.')
        return pack_file(data, mode)
    values = bytes_to_glyphs(data) if mode == 'binary' else data
    render = render_png if output_format == 'png' else render_svg
    return render(place_glyphs(values), args.cell_size, args.remove_circle)


def main() -> int:
    args = arguments()
    try:
        if args.output is None or args.output == Path('-'):
            sys.stdout.buffer.write(_output(args))
        else:
            if (args.input and args.input != Path('-') and args.output.exists()
                    and args.output.samefile(args.input)):
                raise ValueError('Choose a different output path to keep the original.')
            args.output.write_bytes(_output(args))
            print(f'[+] Wrote {args.output}', file=sys.stderr)
    except (OSError, ValueError, MemoryError) as error:
        print(f'[-] {str(error) or "Insufficient memory."}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
