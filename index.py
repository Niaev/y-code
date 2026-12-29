"""Command-line entry point for classical Y Code."""

import argparse
import sys
from pathlib import Path

from utils.alphabet import DIRECTIONS
from utils.handle_binary import bytes_to_glyphs, glyphs_to_bytes
from utils.handle_formats import SOURCES, TARGETS, read_encoded, search_svg_starts, write_encoded
from utils.handle_images import CELL
from utils.handle_text import DEFAULT_SPACE_MODE, DOT_POLICIES, SPACE_MODES, decode_text, encode_text

MESSAGES = ('text', 'binary')
EXTENSIONS = {'.txt': 'text', '.bin': 'binary', **{'.' + name: name for name in TARGETS}}


def arguments() -> argparse.Namespace:
    """Parse commands with the same input and output conventions."""
    parser = argparse.ArgumentParser(description='Write, read and convert classical Y Code.')
    commands = parser.add_subparsers(dest='command', required=True)
    encode = commands.add_parser('encode', help='Turn text or raw bytes into Y Code.')
    decode = commands.add_parser('decode', help='Recover text or raw bytes from Y Code.')
    convert = commands.add_parser('convert', help='Change format while keeping every glyph.')
    web = commands.add_parser('web', help='Launch the local interactive web app.')
    web.add_argument('--setup', action='store_true', help='Prepare the offline runtime without launching the app.')
    web.add_argument('--port', type=int, default=0, help='Local port (default: choose an available port).')
    web.add_argument('--no-browser', action='store_true', help='Print the address without opening a browser.')
    web.add_argument('--view', choices=('write', 'alphabet', 'read'), default='write',
                     help='First view to open (default write).')

    for command in (encode, decode, convert):
        source = command.add_mutually_exclusive_group()
        if command is encode:
            source.add_argument('message', nargs='?', help='Plain text to encode.')
            command.add_argument('--from', dest='source', choices=MESSAGES,
                                 help='Defaults to text. Raw bytes require --from binary.')
            command.add_argument('--errors', choices=('strict', 'ignore'),
                                 help='Unsupported text policy (default strict).')
            command.add_argument('--space-mode', choices=SPACE_MODES,
                                 help=f'Direction of space glyphs (default {DEFAULT_SPACE_MODE}). Use e for east.')
            command.add_argument('--optional-dots', choices=DOT_POLICIES,
                                 help='Junction dots on interchangeable glyphs (default never).')
        else:
            source.add_argument('path', nargs='?', type=Path, help='Encoded input file.')
            command.add_argument('--from', dest='source', choices=SOURCES,
                                 help='Defaults to the input extension, then file contents.')
            command.add_argument('--find-start', action='store_true',
                                 help='Find the unique start of an unmarked Y Code SVG.')
        source.add_argument('-i', '--input', type=Path, help='Read a file or - for standard input.')
        command.add_argument('-o', '--output', type=Path, help='Write a file or - for standard output.')
        if command is decode:
            command.add_argument(
                '--to', dest='target', choices=MESSAGES,
                help='Defaults to the .yc reading, output extension or text; required on mismatch.',
            )
        else:
            command.add_argument('--to', dest='target', choices=TARGETS,
                                 help='Defaults to the output extension or SVG.')
            command.add_argument('--cell-size', type=int,
                                 help=f'Pixels per square in SVG or PNG (default {CELL}).')
            command.add_argument('--remove-circle', action='store_true',
                                 help='Hide the start in SVG or PNG. Keep a copy for decoding.')
    args = parser.parse_args()
    if args.command in ('decode', 'convert') and args.path is not None:
        args.input = args.path
    return args


def _extension(path: Path | None) -> str | None:
    return EXTENSIONS.get(path.suffix.lower()) if path else None


def _read(path: Path | None) -> bytes:
    if path is None or path == Path('-'):
        return sys.stdin.buffer.read()
    return path.read_bytes()


def _choose_space() -> str:
    """Prompt on standard error so output can still be redirected."""
    prompt = f'Space direction ({"/".join(DIRECTIONS)}): '
    while True:
        print(prompt, end='', file=sys.stderr, flush=True)
        reply = sys.stdin.readline()
        if not reply:
            raise ValueError('Input ended while choosing a space direction.')
        direction = reply.strip()
        if direction in DIRECTIONS:
            return direction
        print('[-] Choose one of the listed directions.', file=sys.stderr)


