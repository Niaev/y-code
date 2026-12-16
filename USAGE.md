# How do I use Y Code?

* [What do I need?](#what-do-i-need)
* [Which command and mode do I need?](#which-command-and-mode-do-i-need)
* [How do I write a message?](#how-do-i-write-a-message)
* [How do I write the bits?](#how-do-i-write-the-bits)
* [Can I hide the circle?](#can-i-hide-the-circle)
* [How do I keep a copy?](#how-do-i-keep-a-copy)
* [What if my message is a file?](#what-if-my-message-is-a-file)
* [Which functions can I import?](#which-functions-can-i-import)
* [How do I run the tests?](#how-do-i-run-the-tests)

## What do I need?

Use Python 3.10 or newer. Run the commands from the repository directory.
The standard library handles text, glyphs, binary data and SVG. For PNG
export, install Pillow in a virtual environment.

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r reqs.txt
~~~

Run `python3 index.py --help` to see the commands. Each command has
its own help, e.g. `python3 index.py encode --help`.

## Which command and mode do I need?

| Command | What goes in | What comes out | What `--mode` selects |
| --- | --- | --- | --- |
| `encode` | Your message | SVG, PNG, written bits or a `.yc` file | How to read your input |
| `decode` | SVG, written bits or a `.yc` file | Your choice of reading | How to return the result |
| `render` | SVG, written bits or a `.yc` file | SVG or PNG | No mode needed. The glyphs stay the same. |

For example, `encode "a{ne}b"` writes three glyphs. Reading the text
gives `ab`. Encoding that text again gives only two glyphs. Use `render`
to resize the original drawing or export a PNG while keeping the silent
move and any optional dots.

Use `--mode text` for ordinary writing, `glyphs` for decimal values,
`bits` for the same values in binary digits and `binary` for raw bytes.
The output file extension or `--format` selects the container for
`encode` and `render`. The [same drawing](#how-do-i-keep-a-copy) can
have four different CLI readings.

## How do I write a message?

~~~sh
python3 index.py encode "¿Qué? Ação!" -o note.svg
python3 index.py decode note.svg -o note.txt
python3 index.py encode -i note.txt --cell-size 64 -o large.svg
python3 index.py render note.svg --cell-size 32 -o note.png
~~~

Text files use UTF-8. The reader preserves spaces and line breaks, even
at the ends of a message. At a terminal, text, decimal glyphs and written
bits get a final newline if needed. Files, pipes and raw bytes stay exact.
Write `{ne}`
for a silent step northeast. See the [text rules](SPECIFICATION.md#preparing-text)
for all eight directions and the supported accents.

The default `strict` policy reports the first unsupported character and
its position, starting at zero. With `--errors ignore`, `a#b` becomes `ab`.
A malformed movement such as `{north}` is always an error.

Omit the message and input file to encode standard input. Give `decode`
or `render` a dash to read from standard input. Omit `-o` to write the
result to standard output. Progress and errors go to standard error.

~~~sh
printf 'a{ne}b' | python3 index.py encode | python3 index.py decode -
~~~

The output suffix selects the format. Use `-f svg` or `-f png` to choose
a drawing explicitly. Encoding also supports `-f yc` and `-f bits`.
SVG is the default. Both drawings use
44 pixels per square unless you set `--cell-size`. SVG keeps the same
geometry at any display size.

PNG export accepts 8 to 512 pixels per square. The exporter checks both
dimensions before allocating the grayscale canvas. It allows at most
65,535 pixels per side and 256 MiB for the canvas. Tiles and compression
use additional memory. For a long, sparse path, see the
[measurements](ROADMAP.md#how-big-can-a-message-get).

## How do I write the bits?

~~~sh
python3 index.py encode "aei" -f bits
python3 index.py encode "aei" -o message.bits
python3 index.py decode message.bits
python3 index.py encode --mode bits "0001000 0001100 0010000" -o message.svg
python3 index.py decode message.svg --mode bits
~~~

Both ways of printing the bits give `0001000 0001100 0010000`.
Each group is one [seven-bit glyph](SPECIFICATION.md#binary-representation)
in reading order. The first group already tells you where to start.

Separate groups with whitespace. You can omit leading zeros, so `111 110`
means glyphs 7 and 6. A single string longer than seven digits must
contain whole groups of seven. Empty input represents zero glyphs.
The writer always prints all seven digits. Written bits have no header.
Saving `--mode bits` input as `.yc` uses the existing exact glyph mode.

## Can I hide the circle?

~~~sh
python3 index.py encode "aei" -o original.yc
python3 index.py render original.yc --remove-circle -o puzzle.svg
python3 index.py render original.yc -o answer.svg
~~~

Both `encode` and `render` accept `--remove-circle` for SVG and PNG.
Glyphs stay in place. Unmarked SVGs list them by coordinate so the
source order won't give away the path. Keep the marked SVG, written bits or
`.yc` file. The ordinary reader needs one circled glyph to follow a
nonempty drawing. It cannot decode or redraw an unmarked puzzle.

## How do I keep a copy?

Keep the original Y Code SVG or a [version 1 file](SPECIFICATION.md#file-framing)
with the extension `.yc`. The SVG reader follows the start circle and
glyph placements. Editing or optimizing the SVG can change the elements
it needs. PNG is for viewing and printing.

Try writing a zero followed by a silent move. Both stems point south.

~~~sh
python3 index.py encode --mode glyphs "40 64" -o pair.yc
python3 index.py render pair.yc -o pair.svg
python3 index.py decode pair.svg
python3 index.py decode pair.svg --mode glyphs
python3 index.py decode pair.svg --mode bits
python3 index.py decode pair.svg --mode binary -o pair.bin
~~~

| Reading | Result |
| --- | --- |
| Text | `0` |
| Exact glyphs | `40 64` |
| Written bits | `0101000 1000000` |
| Binary | One byte, hex `51`, the ASCII letter `Q` |

Drawings and written bits default to text. A `.yc` file remembers the mode. Try
`python3 index.py decode pair.yc` and you'll get `40 64`. In glyph
mode, enter decimal values from 0 to 127 separated by whitespace.

## What if my message is a file?

~~~sh
python3 index.py encode --mode binary -i README.md -o copy.yc
python3 index.py render copy.yc -o copy.svg
python3 index.py decode copy.svg --mode binary -o recovered.md
cmp README.md recovered.md
~~~

The comparison should be silent. You can also recover the bytes directly
with `python3 index.py decode copy.yc -o recovered.md`. A message can
contain any byte, including zeros at the end.

## Which functions can I import?

A glyph sequence is a Python `bytes` object with one value per glyph.
A sheet holds a dictionary of occupied coordinates and a tuple of start
positions. For an empty message both are empty.

~~~python
from pathlib import Path

from utils.handle_binary import pack_file, unpack_file
from utils.handle_images import parse_svg, render_svg
from utils.handle_matrix import place_glyphs, read_glyphs
from utils.handle_text import decode_text, encode_text

values = encode_text('a{ne}b')
drawing = render_svg(place_glyphs(values), cell_size=64)
Path('example.svg').write_bytes(drawing)
copied = read_glyphs(parse_svg(drawing))
assert list(copied) == [8, 69, 9]
assert decode_text(copied) == 'ab'

frame = pack_file(copied, 'text')
mode, original = unpack_file(frame)
assert mode == 'text' and original == values
~~~

For `text` and `glyphs`, the framing functions keep exact glyphs so
you can draw them again. Call `decode_text` for the text reading.
For `binary` they take and return the original bytes. To put arbitrary
bytes on paper, use `bytes_to_glyphs` and `glyphs_to_bytes` from
[handle_binary.py](utils/handle_binary.py).

## How do I run the tests?

~~~sh
python3 -m unittest discover -v
~~~

The tests include the [worked examples](SPECIFICATION.md#test-vectors),
the alphabet chart, invalid inputs, long jumps and round trips. Without
Pillow, the PNG drawing tests are skipped and the CLI checks the missing
dependency message.
