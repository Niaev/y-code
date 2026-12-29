"""Join the browser controls to the ordinary Y Code transformations."""

import json
from random import Random

from utils.alphabet import ALPHABET, A, B, C, D, DIRECTIONS, OPTIONAL_DOT_VALUES, PREFIXES, ROTATION
from utils.handle_images import CELL, DOTS, RING, _symbol, parse_svg, render_svg
from utils.handle_matrix import Sheet, find_starts, place_glyphs, trace_glyphs
from utils.handle_text import DEFAULT_SPACE_MODE, decode_text, encode_text

MAX_GLYPHS = 1500


def _sheet_data(sheet: Sheet) -> dict:
    if len(sheet.cells) > MAX_GLYPHS:
        raise ValueError(f'The interactive grid supports up to {MAX_GLYPHS} glyphs.')
    return {'cells': [[x, y, value] for (x, y), value in sheet.cells.items()],
            'starts': sheet.starts}


def _sheet(data: dict) -> Sheet:
    return Sheet({(x, y): value for x, y, value in data['cells']},
                 tuple(tuple(point) for point in data['starts']))


def _alphabet() -> dict:
    return {
        'characters': ALPHABET, 'directions': DIRECTIONS, 'prefixes': PREFIXES,
        'default_space_mode': DEFAULT_SPACE_MODE,
        'optional': sorted(OPTIONAL_DOT_VALUES), 'junction': D, 'rotation': ROTATION,
        'tip_bits': (A, B, C), 'dots': DOTS, 'cell': CELL, 'ring': RING,
        'symbols': [_symbol(value) for value in range(len(ALPHABET))],
    }


def _write(data: dict) -> dict:
    # Random dot choices are seeded by the editor so redrawing the same
    # text for another control does not change the sheet.
    chosen = iter(data.get('spaces', ()))

    def choose_space() -> str:
        return next(chosen, 'e')

    glyphs = encode_text(data['text'], space_mode=data.get('mode', DEFAULT_SPACE_MODE), optional_dots=data['dots'],
                         choose_space=choose_space, rng=Random(data['seed']))
    result = {'sheet': _sheet_data(place_glyphs(glyphs)),
              'spaces': sum(value < len(DIRECTIONS) for value in glyphs)}
    if (prefix := data.get('prefix')) is not None:
        try:
            # The landing index depends only on the number of glyphs.
            result['landing'] = len(encode_text(prefix, space_mode='e')) - 1
        except ValueError:
            # The cursor can sit inside a silent movement escape.
            pass
    return result


def _read_svg(svg: str) -> dict:
    sheet = parse_svg(svg.encode('utf-8'))
    if sheet.cells:
        xs, ys = zip(*sheet.cells)
        left, top = min(xs), min(ys)
        if max(xs) - left >= MAX_GLYPHS or max(ys) - top >= MAX_GLYPHS:
            raise ValueError('This SVG spans more cells than the interactive grid can display.')
        sheet = Sheet({(x - left, y - top): value for (x, y), value in sheet.cells.items()},
                      tuple((x - left, y - top) for x, y in sheet.starts))
    data = _sheet_data(sheet)
    starts = [] if sheet.starts else [point for point, _ in find_starts(sheet)]
    return {'sheet': data, 'candidates': starts}


def _trace(data: dict) -> dict:
    sheet = _sheet(data)
    visits, end = trace_glyphs(sheet)
    return {'steps': [[*point, value] for point, value in visits], 'end': end,
            'text': decode_text(value for _, value in visits),
            'unread': len(sheet.cells) - len(visits)}


def dispatch(request: str) -> str:
    """Receive one JSON request and return a JSON result or a readable error."""
    data = json.loads(request)
    try:
        match data['action']:
            case 'alphabet':
                result = _alphabet()
            case 'write':
                result = _write(data)
            case 'open':
                result = _read_svg(data['svg'])
            case 'trace':
                result = _trace(data['sheet'])
            case 'text':
                result = decode_text(data['values'], finish=data['finish'])
            case 'svg':
                result = render_svg(_sheet(data['sheet']),
                                    remove_circle=data.get('remove_circle', False)).decode('ascii')
            case _:
                raise ValueError('Unknown web action.')
    except ValueError as error:
        return json.dumps({'error': str(error)})
    return json.dumps({'result': result})
