# How often does an unmarked drawing have several starts?

A start is valid if the [ordinary reading rules](../SPECIFICATION.md#reading)
visit every occupied cell from that point. Removing only the circle from
a correctly written sheet leaves its original start valid. The question
is how often other starts work too, and what those starts let you read.

## What did we test?

* **5,000 dictionary entries.** Keep ASCII alphabetic entries of 2 to 15
  characters, lowercase and deduplicate them, then sample uniformly from
  the sorted list. Use the default eastward spaces and optional-dot policy.
* **345 passages from Python's built-in help.** Keep distinct prose
  paragraphs that start with a letter, end with sentence punctuation,
  contain no braces and pass strict Y Code encoding. Collapse whitespace.
  Within each help topic, join the qualifying paragraphs and divide them
  into nonoverlapping chunks of the given word count. Keep only full
  chunks. Sample 100 distinct passages each at 10, 30 and 60 words, and
  use all 45 at 120 words. Encode every passage with fixed eastward,
  clockwise and counterclockwise spaces, for 1,035 drawings in all. The
  optional-dot policy is the default in all three cases.

The runner uses seed 17 for each corpus and removes only the start marker
from each generated layout. It checks that the original start and exact
glyph sequence appear in the exhaustive search results for every drawing.

## How many starts worked?

For dictionary entries, **4,657 of 5,000 (93.1%)** had one valid start.
The remaining **343 (6.9%)** had several. One entry had 11 valid starts.

| Valid starts | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 11 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dictionary entries | 4,657 | 215 | 43 | 36 | 23 | 11 | 7 | 5 | 2 | 1 |

The table shows the number of passage drawings with **more than one**
valid start. Each row uses the same passages for all three space modes.

| Length | Passages | East (default) | Clockwise | Counterclockwise |
| --- | ---: | ---: | ---: | ---: |
| 10 words | 100 | 6 (6%) | 6 (6%) | 5 (5%) |
| 30 words | 100 | 3 (3%) | 7 (7%) | 4 (4%) |
| 60 words | 100 | 0 (0%) | 8 (8%) | 4 (4%) |
| 120 words | 45 | 0 (0%) | 4 (8.9%) | 1 (2.2%) |
| All lengths | 345 | 9 (2.6%) | 25 (7.2%) | 14 (4.1%) |

All 145 passages of 60 or 120 words had a unique start with default
spaces. Both rotating modes produced ambiguous drawings at 120 words.
These rates describe dictionary entries and chunks of English technical
prose. The dictionary gives each distinct word equal weight, and chunks
can start or end mid-sentence. Different texts and layout choices can
give different rates.

## Are alternative readings anagrams?

Every valid start reads the same collection of glyphs, including repeated
ones. In all **48** ambiguous passage drawings, at least one start gave
different text, and every reading preserved the counts of characters,
including spaces and punctuation. The order can change within words and
across word boundaries.

Two examples show what the glyph rule permits.

* `pots` and `spot` both produce the exact same unmarked SVG. Both are
  ordinary words, so the drawing gives the reader no way to choose the
  intended one.
* The unmarked drawing of `ó` can also read `o´`. An acute prefix before
  `o` composes with it. At the end of the alternative reading it becomes
  a literal accent. The glyphs match in number and value while the
  decoded character counts change.

This is why [`--find-start`](../USAGE.md#can-i-hide-the-circle) lists all
valid starts and exits with an ambiguity error when several paths work.

## How can I reproduce the counts?

From the repository directory, run the [study script](unmarked_starts.py)
with a UTF-8 dictionary containing one entry per line.

~~~sh
python3 -m studies.unmarked_starts --word-list /usr/share/dict/words
~~~

The recorded run used Python 3.14.2 and `/usr/share/dict/words` from the
Fedora package `words-3.0-62.fc43.noarch`. The word list yielded 404,487
eligible entries. The installed `pydoc_data.topics` supplied 57 topics
after filtering. The JSON output includes histograms, the example readings
and fingerprints for the source data. Match these fingerprints to repeat
the recorded run with the same inputs.

| Source | SHA-256 |
| --- | --- |
| Word list file | `ce374089bf2b4d475aaceae5c59561e2ce22c7375f1be891d02e1d7e2ada9418` |
| Help topics, serialized as sorted JSON | `58e0df92310e96911c9fe169a252adff063e204a65b43bf3afa4edc0189bbabc` |
