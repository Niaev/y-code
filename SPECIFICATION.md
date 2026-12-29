# How does Y Code work?

This is the working specification for classical Y Code. You can use it
to write a message by hand or to check an independent implementation.
The [roadmap](ROADMAP.md) tracks what remains to be tested and built.

* [Drawing a symbol](#drawing-a-symbol)
  * [How small can you write?](#how-small-can-you-write)
* [Alphabet](#alphabet)
* [Forming sentences](#forming-sentences)
* [Accents](#accents)
* [Preparing text](#preparing-text)
* [Choosing a layout](#choosing-a-layout)
* [Binary representation](#binary-representation)
  * [One drawing, three readings](#one-drawing-three-readings)
  * [File framing](#file-framing)
    * [What goes in a .yc file?](#what-goes-in-a-yc-file)
    * [How do I pack the glyphs?](#how-do-i-pack-the-glyphs)
    * [How do I check a file?](#how-do-i-check-a-file)
    * [Complete file examples](#complete-file-examples)
  * [Reading binary data on paper](#reading-binary-data-on-paper)
* [Test vectors](#test-vectors)

## Drawing a symbol

Use one square per symbol. Draw a Y with the two branches about 90°
apart and a slightly longer stem. The letters below mark the four
places where you can put a dot. You don't write those letters.

~~~text
      A       B
       ╲     ╱
        ╲   ╱
         ╲ ╱
          D
          │
          │
          │
          C
~~~

* **A** is the left tip and **B** is the right tip of the upright Y.
* **C** is the end of the stem. Follow it to get to the next symbol.
* **D** is the junction of all three lines.

Rotate the whole symbol, dots and all. Left and right refer to the
upright Y even after you've turned the paper. Make the dots heavy enough
to distinguish a marked junction from three lines meeting there.

Circle the first symbol, leaving enough room to see all its dots. The
circle marks the start of the message and takes no space in the alphabet.

### How small can you write?

Try **7 mm squares** for handwriting. If you use a broad pen, try the
10 mm grid. Here's what one reader found with the
[handwriting sheet](imgs/handwriting.svg), using the sizes printed on it.

| Medium | Smallest clear size tested | Observations |
| --- | --- | --- |
| Printed symbols | 5 mm | The stem was still easy to identify. |
| Pen | 7 mm | At 5 mm an unmarked junction could look like a dot. With a broad pen, even 7 mm could be hard to read. |
| Sharp pencil | 5 mm | 7 mm was more comfortable. |

At 5 mm, even when the dots were clear, the direction of a handwritten
stem could be easy to misread. If you're unsure, try copying `a` and `A`
next to each other to check the junction, then `a` and `e` to check the stem.

The reader could easily spot the starting circle and still needed to
consult the alphabet to read the messages.

The 50 mm line measured 45 mm on that printout. That's 90% of the intended
width. If the page scaled evenly, the 5, 7 and 10 mm squares measured
about 4.5, 6.3 and 9 mm respectively. Use the printed labels to compare
rows and a ruler to compare different printouts.

## Alphabet

Pick a row by the tips you marked. Pick a column by the direction of
the stem. Columns start at south and go clockwise in steps of 45°.
The ranges on the left are decimal glyph values, increasing left to right.

![All 128 glyphs paired by their junction dot, with the same rows and columns as the tables below](imgs/alphabet.svg)

The chart uses blue to point out the junction forms. You only need one
color of ink. On the [alphabet practice sheet](imgs/alphabet-practice.svg),
each junction form sits below its base form. Copy each symbol twice,
then try writing a message on the [blank 10 mm grid](imgs/writing-grid.svg).

To compare sizes, try the [handwriting test](imgs/handwriting.svg).
Print at actual size on A4 and check the 50 mm line. The three cell
sizes are trial sizes. None is a required minimum.

### Without a junction dot

| Values | Tips | ↓ s | ↙ sw | ← w | ↖ nw | ↑ n | ↗ ne | → e | ↘ se |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0–7 | None | ␣ | ␣ | ␣ | ␣ | ␣ | ␣ | ␣ | ␣ |
| 8–15 | A | a | b | c | d | e | f | g | h |
| 16–23 | B | i | j | k | l | m | n | o | p |
| 24–31 | AB | q | r | s | t | u | v | w | x |
| 32–39 | C | y | z | . | , | ? | ! | - | ' |
| 40–47 | AC | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 48–55 | BC | 8 | 9 | ◌́ | ◌̀ | ◌̂ | ◌̃ | ◌̈ | ◌̧ |
| 56–63 | ABC | ↵ | : | ; | <code>"</code> | ( | ) | / | @ |

### With a junction dot

| Values | Tips | ↓ s | ↙ sw | ← w | ↖ nw | ↑ n | ↗ ne | → e | ↘ se |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 64–71 | None | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ |
| 72–79 | A | A | B | C | D | E | F | G | H |
| 80–87 | B | I | J | K | L | M | N | O | P |
| 88–95 | AB | Q | R | S | T | U | V | W | X |
| 96–103 | C | Y | Z | … | , | ¿ | ¡ | — | ' |
| 104–111 | AC | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 112–119 | BC | 8 | 9 | ◌́ | <code>&#96;</code> | <code>^</code> | <code>~</code> | ◌̈ | ◌̧ |
| 120–127 | ABC | ↵ | : | ; | <code>"</code> | [ | ] | / | @ |

### Reading the tables

* **␣** writes a space. **∅** moves silently. Both occupy a cell and
  send you in the direction of the stem. A blank cell has no glyph.
* **↵** writes a newline in the decoded text. The stem still determines
  the next position on paper.
* **◌** marks a prefix in the table. The dotted circle itself never
  appears in the text. The grave accent, circumflex and tilde without
  that circle are literal characters.
* Use the same straight double quote (`"`) to open and close a quotation.
  The straight apostrophe (`'`) has its own position.

Compare the two tables one cell at a time. Adding D capitalizes 26
letters, turns 8 spaces into silent moves, makes 3 accent marks literal
and changes 6 punctuation marks. In the remaining **21 pairs**, either
drawing has exactly the same meaning and direction.

Those 21 pairs are the ten digits, the acute, diaeresis and cedilla
prefixes, the comma, apostrophe, newline, colon, semicolon, double quote,
slash and at sign.

## Forming sentences

Use integer coordinates. Start at `(0, 0)`. Moving right increases x
and moving down increases y. Negative coordinates are fine.

| Rotation | Direction | Step (x, y) |
| --- | --- | --- |
| 0 | s ↓ | (0, 1) |
| 1 | sw ↙ | (−1, 1) |
| 2 | w ← | (−1, 0) |
| 3 | nw ↖ | (−1, −1) |
| 4 | n ↑ | (0, −1) |
| 5 | ne ↗ | (1, −1) |
| 6 | e → | (1, 0) |
| 7 | se ↘ | (1, 1) |

### Writing

1. Place the first glyph and circle it.
2. Move one step along its stem.
3. While the cell is occupied, keep taking the same step. Ignore the
   stems of the glyphs you pass over.
4. Put the next glyph in the first free cell. Repeat from that glyph
   until you've written the message.

Only landing on an occupied cell counts as a collision. Two diagonal
steps can cross halfway between cells. Nothing happens there.

### Reading

1. Start at the circled glyph. Record its value and mark its cell as read.
2. Move one step along its stem. Skip previously read cells in the
   same direction.
3. At the first cell you haven't read, stop if it's blank. Otherwise
   read that glyph and repeat step 2.
4. Finish any pending accent. If glyphs remain unread, report a
   malformed sheet. Don't jump over a gap to find another sentence.

A nonempty sheet needs exactly one start. A reader can recover the order
without knowing how the writer chose the spaces. The entire layout can
be shifted to fit a page without changing that order.

![Reading aei, Hebr and a silent northeast move, in numbered order](imgs/reading.svg)

The dashed arrow passes over a cell you've already read. Your actual
step stays in the same column. See the [coordinates](#test-vectors)
for all three examples.

### Finding an unmarked start

On a drawing with no start circle, try every occupied cell as the
start. Apply the same movement rules from each candidate with a fresh
set of read cells. Keep a candidate if its path reads every glyph.
A drawing can have zero, one or several valid starts. An empty drawing
has no candidate cells. This search is a separate operation from
reading a circled drawing.

Remove the circle from the `aei` example. Starting at the top reads
`iae`. Starting in the middle reads `aei` by skipping the middle glyph
on the last move north. Both are complete readings. Starting at the
bottom leaves the top glyph unread.

## Accents

Write an accent **before** the letter, much like typing on a keyboard.
Each prefix gets its own cell and movement. These are all supported
combinations, with the same rule for uppercase letters.

| Prefix | a | e | i | o | u | c | n |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Acute ◌́ | á | é | í | ó | ú | — | — |
| Grave ◌̀ | à | è | ì | ò | ù | — | — |
| Circumflex ◌̂ | â | ê | î | ô | û | — | — |
| Tilde ◌̃ | ã | ẽ | ĩ | õ | ũ | — | ñ |
| Diaeresis ◌̈ | ä | ë | ï | ö | ü | — | — |
| Cedilla ◌̧ | — | — | — | — | — | ç | — |

An accent stays pending until one of the following things happens.

| Next event | What to do |
| --- | --- |
| Silent move | Move and keep the accent pending. |
| Compatible letter | Write the combined letter and clear the accent. |
| Another prefix | Write the old accent literally and keep the new one pending. |
| Space | Write the accent literally and consume that space. |
| Any other text character | Write the literal accent followed by that character. Clear the accent. |
| End of message | Write the literal accent. |

For the fallback, use the spacing forms ´, <code>&#96;</code>, ^, ~, ¨ and ¸
in table order. Dotted literal marks at values 115, 116 and 117 emit
their own character immediately. They don't set a pending accent.

For instance, an acute prefix followed by `1` gives `´1`. Two acute
prefixes followed by `a` give `´á`. To write the two characters `´a`,
use an acute prefix, a space and an `a`. To keep an actual space after
that literal accent, write a second space.

## Preparing text

Preserve case, repeated spaces, line breaks, digits and supported
punctuation. Treat a precomposed letter and its equivalent letter plus
combining marks alike. For example, both forms of `ã` produce a tilde
prefix and `a`, in that order. A literal spacing accent in the input
must survive the trip back to text.

* `strict` reports unsupported input.
* `ignore` drops unsupported input.
* A broader `normalize` policy for substitutions is deferred. Recognizing
  equivalent spellings of accented letters is already part of text handling.

When entering spatial instructions, write `{n}`, `{ne}`, `{e}`, `{se}`,
`{s}`, `{sw}`, `{w}` or `{nw}`. Recognize these escapes before removing
unsupported characters. Each inserts one silent move. For example,
`a{ne}b` reads as `ab`. Braces aren't letters in the alphabet.

### Text input conventions

* Use `strict` by default. Report the first unsupported character and
  its location. Under `ignore`, drop unsupported characters while
  keeping supported punctuation and whitespace.
* Treat a non-control, non-whitespace character and any immediately
  following Unicode combining marks as one character before applying
  the text policy. Both spellings of an unsupported accented letter,
  such as precomposed `ć` and `c` plus U+0301, fail in `strict` and
  drop the whole letter in `ignore` without falling back to the base
  letter. Stray combining marks after whitespace, line breaks or
  movement escapes are unsupported on their own.
* Read CRLF as one LF, then turn each remaining CR into LF. Preserve
  leading, trailing and repeated line breaks. A tab is unsupported.
* Use straight double and single quotes (U+0022 and U+0027). The double
  quote at 59 or 123 works at both ends of a quotation. Curly quotes
  follow the unsupported character policy until an optional substitution
  policy exists.
* Parse each brace expression as a complete movement before applying the
  text policy. Only the eight lowercase spellings above are valid.
  Reject unknown, empty, nested or unclosed escapes and unmatched closing
  braces under either policy. Report the location of the offending brace.
  Otherwise a typo like `{north}` might write five letters into a message.
* An empty message produces zero glyphs and no start circle. A sheet
  with no occupied cells and no circle reads as empty text. A circle
  without a glyph is invalid. A silent move still needs a start circle
  when it's first, even if there's nothing to print as text.

| Input | Expected result |
| --- | --- |
| `"a"` | Values 59, 8, 59 |
| `a` then CRLF then CR then `b` | Values 8, 56, 56, 9 |
| `a#b` | Error in `strict`, values 8, 9 in `ignore` |
| `ć` or `c` then U+0301 | Error in `strict`, zero glyphs in `ignore` |
| `{NE}`, `{north}`, `{}`, `{s` or `a}` | Syntax error under either policy |
| Empty input | Zero glyphs |
| `{s}` | One glyph, value 64, and empty decoded text |

## Choosing a layout

**Canonical writing** uses `toward-start` spaces, the form without
D for each interchangeable pair and no silent movements. Use a dedicated
literal accent when available. Otherwise use the prefix and consumed
space for a literal mark. Preserve the junction dot wherever it changes
meaning.

**Artistic writing** lets the writer choose space directions, insert
silent moves and pick either form of an interchangeable pair. These
choices are recorded in the glyphs. No extra instructions go to the reader.

When choosing directions for spaces, use one of these twelve modes.

* `toward-start` is the default. At each space glyph, choose the stem
  with the smallest angle from the line pointing from that cell to the
  starting circle. If the space is the first glyph, point east. After
  choosing the direction, follow the usual placement rule and skip
  occupied cells along that stem. The next free cell can lie beyond the
  starting circle.
* Fixed spaces use `n`, `ne`, `e`, `se`, `s`, `sw`, `w` or `nw`. Use
  `e` to make every space point east.
* `clockwise` starts at east and cycles through e, se, s, sw, w, nw, n, ne.
* `counterclockwise` starts at east and cycles through e, ne, n, nw, w, sw, s, se.
* `interactive` asks the writer for each space.

Apply the chosen mode to every space glyph, including consecutive spaces
and a space consumed by a literal accent. In the rotating modes, advance
the rotation once per space glyph. Silent moves and newlines leave the
rotation alone. Start over with each document. For `a  b`, `clockwise`
writes values `8 6 7 9`, and `counterclockwise` writes `8 6 5 9`.

Encoding the same text with `toward-start` and `e` can produce different
glyph values, packed bytes and drawings. Readers follow the stems
already recorded in a sheet or `.yc` file.

The optional dot policies `never`, `always` and `random` apply only to
the [21 interchangeable pairs](#reading-the-tables). `never` selects the
form without D, `always` selects the form with D, and `random` chooses
independently between the two with equal probability for each eligible
glyph. For example, `A 0,á` with `toward-start` gives `72 4 40 35 50 8`
under `never` and `72 4 104 99 114 8` under `always`. Both read `A 0,á`.

## Binary representation

Read the seven bits from left to right, most significant first.

~~~text
    D   C   B   A   R   R   R
   64  32  16   8   4   2   1
~~~

The last three bits give the rotation. Add the weights of the marked
dots to that rotation. For example, `a` is 8, `e` is 12 and `E` is 76.
Adding 64 to a base value sets D. All values from 0 through 127 are valid.

Keep these two uses separate.

* **Glyph serialization** preserves the exact sequence in reading order,
  including silent movements and optional dots. The first value is the
  starting glyph. Applying the placement rules recovers the layout.
* **Arbitrary binary data** uses each seven-bit group as a glyph value.
  Recover the groups directly from the glyphs. Text decoding would lose
  distinctions such as 40 and 104, which both read as `0`.

### One drawing, three readings

Suppose you find a circled 40 with a 64 below it. Follow the stems and
you'll recover the same two values every time. What should you keep?

| Goal | Result | Why |
| --- | --- | --- |
| Read the text | `0` | 40 is the digit zero. The silent move at 64 emits no text. |
| Copy the drawing | 40, 64 | Both glyphs matter, even the silent one. |
| Recover the original byte | `51` in hex | Join `0101000` and `1000000`. Take the byte `01010001` and check the six padding zeros. |

That byte happens to be the ASCII letter `Q`. If you only kept the
decoded text `0`, you could no longer recover it.

### File framing

#### What goes in a .yc file?

A `.yc` file stores one sequence of glyphs in reading order. Its
12-byte header gives the glyph count and tells the reader how to
interpret the packed glyphs that follow.

The first glyph is the start. Apply the [placement rules](#forming-sentences)
to reconstruct the drawing, including silent movements, space directions
and optional dots. The header never appears on the path. The file stores
no coordinates, cell size, circle visibility, original filename or MIME type.

| Byte offset | Bytes | Field | Value |
| --- | ---: | --- | --- |
| 0 | 2 | Signature | ASCII `YC`, hex `59 43` |
| 2 | 1 | Version | Hex `02` |
| 3 | 1 | Mode | One of the values below |
| 4 | 8 | Glyph count | Unsigned 64-bit integer, most significant byte first |
| 12 | Variable | Payload | Packed seven-bit glyphs in reading order |

The count **n** includes every glyph, even zero, prefixes and silent moves.
Only the reading changes with the mode.

| Mode (hex) | Meaning | How to interpret the glyphs |
| --- | --- | --- |
| `00` | Text | Follow the [text rules](#accents) to recover the message. |
| `01` | Exact glyphs | Keep the values. The writer supplied no text or binary interpretation. |
| `02` | Binary | Recover original bytes using the [binary reading rules](#reading-binary-data-on-paper). |

For the [drawing of 40 and 64](#one-drawing-three-readings), all three modes
have count 2 and payload `51 00`. Mode `00` reads as the digit `0`. Mode
`01` keeps the pair. Mode `02` reads as one byte, hex `51`.

#### How do I pack the glyphs?

1. For text, write the [canonical sequence](#choosing-a-layout) with any
   requested silent moves. For exact glyphs, keep the given sequence.
   For binary, split the original bytes into groups of seven bits, most
   significant bit first. Fill the last group on the right with zeros.
2. Record the resulting glyph count **n** in the header.
3. Concatenate the seven bits of each glyph, most significant bit first.
   Cut the stream into eight-bit bytes. Fill the last byte on the right
   with zeros. The payload occupies `ceil(7 × n / 8)` bytes in every mode.

For example, a binary file containing just the byte `51` in hex needs
two kinds of padding. Six zeros finish the second glyph. Two more
finish the second payload byte.

~~~text
Original byte      01010001
Glyphs             0101000 1000000     40, 64
Packed payload     01010001 00000000   51 00
~~~

For **b** original bytes, **n** is `ceil(8 × b / 7)`. The packed payload
has the same length as the input when **b** is a multiple of seven.
Otherwise it has one extra zero byte. Always use the count to recover
the glyphs. Trimming zeros would lose real data.

#### How do I check a file?

1. Require the entire header, the signature, the version shown above and a known mode.
2. Compare the remaining length with `(7 × n + 7) // 8` before allocating
   space for the glyphs. Compute this without integer overflow. Reject
   truncation and extra bytes. A count of zero means a header alone.
3. Read exactly **n** seven-bit values. Check that the remaining zero
   to seven low bits of the payload are all zero. Seven spare bits can
   look like an extra glyph of value zero.
4. In binary mode, also check `(7 × n) mod 8`. Seven leftover bits mean
   an impossible glyph count. Otherwise the leftover bits of the last
   glyph must be zero. The original length is `floor(7 × n / 8)` bytes.

For example, with mode `02` and count 2, reject payload `51 01` for
nonzero byte padding and `51 04` for nonzero glyph padding. These
checks cannot detect every change. The format includes no checksum,
authentication or encryption.

#### Complete file examples

Every line below is one complete file in hexadecimal. Spaces separate
fields for readability. The last column describes the input.

~~~text
YC    Ver Mode  Glyph count              Payload
59 43 02  00    00 00 00 00 00 00 00 00                   empty text
59 43 02  00    00 00 00 00 00 00 00 03  10 24 50         text abc
59 43 02  01    00 00 00 00 00 00 00 02  00 00            glyphs 0, 0
59 43 02  01    00 00 00 00 00 00 00 02  51 A0            glyphs 40, 104
59 43 02  02    00 00 00 00 00 00 00 02  51 00            byte 51
59 43 02  02    00 00 00 00 00 00 00 03  A5 00 00         bytes A5 00
59 43 02  02    00 00 00 00 00 00 00 04  61 62 63 00      bytes 61 62 63
~~~

See the [CLI examples](USAGE.md#how-do-i-keep-a-copy) and the
[executable test vectors](tests/test_binary.py).

### Reading binary data on paper

Every nonempty sheet uses one start circle, including binary sheets.
Read a bare drawing as text unless the reader explicitly selects binary mode.
A reader can always request the exact glyph sequence. For arbitrary
bytes, the writer must tell the reader to choose binary mode. The
drawing alone can't tell these interpretations apart.

To put mode 02 on paper, split the original bytes into seven-bit groups
from the most significant end. Pad only the last group with zeros on
the right. Draw those values directly, with no text substitutions.

For example, two bytes `A5 00` give three glyphs.

~~~text
Bytes       10100101 00000000
Groups      1010010 1000000 00
Padded      1010010 1000000 0000000
Values         82      64       0
~~~

To recover the bytes from **m** glyphs, take `floor(7 × m / 8)` complete
bytes. The writer added at most six bits, so a seventh leftover bit
means an impossible length. Reject that case or any nonzero leftover
bits. For a `.yc` file, **m** is the glyph count from the header.
Never trim whole zeros. Here the last glyph is a space in text mode and
part of the last byte in binary mode.

| Binary sheet, decimal glyphs | Result in hex |
| --- | --- |
| Empty sheet | Empty byte sequence |
| 0, 0 | 00 |
| 127, 64 | FF |
| 82, 64, 0 | A5 00 |
| 0, 64, 64, 48, 32, 20, 12, 7 | 01 02 03 04 05 06 07 |
| 0 | Invalid length |
| 127, 65 | Invalid padding |

## Test vectors

Use these examples to check any implementation. Values are decimal.
Positions are relative to the circled glyph and listed in reading order.

| Text or instructions | Values | Positions |
| --- | --- | --- |
| `abc` | 8, 9, 10 | (0, 0), (0, 1), (−1, 2) |
| `aei` | 8, 12, 16 | (0, 0), (0, 1), (0, −1) |
| `Hebr` | 79, 12, 9, 25 | (0, 0), (1, 1), (1, 0), (0, 1) |
| `a b` | 8, 4, 9 | (0, 0), (0, 1), (0, −1) |
| `a b` with fixed eastward spaces | 8, 6, 9 | (0, 0), (0, 1), (1, 1) |
| Two leading spaces, then `b` | 6, 2, 9 | (0, 0), (1, 0), (−1, 0) |
| `¨a` | 54, 2, 8 | (0, 0), (1, 0), (−1, 0) |
| `a{ne}b` | 8, 69, 9 | (0, 0), (0, 1), (1, 0) |

In `aei`, skip the first cell on the way back up. In `Hebr`, the
two diagonals cross without a collision. In the canonical `a b`, the
space points north and skips the circled `a` on the way to `b`.

| Values in reading order | Expected text | What to check |
| --- | --- | --- |
| 0 | One space | A southward space occupies a cell. |
| 64 | Empty text | One silent glyph still occupies a cell. |
| 8, 55, 10, 53, 8, 22 | `ação` | Cedilla and tilde. |
| 100, 88, 28, 50, 12, 36 | `¿Qué?` | Inverted question mark, capital Q and acute. |
| 50, 69, 8 | `á` | A silent move leaves the prefix pending. |
| 50, 41 | `´1` | Incompatible character. |
| 50, 50, 8 | `´á` | Consecutive prefixes. |
| 50, 6, 8 | `´a` | Space consumed by the prefix. |
| 50 | `´` | Pending accent at the end. |
| 117, 8 | `~a` | Literal tilde. |
| 40, 104 | `00` | Free variation preserves the digit. |