def _encode(args: argparse.Namespace) -> tuple[str, bytes]:
    """Only an explicit request can turn input bytes directly into glyphs."""
    if args.source == 'binary':
        if args.message is not None or args.errors is not None:
            raise ValueError('Use -i or standard input for raw bytes without --errors.')
        if args.space_mode is not None or args.optional_dots is not None:
            raise ValueError('--space-mode and --optional-dots require text input.')
        return 'binary', bytes_to_glyphs(_read(args.input))
    if args.source is None:
        inferred = _extension(args.input)
        if inferred in SOURCES:
            raise ValueError('This looks like Y Code. Use convert or specify --from text or binary.')
        if inferred in ('binary', 'png'):
            raise ValueError('For this file, specify --from binary or --from text.')
    if args.space_mode == 'interactive' and args.message is None and args.input in (None, Path('-')):
        raise ValueError('Give text as an argument or file in interactive mode so stdin can answer prompts.')
    text = args.message if args.message is not None else _read(args.input).decode('utf-8')
    return 'text', encode_text(text, args.errors or 'strict', space_mode=args.space_mode or DEFAULT_SPACE_MODE,
                               optional_dots=args.optional_dots or 'never', choose_space=_choose_space)


def _find_start(data: bytes) -> bytes:
    """Report the search on standard error and return a unique reading."""
    tested, starts, glyphs = search_svg_starts(data)
    valid = len(starts)
    tested_suffix = '' if tested == 1 else 's'
    valid_suffix = '' if valid == 1 else 's'
    stats = (f'{tested} glyph{tested_suffix}, {tested} start{tested_suffix} tested, '
             f'{valid} valid start{valid_suffix}.')
    if not starts:
        raise ValueError(f'No valid start — {stats}')
    if valid > 1:
        positions = ', '.join(map(str, starts))
        raise ValueError(
            f'Ambiguous — {stats}\n'
            f'    Valid starts: {positions}.\n'
            '    The drawing alone cannot identify the intended reading.'
        )
    print(f'[+] Found — {stats}\n    Start: {starts[0]}.', file=sys.stderr)
    return glyphs


def _output(args: argparse.Namespace) -> tuple[bytes, str]:
    """Resolve formats and keep the glyph sequence intact until decoding."""
    target = args.target or _extension(args.output)
    if args.command == 'decode':
        if target and target not in MESSAGES:
            extension = args.output.suffix
            raise ValueError(
                f'The {extension} extension selects an encoded format. '
                'Use convert, or choose --to binary or --to text.'
            )
    else:
        target = target or 'svg'
        if target not in TARGETS:
            raise ValueError('Choose an encoded output format with --to.')
        if target not in ('svg', 'png') and (args.remove_circle or args.cell_size is not None):
            raise ValueError('--remove-circle and --cell-size require SVG or PNG output.')

    if args.command == 'encode':
        mode, values = _encode(args)
    else:
        source = args.source or _extension(args.input)
        if source and source not in SOURCES:
            raise ValueError('Expected glyphs, bits, YC or SVG. PNG is for export only.')
        if args.find_start:
            if source not in (None, 'svg'):
                raise ValueError('--find-start requires an unmarked Y Code SVG.')
            mode, values = None, _find_start(_read(args.input))
        else:
            mode, values = read_encoded(_read(args.input), source)

    if args.command == 'decode':
        if args.target is None and target is not None and mode in MESSAGES and target != mode:
            extension = args.output.suffix
            raise ValueError(
                f'This .yc file records a {mode} reading, while {extension} selects {target}. '
                f'Choose --to {mode} or --to {target}.'
            )
        if target is None and mode == 'glyphs':
            raise ValueError('This .yc file stores exact glyphs. Choose --to text or --to binary.')
        target = target or mode or 'text'
        if target == 'binary':
            return glyphs_to_bytes(values), target
        return decode_text(values).encode('utf-8'), target

    size = CELL if args.cell_size is None else args.cell_size
    return write_encoded(values, target, mode, size, args.remove_circle), target


def main() -> int:
    args = arguments()
    try:
        if args.command == 'web':
            from utils.web_app import launch, prepare_runtime

            if args.setup:
                prepare_runtime()
            else:
                launch(args.port, not args.no_browser, args.view)
            return 0
        output, target = _output(args)
        if args.output is None or args.output == Path('-'):
            sys.stdout.buffer.write(output)
            printable = target in ('text', 'bits', 'glyphs')
            if printable and output and sys.stdout.isatty() and not output.endswith(b'\n'):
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
