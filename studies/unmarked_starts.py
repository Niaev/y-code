"""Reproduce the unmarked start study with an installed English word list."""

import argparse
import json
import sys
from collections import Counter
from collections.abc import Iterator
from hashlib import sha256
from pathlib import Path
from pydoc_data.topics import topics
from random import Random
from re import split

from utils.handle_formats import write_encoded
from utils.handle_images import parse_svg
from utils.handle_matrix import Sheet, find_starts, place_glyphs
from utils.handle_text import decode_text, encode_text

SEED = 17
LENGTHS = (10, 30, 60, 120)
MODES = ('e', 'clockwise', 'counterclockwise')


def word_population(data: bytes) -> list[str]:
    return sorted({
        word.lower() for word in data.decode('utf-8').splitlines()
        if word.isascii() and word.isalpha() and 2 <= len(word) <= 15
    })


def prose_topics() -> list[list[str]]:
    """Keep distinct prose paragraphs that the strict encoder can write."""
    seen = set()
    sources = []
    for _, source in sorted(topics.items()):
        words = []
        for paragraph in split(r'\n\n+', source):
            if not paragraph or not paragraph[0].isalpha():
                continue
            text = ' '.join(paragraph.split())
            if text in seen or '{' in text or '}' in text or not text.endswith(('.', '?', '!', '."')):
                continue
            try:
                encode_text(text)
            except ValueError:
                continue
            seen.add(text)
            words.extend(text.split())
        if words:
            sources.append(words)
    return sources


def passage_samples(sources: list[list[str]]) -> Iterator[tuple[int, int, list[str]]]:
    rng = Random(SEED)
    for length in LENGTHS:
        population = sorted({
            ' '.join(words[start:start + length])
            for words in sources
            for start in range(0, len(words) - length + 1, length)
        })
        yield length, len(population), rng.sample(population, min(len(population), 100))


def measure(messages: list[str], mode: str) -> dict[str, int | dict[int, int]]:
    counts = Counter()
    different_reading = 0
    different_character_counts = 0
    non_rotation = 0
    for message in messages:
        glyphs = encode_text(message, space_mode=mode)
        marked = place_glyphs(glyphs)
        readings = list(find_starts(Sheet(marked.cells, ())))
        if (marked.starts[0], glyphs) not in readings:
            raise AssertionError(f'Lost the original reading of {message!r}.')
        counts[len(readings)] += 1
        if len(readings) > 1:
            alternatives = {decode_text(values) for _, values in readings} - {message}
            different_reading += bool(alternatives)
            different_character_counts += any(Counter(text) != Counter(message) for text in alternatives)
            non_rotation += any(len(text) != len(message) or text not in message * 2 for text in alternatives)
    return {
        'drawings': len(messages),
        'multiple_starts': len(messages) - counts[1],
        'start_histogram': dict(sorted(counts.items())),
        'has_different_reading': different_reading,
        'has_different_character_counts': different_character_counts,
        'has_reading_that_is_not_a_rotation': non_rotation,
    }


def examples() -> dict[str, object]:
    pots, spot, accented = (
        write_encoded(encode_text(text), 'svg', remove_circle=True)
        for text in ('pots', 'spot', 'ó')
    )
    return {
        'pots_and_spot_match_byte_for_byte': pots == spot,
        'pots_readings': [decode_text(values) for _, values in find_starts(parse_svg(pots))],
        'ó_readings': [decode_text(values) for _, values in find_starts(parse_svg(accented))],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--word-list', type=Path, required=True, help='UTF-8 word list, one entry per line.')
    args = parser.parse_args()
    data = args.word_list.read_bytes()
    words = word_population(data)
    if len(words) < 5000:
        parser.error('The word list must contain at least 5,000 distinct eligible words.')
    sources = prose_topics()
    results = {
        'python': sys.version.split()[0],
        'seed': SEED,
        'word_list_sha256': sha256(data).hexdigest(),
        'help_topics_sha256': sha256(json.dumps(topics, sort_keys=True).encode('ascii')).hexdigest(),
        'prose_topics': len(sources),
        'dictionary': {
            'population': len(words),
            **measure(Random(SEED).sample(words, 5000), 'e'),
        },
        'passages': [
            {'words': length, 'population': population, 'space_mode': mode, **measure(sample, mode)}
            for length, population, sample in passage_samples(sources)
            for mode in MODES
        ],
        'examples': examples(),
    }
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
