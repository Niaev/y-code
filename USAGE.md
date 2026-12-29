# How do I use Y Code?

* [What do I need?](#what-do-i-need)
* [Which command do I need?](#which-command-do-i-need)
* [How does the workshop compare to the CLI?](#how-does-the-workshop-compare-to-the-cli)
* [Which formats can I use?](#which-formats-can-i-use)
* [How do I write a message?](#how-do-i-write-a-message)
* [How do I choose spaces and dots?](#how-do-i-choose-spaces-and-dots)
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
its own help, e.g. `python3 index.py convert --help`.

## Which command do I need?

Try a message with a silent step northeast.

~~~sh
python3 index.py encode "a{ne}b" -o note.svg
python3 index.py decode note.svg
python3 index.py convert note.svg --to glyphs
~~~

`encode` writes three glyphs. `decode` reads the text `ab`. Encoding that
text again would give only two glyphs. `convert` keeps all three, so
you see `8 69 9`, including the silent step at 69. `decode` only returns
text or bytes, so use `convert` to extract glyphs or written bits from a
drawing.

| Command | `--from` accepts | `--to` accepts |
| --- | --- | --- |
| `encode` | `text`, `binary` | `glyphs`, `bits`, `yc`, `svg`, `png` |
| `decode` | `glyphs`, `bits`, `yc`, `svg` | `text`, `binary` |
| `convert` | `glyphs`, `bits`, `yc`, `svg` | `glyphs`, `bits`, `yc`, `svg`, `png` |

All three commands accept `-i` or `--input` and `-o` or `--output`.
The positional argument to `encode` is literal text. For `decode` and
`convert` it is a file path. Omit the input or use `-i -` to read
standard input. Omit the output or use `-o -` to write standard output.

~~~sh
printf 'a{ne}b' | python3 index.py encode | python3 index.py decode -
~~~

Progress and errors go to standard error. At a terminal, text, decimal
glyphs and written bits get a final newline if needed. Files, pipes and
raw bytes stay exact.

From a source checkout, run `python3 index.py web --setup` once while
online. Then use `python3 index.py web` to open the writer, alphabet
explorer and step-by-step reader offline. See the [web app guide](web/README.md)
for the ZIP and standalone HTML downloads.

## How does the workshop compare to the CLI?

The workshop is for interactive text and native SVG sheets. The CLI
offers the full set of encoding, decoding, and conversion options.

| Task | Workshop | Additional CLI options |
| --- | --- | --- |
| Write | Type or paste text with strict validation. Choose any space mode or optional-dot policy. Save Standard SVG with an optional starting circle, or save a website preview. | Read text from files or standard input, encode raw bytes with `--from binary`, skip unsupported characters with `--errors ignore`, and export `glyphs`, `bits`, `yc`, or `png`. Use `--cell-size` to set SVG or PNG size and `--remove-circle` to export unmarked SVG or PNG. |
| Read | Open a native SVG or read the writer's sheet. View the decoded text and follow the path one glyph at a time. | Read `glyphs`, `bits`, and `yc` as well as SVG. Choose text or binary output and send it to a file or standard output. |
| Convert | Save a sheet from the writer or save an illustrated reading step. | Use `convert` to change between encoded formats while preserving every glyph. |

The writer's default **Standard SVG** can be reopened in the workshop
or CLI. It includes the starting circle by default. Select **Hide
starting circle** to save an unmarked sheet. **Website preview** saves
the blue glyphs and grid as artwork.
The reader's **Save SVG** also saves artwork, with the highlights and
arrow for the current step. Use Standard SVG when you need a readable
sheet.

When you open an unmarked native SVG, the workshop checks every
occupied cell as a possible start. It uses a unique start automatically,
asks you to choose among multiple valid starts, and reports when no
start works. Try the [unmarked `aei` example](#can-i-hide-the-circle).
It has two complete readings. The CLI's `--find-start` reports both
coordinates and requires a unique start before writing decoded output.

The writer accepts up to 4,096 UTF-16 code units. The workshop displays
up to 1,500 glyphs. Native SVG uploads can be up to 1 MiB, with a span
of up to 1,500 cells in each direction.

## Which formats can I use?

| Name | Extension | Contents |
| --- | --- | --- |
| `text` | `.txt` | UTF-8 text using the Y Code alphabet |
| `binary` | `.bin` | Original bytes of any file |
| `glyphs` | `.glyphs` | Decimal glyph values from 0 to 127, separated by whitespace |
| `bits` | `.bits` | The same values written in binary digits |
| `yc` | `.yc` | [Packed glyphs with a 12-byte header](SPECIFICATION.md#file-framing) |
| `svg` | `.svg` | A native Y Code vector drawing |
| `png` | `.png` | A raster image for viewing and printing, export only |

**`--from` selects the input. `--to` selects the output.** An explicit
choice takes precedence over a file extension.

* `encode` assumes text. Raw bytes **always require `--from binary`**.
  For a recognized extension other than `.txt`, choose `--from binary`
  or `--from text` explicitly. Use `convert` for existing Y Code.
* `decode` and `convert` use the input extension first. With no recognized
  extension, they check the file signature, SVG structure or numeric
  contents. A number with leading zeros, such as `0000110`, reads as
  bits. Ambiguous numbers require `--from bits` or `--from glyphs`.
* For output, a recognized extension selects the format. Without one,
  `encode` and `convert` draw SVG. `decode` uses the reading stored in
  a `.yc` file and otherwise returns text. When an output extension
  disagrees with `decode` or with a `.yc` file's recorded reading,
  choose `--to text` or `--to binary` explicitly (or use `convert` for
  an encoded format). An exact-glyph `.yc` has no preferred reading, so
  select `--to text` or `--to binary`, or give the output a `.txt` or
  `.bin` extension.

## How do I write a message?

~~~sh
python3 index.py encode "¿Qué? Ação!" -o note.svg
python3 index.py decode note.svg -o note.txt
python3 index.py convert note.svg --cell-size 64 -o large.svg
python3 index.py convert note.svg --cell-size 32 -o note.png
~~~

The reader preserves spaces and line breaks, even at the ends of a
message. See the [text rules](SPECIFICATION.md#preparing-text) for
line endings, accents and all eight silent movements.

Only `encode` with text accepts `--errors`. The default `strict` policy
reports the first unsupported character and its position, starting at
zero. With `--errors ignore`, `a#b` becomes `ab`. A malformed movement
such as `{north}` is always an error.

SVG and PNG use 44 pixels per square unless you set `--cell-size`.
SVG keeps the same geometry at any display size. PNG export accepts
8 to 512 pixels per square. The exporter checks both dimensions before
allocating the grayscale canvas. It allows at most 65,535 pixels per
side and 256 MiB for the canvas. Tiles and compression use additional
memory. For a long, sparse path, see the
[measurements](ROADMAP.md#how-big-can-a-message-get).

## How do I choose spaces and dots?

Use `--space-mode` and `--optional-dots` when encoding text. The
defaults are `toward-start` and the `never` dot policy. Each space
points as close as possible to the starting circle. A leading space
points east. Use `--space-mode e` for fixed eastward spaces. The space
mode can change the glyph values, packed bytes and drawing for the same
text. Existing sheets and `.yc` files still decode from their stored glyphs.

~~~sh
python3 index.py encode 'a  b' --to glyphs
python3 index.py encode 'a  b' --space-mode e --to glyphs
python3 index.py encode 'a  b' --space-mode n --to glyphs
python3 index.py encode 'a  b' --space-mode clockwise --to glyphs
python3 index.py encode 'a  b' --space-mode counterclockwise --to glyphs
python3 index.py encode 'A 0,á' --optional-dots always --to glyphs
~~~

The space examples give `8 4 0 9`, `8 6 6 9`, `8 4 4 9`, `8 6 7 9`
and `8 6 5 9` in order. The optional dots example gives
`72 4 104 99 114 8`. Capital `A` keeps
its junction dot under all three policies. Use `--optional-dots random`
to vary the 21 interchangeable pairs. These choices preserve the
decoded text. See [the layout rules](SPECIFICATION.md#choosing-a-layout)
for the full cycles and which glyphs count as spaces.

Use `interactive` to choose one of the eight directions at each space
glyph. Give the message as an argument or with `-i FILE` so standard
input can supply the replies. Prompts go to standard error.

~~~sh
printf 'n\nsw\n' | python3 index.py encode 'a  b' --space-mode interactive --to glyphs
~~~

The result is `8 4 1 9`. From Python, pass `space_mode` and
`optional_dots` as keyword arguments to `encode_text`. For interactive
mode supply `choose_space`, a function that returns a direction each
time it's called. For repeatable random dots pass `rng=Random(seed)`
using `Random` from the standard library's `random` module.

## How do I write the bits?

~~~sh
python3 index.py encode "aei" --to bits
python3 index.py encode "aei" -o message.bits
python3 index.py decode message.bits
python3 index.py convert message.bits -o message.glyphs
python3 index.py convert message.glyphs -o message.svg
python3 index.py convert message.svg --to bits
~~~

Both ways of printing the bits give `0001000 0001100 0010000`. Each
group is one [seven-bit glyph](SPECIFICATION.md#binary-representation)
in reading order. The decimal form is `8 12 16`.

Separate groups with whitespace. You may omit leading zeros on input.
A single string longer than seven digits must contain whole groups of
seven. Empty input represents zero glyphs. The writer always prints all
seven digits.

What does `111 110` mean? It depends on how you read the numbers.

~~~sh
printf '111 110' | python3 index.py convert --from bits --to glyphs
printf '111 110' | python3 index.py convert --from glyphs --to glyphs
~~~

The first command prints `7 6`. The second prints `111 110`.

## Can I hide the circle?

~~~sh
python3 index.py encode "aei" -o original.yc
python3 index.py convert original.yc --remove-circle -o puzzle.svg
python3 index.py convert original.yc -o answer.svg
~~~

Both `encode` and `convert` accept `--remove-circle` for SVG and PNG.
Glyphs stay in place. Unmarked SVGs list them by coordinate so the
source order won't give away the path. Keep a copy with the start if
you want to preserve one specific reading of an ambiguous drawing.

Use `--find-start` on `decode` or `convert` to search an unmarked native
SVG. The ordinary reader still expects a circle on a nonempty drawing.

~~~sh
python3 index.py encode 'a{ne}b' --remove-circle -o unique.svg
python3 index.py decode unique.svg --find-start
python3 index.py convert unique.svg --find-start --to glyphs
python3 index.py decode puzzle.svg --find-start
~~~

Every completed search reports its outcome and the counts of glyphs,
starts tested and valid starts on standard error. The search tests one
start per glyph. For `unique.svg`, it reports `Found` with three glyphs,
three starts tested and one valid start at `(0, 0)`. `decode` prints `ab`
and `convert` prints `8 69 9` on standard output. The earlier `aei`
puzzle has two valid starts, `(0, 0)` and `(0, 1)`. If there is no
solution or there are multiple starts, the command reports an error
without writing output. When there are several starts, the error lists
every valid coordinate and warns that the drawing alone cannot identify
the intended reading. Coordinates use zero-based columns and rows from
the top left of the SVG grid, with starts listed by row from left to right.
Searching tries every occupied cell and can be slow on large drawings.
For all candidate glyph sequences in Python, pass an unmarked `Sheet`
to `utils.handle_matrix.find_starts` and iterate over `(point, glyphs)`.
The [unmarked start study](studies/unmarked-starts.md) measures how often
several complete readings arise on dictionary words and longer passages.

## How do I keep a copy?

Use a [`.yc` file](SPECIFICATION.md#file-framing) to store
every glyph, including optional dots, space directions and silent moves.

`encode` records a text or binary reading. Converting a `.yc` file directly
to `.yc` preserves that choice. SVG, written bits and decimal glyphs have
no header. Converting any of them to `.yc` stores exact glyphs with no
preferred reading. Editing a native SVG can also change the elements the
reader uses to recover the path.

Try a zero followed by a silent move. Both stems point south.

~~~sh
printf '40 64' | python3 index.py convert --from glyphs -o pair.yc
python3 index.py convert pair.yc -o pair.svg
python3 index.py decode pair.yc --to text
python3 index.py convert pair.svg --to glyphs
python3 index.py convert pair.svg --to bits
python3 index.py decode pair.svg --to binary -o pair.bin
~~~

| Reading | Result |
| --- | --- |
| Text | `0` |
| Exact glyphs | `40 64` |
| Written bits | `0101000 1000000` |
| Binary | One byte, hex `51`, the ASCII letter `Q` |

## What if my message is a file?

Base64 uses six bits to select one of 64 characters. Y Code uses seven
bits to select one of 128 glyphs. That means a drawing can carry an
image, a recording, an archive or text outside the alphabet. Both
encodings are reversible. Neither keeps the contents secret.

Try encoding the same three letters two ways.

~~~sh
python3 index.py encode "abc" --to glyphs
printf 'abc' | python3 index.py encode --from binary --to glyphs
~~~

The first command looks up each letter and prints `8 9 10`. The second
splits the bytes `61 62 63` (hex) into seven-bit groups and prints
`48 88 76 48`. Binary input bypasses text cleanup, accents and escapes.

**Choose `--from binary` explicitly**, even for a `.bin` file. Use
`-i` or standard input. You can keep the file's original extension.

~~~sh
python3 index.py encode --from binary -i README.md -o copy.yc
python3 index.py decode copy.yc -o direct.md
python3 index.py convert copy.yc -o copy.svg
python3 index.py decode copy.svg --to binary -o recovered.md
cmp README.md direct.md
cmp README.md recovered.md
~~~

Both comparisons should be silent. The `.yc` header remembers the binary
reading. For a bare drawing, tell the reader to use `--to binary`.
Every byte survives, including zeros at the end. When restoring a file
with an extension the CLI recognizes, use `--to binary` to override the
extension. For example, `decode photo.yc --to binary -o photo.png`
restores an original PNG file. It doesn't draw a sheet.

## Which functions can I import?

A glyph sequence is a Python `bytes` object with one value per glyph.
A sheet holds occupied coordinates and a tuple of start positions.
The framing functions take and return glyphs in every mode.

~~~python
from utils.handle_binary import bytes_to_glyphs, glyphs_to_bytes, pack_file, unpack_file
from utils.handle_formats import read_encoded, write_encoded
from utils.handle_text import decode_text, encode_text

values = encode_text('a{ne}b')
drawing = write_encoded(values, 'svg', cell_size=64)
mode, copied = read_encoded(drawing, 'svg')
assert mode is None and list(copied) == [8, 69, 9]
assert decode_text(copied) == 'ab'

values = bytes_to_glyphs(bytes.fromhex('A5 00'))
frame = pack_file(values, 'binary')
mode, original = unpack_file(frame)
assert mode == 'binary' and list(original) == [82, 64, 0]
assert glyphs_to_bytes(original) == bytes.fromhex('A5 00')
~~~

## How do I run the tests?

~~~sh
python3 -m unittest discover -v
~~~

The tests include the [worked examples](SPECIFICATION.md#test-vectors),
all 128 glyphs, invalid inputs, long jumps and round trips. Without
Pillow, the PNG drawing tests are skipped and the CLI checks the missing
dependency message.
