# Working on Y Code

Start with [README.md](README.md). The [specification](SPECIFICATION.md)
defines Y Code. The [roadmap](ROADMAP.md) says what we have and what we
still want to do. A planned feature is not an instruction to implement it.

## How to work here

* Work on `dev` unless the user asks for another branch. Keep `master` for
  the initial commit and changes ready to be merged.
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

## How to organize the Python when we get there

Use [T Code's entry point](https://github.com/Niaev/t-code/blob/master/index.py)
and its `utils/` modules as the reference for file separation. Create files
as they become useful.

* `index.py` handles CLI arguments, user input, progress and output. Keep
  executable code under the main guard. T Code uses `[+]` for progress and
  `[-]` for errors.
* [`utils/handle_text.py`](https://github.com/Niaev/t-code/blob/master/utils/handle_text.py)
  handles input cleanup, accent composition and text tokens.
* [`utils/handle_matrix.py`](https://github.com/Niaev/t-code/blob/master/utils/handle_matrix.py)
  handles positions, occupied cells and reading order.
* [`utils/handle_images.py`](https://github.com/Niaev/t-code/blob/master/utils/handle_images.py)
  turns a completed layout into an image. It must preserve every placement.
* Keep one shared definition of the alphabet, bit assignments and directions.
  Put new responsibilities such as binary handling in focused modules following
  the same naming pattern. Keep tests in `tests/`. Use `reqs.txt` for actual
  dependencies if any are needed.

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
* Reuse T Code's style carefully. Y Code has its own rules. Preserve case,
  digits and punctuation. Value zero is a valid glyph. Use a separate
  representation for an empty cell.
* Check documentation changes against the alphabet and walk the examples.
  Once code exists, run the relevant tests and report what you checked.
  Test fixed examples independently of round trips. Two functions can
  agree with each other and still disagree with the specification.
