# Y Code on the web

The app lets you write and save a sheet, inspect all 128 glyphs, or read
a native Y Code SVG one glyph at a time. Write and Read share the workshop.
The alphabet and [project documentation](../README.md) have their own pages.
The compact writer at `/embed/` uses the same editor as the workshop.
VHS starts off and the browser remembers your choice.

The writer defaults to **Toward start**. Each space points as close as
possible to the starting circle. A leading space points east. In the
workshop, choose **East** under **Writing options** to fix the direction
of every space.

The reader shows the full decoded text alongside the interactive steps.
Its **Save SVG** button exports the current visualization, including
the highlighted cells and movement arrow. The writer's **Standard SVG**
can be reopened in the reader or CLI. Select **Hide starting circle**
to save an unmarked Standard SVG. **Website preview** saves the
writer's grid as artwork. See [how the workshop compares to the CLI](../USAGE.md#how-does-the-workshop-compare-to-the-cli)
for supported formats and starting-circle options.
In the alphabet, turn on **Try changing it** to edit dots directly on the
glyph or with the checkboxes. Use the rotation buttons to turn the glyph.

## How do I launch or install it?

To run offline from a source checkout, use Python 3.10 or newer. Clone
the repository and run setup once while connected to the internet.

~~~sh
git clone --branch dev https://github.com/Niaev/y-code.git
cd y-code
python3 index.py web --setup
python3 index.py web
~~~

Setup downloads and verifies the pinned Pyodide runtime, then exits.
Once it succeeds, `python3 index.py web` launches offline. Keep the
terminal open while using the app. Pass `--no-browser` to print the local
address or `--view alphabet` to open directly to the chart.

The hosted site's **Download** dialog also offers a ZIP with
the Python launcher and runtime. Extract it and follow `START-HERE.txt`.
The standalone HTML opens in a regular browser tab without Python.

If you choose the optional browser installation, wait for the app to
report that it is ready to use offline before disconnecting.

## How is the app built?

Run this from the repository root.

~~~sh
python3 -m scripts.build_web site-output
~~~

The build takes a new or empty output directory and downloads Pyodide
if it has not been cached. You can pass `--runtime-archive PATH` to build
without internet access using the pinned npm archive. The build checks
the archive checksum and prepares the service worker cache. Double-click
`site-output/index.html` to open the standalone edition bundled at
`site-output/offline/index.html`. The standalone file also works by itself.
The build also generates `y-code-desktop.zip`. Serve the output directory over HTTPS
on your static host. Set `ycode.tiag0nes.com` as that site's custom domain
and add the host's required DNS record.

The source in this directory includes the pages, styles, JavaScript,
manifest, icons, and service worker. The generated site includes the
WebAssembly runtime and a ZIP of the existing Python modules. The
hosted app runs those modules in a worker. The standalone HTML runs
them in the page so it can open from a file.
Text and uploaded SVGs stay in the browser. The interactive view
accepts sheets up to 1,500 glyphs. The Python CLI can handle larger
sheets within its [documented export limits](../USAGE.md#how-do-i-write-a-message).

## How do I deploy it on Vercel?

Import the repository as a Vercel project with the repository root as
the Root Directory. [`vercel.json`](../vercel.json) selects the **Other**
preset, skips dependency installation, runs
`python3 -m scripts.build_web site-output`, and publishes `site-output`.
The build downloads the pinned Pyodide archive from npm when it is
absent from the cache. The deployed app runs Python in the browser and
uses static assets for the widget, offline app, and downloads.

Keep the `.html` URLs and `/embed/` route so the service worker can
cache the same URLs the app uses. Select the branch you want for
production in Vercel. In **Settings → Domains**, add
`ycode.tiag0nes.com` and use the CNAME target Vercel gives you at your
DNS provider.

## How do I embed it in the portfolio?

Once the site is hosted, use the widget URL as the iframe source. Point
the public **Try Y Code** button at the dialog below. In the portfolio's
visual-codes script, replace the public `tryY` click handler with the one
shown here. The radio-tower interaction and the T Code dialog use their
existing handlers.

~~~html
<dialog id="y-code-widget" aria-labelledby="y-code-widget-title">
  <h2 id="y-code-widget-title">Try Y Code</h2>
  <form method="dialog"><button type="submit" autofocus>Close</button></form>
  <iframe title="Y Code writer" data-src="https://ycode.tiag0nes.com/embed/"
          width="640" height="430" style="display:block;max-width:100%;border:0"></iframe>
  <p><a href="https://ycode.tiag0nes.com/">Explore Y Code →</a></p>
</dialog>
~~~

~~~js
const widget = document.querySelector('#y-code-widget');
const frame = widget.querySelector('iframe');
tryY.addEventListener('click', () => {
  if (!frame.hasAttribute('src')) frame.src = frame.dataset.src;
  widget.showModal();
});
~~~

The widget has its own link to the alphabet explorer. If your host adds a
framing policy, allow the portfolio origin to frame `/embed/`.

## Third-party assets

This app uses [Pyodide 314.0.8](https://github.com/pyodide/pyodide/tree/314.0.8)
(MPL 2.0) and [CPython 3.14.2](https://github.com/python/cpython/tree/v3.14.2)
(PSF License). The [Pyodide license](assets/pyodide-LICENSE.txt) and
[CPython license](assets/cpython-LICENSE.txt) ship with the app.
[Space Grotesk](assets/space-grotesk-LICENSE.txt) and
[IBM Plex Mono](assets/ibm-plex-mono-LICENSE.txt) use the SIL Open Font License.
[Marked 17.0.1](https://github.com/markedjs/marked/tree/v17.0.1) renders
the local Markdown docs under the [MIT License](assets/marked-LICENSE.md).
