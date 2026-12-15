# How does Y Code work?

This is the working specification for classical Y Code. You can use it
to write a message by hand or to check an independent implementation.
The [roadmap](ROADMAP.md) lists the decisions still open.

* [Drawing a symbol](#drawing-a-symbol)
* [Alphabet](#alphabet)
* [Forming sentences](#forming-sentences)
* [Accents](#accents)
* [Preparing text](#preparing-text)
* [Choosing a layout](#choosing-a-layout)
* [Binary representation](#binary-representation)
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

## Alphabet

Pick a row by the tips you marked. Pick a column by the direction of
the stem. Columns start at south and go clockwise in steps of 45°.
The ranges on the left are decimal glyph values, increasing left to right.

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
| 56–63 | ABC | ↵ | : | ; | “ | ( | ) | / | @ |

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
| 120–127 | ABC | ↵ | : | ; | “ | [ | ] | / | @ |

### Reading the tables

* **␣** writes a space. **∅** moves silently. Both occupy a cell and
  send you in the direction of the stem. A blank cell has no glyph.
* **↵** writes a newline in the decoded text. The stem still determines
  the next position on paper.
* **◌** marks a prefix in the table. The dotted circle itself never
  appears in the text. The grave accent, circumflex and tilde without
  that circle are literal characters.
* **“** labels the double quote position in the original chart.
  The apostrophe has its own position.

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
punctuation. Treat a supported precomposed letter and its equivalent
letter plus combining mark alike. For example, both forms of `ã` produce
a tilde prefix and `a`, in that order. A literal spacing accent in the
input must survive the trip back to text.

* `strict` reports unsupported input.
* `ignore` drops unsupported input.
* A broader `normalize` policy for substitutions is deferred. Recognizing
  equivalent spellings of accented letters is already part of text handling.

When entering spatial instructions, write `{n}`, `{ne}`, `{e}`, `{se}`,
`{s}`, `{sw}`, `{w}` or `{nw}`. Recognize these escapes before removing
unsupported characters. Each inserts one silent move. For example,
`a{ne}b` reads as `ab`. Braces aren't letters in the alphabet.

## Choosing a layout

**Canonical writing** uses eastward spaces (value 6), the form without
D for each interchangeable pair and no silent movements. Use a dedicated
literal accent when available. Otherwise use the prefix and consumed
space for a literal mark. Preserve the junction dot wherever it changes
meaning.

**Artistic writing** lets the writer choose space directions, insert
silent moves and pick either form of an interchangeable pair. These
choices happen before placement. No extra instructions go to the reader.

The planned controls belong to the extensions.

* Fixed spaces use `n`, `ne`, `e`, `se`, `s`, `sw`, `w` or `nw`.
* `clockwise` starts at east and cycles through e, se, s, sw, w, nw, n, ne.
* `counterclockwise` starts at east and cycles through e, ne, n, nw, w, sw, s, se.
* `interactive` asks the writer for each space.

Advance the rotation once per space glyph, including consecutive spaces.
Silent moves and newlines leave it alone. Start over with each document.
The optional dot policies `never`, `always` and `random` apply only to the
21 interchangeable pairs.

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

The bit layout of a single glyph is settled. The file format for packing
groups, preserving the original length and identifying the mode is open.
Binary representation by itself provides no secrecy.

## Test vectors

These are expected results for future implementations. Values are decimal.
Positions are relative to the circled glyph and listed in reading order.

| Text or instructions | Values | Positions |
| --- | --- | --- |
| `abc` | 8, 9, 10 | (0, 0), (0, 1), (−1, 2) |
| `aei` | 8, 12, 16 | (0, 0), (0, 1), (0, −1) |
| `Hebr` | 79, 12, 9, 25 | (0, 0), (1, 1), (1, 0), (0, 1) |
| `a b` | 8, 6, 9 | (0, 0), (0, 1), (1, 1) |
| `a{ne}b` | 8, 69, 9 | (0, 0), (0, 1), (1, 0) |

In `aei`, skip the first cell on the way back up. In `Hebr`, the
two diagonals cross without a collision. The last two examples differ
by one visible space when decoded.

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
