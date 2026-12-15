# Where do we go from here?

Stage 1 is complete. Next up is the Python implementation of
[classical Y Code](SPECIFICATION.md). A checked box means the work
is in this repository.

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
* [x] Define [version 1 binary framing](SPECIFICATION.md#file-framing).
  Keep one start circle. Read a drawing as text by default and select
  binary mode explicitly to recover bytes.

## 2. Implement classical Y Code in Python

* [ ] Share one alphabet and direction table between the encoder and decoder.
* [ ] Handle composed and decomposed accents, literal marks, silent movement
  escapes and the `strict` and `ignore` policies.
* [ ] Encode text canonically. Accept every legal variant when reading.
* [ ] Place glyphs by coordinate and recover their order from a layout.
  Detect invalid starts and leftover glyphs.
* [ ] Serialize exact glyphs and support arbitrary binary data using the
  agreed framing. Check that trailing zero bits survive a round trip.
* [ ] Generate SVG by default and offer PNG export.
* [ ] Add a small CLI and examples for people who prefer to import the
  functions directly. Document actual requirements and commands.
* [ ] Check the [test vectors](SPECIFICATION.md#test-vectors) and automate
  round trips for supported text, layouts, all 128 glyph values and bytes.
  Test long jumps and sparse messages as well as small, dense ones.

### How big can a message get?

T Code pastes predefined PNGs onto a canvas. For Y Code, draw the Y and
its dots from the glyph value. Define each used symbol once in the SVG
and reference it at each occupied coordinate. Keep the starting circle
separate. Set the viewBox from the occupied bounds, leaving room for the
circle. That way you can change the display size without redrawing the
alphabet or keeping 128 image files in sync.

Storage for the layout should grow with the number of symbols. A long
diagonal of 1,000 symbols spans a million cells. At 16 pixels per cell
a full 16,000 × 16,000 RGBA canvas takes about 977 MiB before compression.
That's a memory estimate for one buffer, not the PNG file size.

Check pixel dimensions and memory before allocating a PNG canvas. Compare
output size, peak memory, generation time and viewing time for both formats
on the same messages. Include the long diagonal, a compact sheet and a
text with lots of repeated glyphs. SVG viewers still have work to do for
every placement, and a dense PNG can be smaller at a fixed resolution.

## 3. Add extensions as needed

* [ ] Offer all eleven space modes and the three optional dot policies.
* [ ] Add interactive writing, an alphabet explorer and step-by-step reading.
* [ ] Experiment with compact layouts, circles, squares, hearts, crosses,
  spirals and custom shapes. Choose directions and silent moves before
  placement. Check the result with the ordinary decoder.
* [ ] Revisit `normalize` for optional substitutions beyond Unicode equivalence.
* [ ] Explore reading printed and handwritten sheets from images.
* [ ] Explore puzzle variants, alternative alphabets and steganography.
  Keep incompatible variants distinguishable from classical Y Code.
* [ ] Explore authenticated encryption of data before binary encoding,
  independently of the writing system.
