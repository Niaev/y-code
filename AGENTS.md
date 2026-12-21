# Working on Y Code

Start with [README.md](README.md). The [specification](SPECIFICATION.md)
defines Y Code. The [usage guide](USAGE.md) covers the CLI and Python
functions. The [roadmap](ROADMAP.md) says what we have and what we
still want to do. A planned feature is not an instruction to implement it.

## How to work here

* Work on `dev` unless the user asks for another branch. Keep `master` for
  merged releases, and place release tags on the merge commit on `master`.
* Use Conventional Commits in English. Keep the subject short and describe
  one change, e.g. `docs: explain silent movements` or
  `test: cover consecutive accent modifiers`.
* Keep unrelated edits out of a commit. Check the staged diff and run
  `git diff --cached --check` before committing.
* When a rule changes, update its explanation and examples together. If it
  changes how an existing sheet reads, point that out to the user before
  changing the alphabet or the reading order.
* Leave undecided details in the roadmap. Don't turn a suggested default
  into a requirement for every implementation.

## How to write about it

Follow the tone and organization of [T Code](https://github.com/Niaev/t-code).
Write Markdown, identifiers, docstrings, comments and CLI messages in English.
Use the name **Y Code** in prose and `y-code` for the repository.

* Keep the centered title and short description in the README. Use a table
  of contents, plain questions as headings and examples people can try
  with a pencil. Explain the rule before describing the Python that uses it.
* Keep the README short. Put exact values, edge cases and reference examples
  in the specification. Use relative links so they work on either branch.
* Label examples of symbols, text and coordinates clearly. A blank cell,
  a space and a silent movement are three different things.
* Document real requirements and commands when they exist. Don't invent
  installation steps, screenshots or test results.
* Don't document unpublished draft history or migration notes for
  unreleased CLI or format changes.

## How to organize the Python

The layout follows [T Code's entry point](https://github.com/Niaev/t-code/blob/master/index.py)
and its `utils/` modules, split by responsibility:

* [index.py](index.py) handles CLI arguments (`encode`, `decode` and
  `convert` with `--from` and `--to`), user input, progress and output.
  Keep executable code under the main guard. Use `[+]` for progress and
  `[-]` for errors.
* [utils/alphabet.py](utils/alphabet.py) is the single shared definition
  of the 128-glyph alphabet, bit assignments and eight directions.
* [utils/handle_text.py](utils/handle_text.py) handles input cleanup,
  accent composition, silent movement escapes and text tokens.
* [utils/handle_matrix.py](utils/handle_matrix.py) handles positions,
  occupied cells and reading order.
* [utils/handle_binary.py](utils/handle_binary.py) handles seven-bit
  regrouping, written bit strings and `.yc` file framing.
* [utils/handle_formats.py](utils/handle_formats.py) connects a glyph
  sequence to `glyphs`, `bits`, `yc`, `svg` and `png`.
* [utils/handle_images.py](utils/handle_images.py) renders SVG and PNG
  and parses native SVG. It must preserve every placement.
* Keep tests in `tests/`. Keep optional dependencies in [reqs.txt](reqs.txt)
  (`Pillow` is used only for PNG export).

## How to write and check the code

* Prefer small, composable functions. Pass values in and return results.
  Keep mutable state local to a call. Isolate file access, printing, prompts
  and randomness from the transformations.
* Use `snake_case`, four spaces, single-quoted strings where convenient and
  type hints for arguments and return values. Separate general imports from
  project imports. Follow T Code's short docstrings with `Arguments:` and
  `Returns:` where useful. Comment on the reason for a tricky step.
* Keep the spatial algorithm independent of language, styling and file
  formats. It gets a sequence of glyphs whose directions are already known.
  The decoder reads those directions without knowing the writer's choices.
* Treat the glyph sequence as the common unit shared by every Y Code
  representation (`glyphs`, `bits`, `yc`, `svg`, `png`). `encode` turns
  message content (`text` or explicit `--from binary`) into Y Code,
  `decode` recovers message content, and `convert` changes Y Code
  representations while preserving every glyph. Keep writer options (such
  as space modes, optional dots or shapes) on `encode`, start-point
  discovery on `decode` and `convert`, and image options on SVG/PNG output.
* Reuse T Code's style carefully. Y Code has its own rules. Preserve case,
  digits and punctuation. Value zero is a valid glyph. Use a separate
  representation for an empty cell.
* Check documentation changes against the alphabet and walk the examples.
  Run `python3 -m unittest discover -s tests -v` and report what you
  checked, including any skipped tests. The PNG tests are skipped without
  Pillow; verify with Pillow installed when touching image output, CLI
  behavior or a release. Test fixed examples independently of round trips.
  Two functions can agree with each other and still disagree with the
  specification.
