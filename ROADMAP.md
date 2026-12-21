# Where do we go from here?

Stages 1 and 2 are complete. You can [try classical Y Code](USAGE.md)
or follow the [specification](SPECIFICATION.md) by hand. A checked box
means the work is in this repository.

## 1. Write down the rules

* [x] Describe the Y, its four dots, eight directions and 128 values.
* [x] Define capitalization, punctuation, accents and free variation.
* [x] Explain how to start, skip occupied cells, cross paths and stop.
* [x] Describe canonical writing, space choices and silent movements.
* [x] Assign the seven bits and give examples with known answers.
* [x] Check the [alphabet](imgs/alphabet.svg) and [reading diagrams](imgs/reading.svg)
  against the 128 values and the worked examples.
* [x] Prepare a [printable A4 handwriting sheet](imgs/handwriting.svg).
* [x] Check unlabeled glyphs in black and white. All 128 raster patterns
  were distinct at 5, 7 and 10 mm at both 150 and 300 dpi. This checks
  the drawings only. It says nothing about human recognition rates.
* [x] Record the [first paper test](SPECIFICATION.md#how-small-can-you-write)
  for print, pen and pencil, including stem direction and junction dots.
* [x] Check the starting circle and record whether the reader still
  needed the alphabet for reference.
* [x] Set the [text defaults](SPECIFICATION.md#text-input-conventions).
  Reject malformed movements even when ignoring unsupported characters.
* [x] Define [the `.yc` file format](SPECIFICATION.md#file-framing).
  Keep one start circle. Read a drawing as text by default and select
  binary mode explicitly to recover bytes.

## 2. Implement classical Y Code in Python

* [x] Share one alphabet and direction table between the encoder and decoder.
* [x] Handle composed and decomposed accents, literal marks, silent movement
  escapes and the `strict` and `ignore` policies.
* [x] Encode text canonically. Accept every legal variant when reading.
* [x] Place glyphs by coordinate and recover their order from a layout.
  Detect invalid starts and leftover glyphs.
* [x] Serialize exact glyphs and support arbitrary binary data using the
  agreed framing. Check that trailing zero bits survive a round trip.
* [x] Generate SVG by default and offer PNG export.
* [x] Document [encoding, decoding and conversion](USAGE.md) with
  `--from` and `--to`, including explicit raw binary input.
* [x] Pack seven-bit glyphs in every `.yc` mode and document the header,
  validation rules and [complete examples](SPECIFICATION.md#complete-file-examples).
* [x] Check the [test vectors](SPECIFICATION.md#test-vectors) and automate
  round trips for supported text, layouts, all 128 glyph values and bytes.
  Test long jumps and sparse messages as well as small, dense ones.

### How big can a message get?

The Python layout stores only occupied cells. The SVG defines each used
glyph once, references it at each position and draws the starting circle
separately. PNG export draws reusable tiles on a grayscale canvas. The
[export limits](USAGE.md#how-do-i-write-a-message) apply before allocation.

A diagonal of 1,000 symbols spans a million cells. At 16 pixels per cell
it fills a 16,000 × 16,000 image. The SVG took about 45 KB on disk, yet
opening it at full size used about 1 GiB. A viewer drawing the entire
sheet into a four-byte-per-pixel buffer needs about 977 MiB for that
buffer alone.

| Path | Format | Bytes | Write (ms) | Peak writing (MiB) | View (ms) | Peak viewing (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Diagonal | SVG | 44,988 | 0.58 | 13.8 | 446 | 1,013 |
| Diagonal | PNG | 415,818 | 1,384 | 268.3 | 1,138 | 993 |
| Compact | SVG | 44,583 | 0.57 | 13.8 | 24.9 | 38.0 |
| Compact | PNG | 3,051 | 8.98 | 23.0 | 1.29 | 16.2 |
| Repeated | SVG | 42,234 | 0.63 | 13.6 | 20.6 | 38.2 |
| Repeated | PNG | 939 | 8.25 | 22.9 | 1.28 | 16.4 |

Each test used 1,000 glyphs at 16 pixels per cell. Try these inputs with
the [Python functions](USAGE.md#which-functions-can-i-import).

~~~python
diagonal = 'h' * 1000
compact = ''.join(
    (('gowGOW' if row % 2 == 0 else 'cksCKS') * 7)[:39] + 'a'
    for row in range(25)
)
repeated = 'g' * 1000
~~~

The compact path fills 40 columns and 25 rows by alternating east and
west. The repeated text fills one row. For those two paths the PNG was
smaller and opened faster. SVG was quicker to generate in all three cases.

These are medians of three runs on Linux with a Ryzen 7 5700G, Python
3.14.7 and Pillow 11.3.0. Each measurement used a fresh process.
Writing timed the renderer with the layout ready. Viewing timed a
full-size rasterization with librsvg 2.61.4 and Cairo 1.18.4 for SVG,
or a full PNG decode with Cairo. Timings exclude imports and disk I/O.
Memory is peak resident size for the whole process. Viewers that render
only the visible region can give different results.

## 3. Add extensions as needed

* [x] Try every occupied cell as the start of an unmarked drawing.
  Keep paths that read every glyph under the ordinary movement rules.
  Report no solution, a unique start or all valid alternatives. Keep
  this search separate from ordinary decoding. See the [study of unmarked starts](studies/unmarked-starts.md)
  for measurements on dictionary words and longer passages.
* [x] Offer all eleven space modes and the three optional dot policies.
* [x] Add [interactive writing, an alphabet explorer and step-by-step reading](web/README.md).
* [ ] Experiment with compact layouts, circles, squares, hearts, crosses,
  spirals and custom shapes. Choose directions and silent moves before
  placement. Check the result with the ordinary decoder.
* [ ] Revisit `normalize` for optional substitutions beyond Unicode equivalence.
* [ ] Explore reading printed and handwritten sheets from images.
* [ ] Explore puzzle variants, alternative alphabets and steganography.
  Keep incompatible variants distinguishable from classical Y Code.
* [ ] Explore authenticated encryption of data before binary encoding,
  independently of the writing system.
