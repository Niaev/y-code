<h1 align="center">Y Code</h1>

<p align="center">
<img src="imgs/y-code.svg" width="112" alt="Y Code logo">
</p>

<p align="center">
A way of writing text in eight directions
</p>

## Table of contents

* [What is it?](#what-is-it)
* [How does Y Code work?](#how-does-y-code-work)
  * [Alphabet](#alphabet)
  * [Forming sentences](#forming-sentences)
* [Why Y?](#why-y)
* [Can I use it already?](#can-i-use-it-already)

## What is it?

If you've ever tried to read [T Code](https://github.com/Niaev/t-code)
with a piece of paper and a pencil, you already know half of Y Code.
Each symbol tells you what to read and where to look next.

You can still do the whole thing by hand. Get some squared paper and
try writing three letters. You'll run into your first problem on purpose.

## How does Y Code work?

### Alphabet

Draw a Y. Put a dot on the tip of its left branch. You just wrote `a`.
Turn the whole thing upside down and you have `e`. Now draw the original
Y again, this time with the dot on the right branch. That's `i`.

The stem tells you which way to go. So `a` and `i` both send you down
and `e` sends you up. A dot where the three lines meet turns those letters
into `A`, `E` and `I`.

There are [128 ways to draw a symbol](SPECIFICATION.md#alphabet).
You only need three of them for this example.

![Y Code alphabet with base and junction forms side by side](imgs/alphabet.svg)

If you have a printer handy, each of these sheets fits on one A4 page.

* [Copy the alphabet](imgs/alphabet-practice.svg) — Two 10 mm squares
  beside each of the 128 symbols. Print in landscape.
* [Write your own message](imgs/writing-grid.svg) — A blank grid of
  10 mm squares. Print in portrait.
* [Test your handwriting](imgs/handwriting.svg) — Try three different
  sizes and see how small you can go.

Print at 100% and check the 50 mm line with a ruler.

### Forming sentences

Try writing `aei`. Circle the first symbol. The `a` tells you to put
`e` right below it. Now `e` tells you to go back up. There's an `a`
there already. So where does the `i` go?

Keep going up. Here's the result, using letters in place of the symbols.

~~~text
 i
(a)
 e
~~~

Start at the circle and follow the stems. On your way back up, skip
the `a` you've already read. That's how you get `aei` out of a piece of
paper that seems to say `iae`.

![Three examples of following the stem, starting with aei](imgs/reading.svg)

A plain Y without dots is a space. You get to choose which way it points.
Add a dot at the center of that same Y and you can change direction
without writing a space, even in the middle of a word.

## Why Y?

On the keyboard where this started, Y is one key to the right of T.
Then it turned out to be a pretty useful shape.

Wondering what the logo means? Draw all 128 symbols on top of each
other and circle the result. Just like T Code, the whole alphabet is
right there at the top of the page.

## Can I use it already?

By hand, yes. See the [rules and worked examples](SPECIFICATION.md).
There's no Python implementation yet. The [roadmap](ROADMAP.md) covers
what comes next. If you're working on this repository, see
[AGENTS.md](AGENTS.md).

Y Code is a writing system. Anyone who knows the rules can read a
classical Y Code message. Don't rely on it to keep a secret.
