# Y Code on the web

The app lets you write and save a sheet, inspect all 128 glyphs, or read
a native Y Code SVG one glyph at a time. The compact writer at
`/embed/` uses the same editor as the full site.

## How do I launch or install it?

Run `python3 index.py web` from the repository directory. It serves the app
on a loopback address and opens your browser. Keep the terminal open
while using it. A source checkout downloads the pinned Pyodide runtime
the first time and caches it for later launches. Use `--no-browser` to print
the address or `--view alphabet` to open directly to the chart.

On the hosted site, choose **Install & download**. A browser that supports
installing web apps can open Y Code in its own window. Wait until the app
reports that it is ready to use offline before disconnecting. The
**Download ZIP** option includes the runtime, the static app, and the
Python launcher. Extract the whole ZIP and follow `START-HERE.txt`.
Python 3.10 or newer is required for the launcher. The ZIP works on
Windows, macOS, and Linux without a first-run download.

## How is the app built?

Run this from the repository root.

~~~sh
python3 -m scripts.build_web site-output
~~~

The build takes a new or empty output directory and downloads Pyodide
if it has not been cached. You can pass `--runtime-archive PATH` to build
without internet access using the pinned npm archive. The build checks
the archive checksum, prepares the service worker cache version, and
generates `y-code-desktop.zip`. Serve the output directory over HTTPS
on your static host. Set `ycode.tiag0nes.com` as that site's custom domain
and add the host's required DNS record.

The source in this directory includes the pages, styles, JavaScript,
manifest, icons, and service worker. The generated site includes the
WebAssembly runtime and a ZIP of the existing Python modules. A Web
Worker runs those modules to write, place, render, and read glyphs.
Text and uploaded SVGs stay in the browser. The interactive view
accepts sheets up to 1,500 glyphs. The Python CLI can handle larger
sheets within its [documented export limits](../USAGE.md#how-do-i-write-a-message).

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
