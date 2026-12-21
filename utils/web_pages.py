"""Assemble static pages and the self-contained offline HTML edition."""

import base64
import json
import mimetypes
import re
import shutil
from pathlib import Path

DOCUMENTS = {'usage': 'USAGE.md', 'specification': 'SPECIFICATION.md', 'roadmap': 'ROADMAP.md'}
MODULES = (
    'chrome.mjs', 'docs.mjs', 'drawing.mjs', 'hologram.mjs',
    'alphabet.mjs', 'writing.mjs', 'reader.mjs', 'python-engine.mjs', 'app.mjs',
)
PAGE_CONTENT = re.compile(r'    <!-- PAGE START -->\n(.*?)    <!-- PAGE END -->\n', re.S)
MODULE_TAG = """<script type="module">if (location.protocol !== 'file:') await import('./app.mjs');</script>"""
MARKED_TAG = '<script defer src="./assets/marked.umd.js"></script>'
GLYPH_MARKER = '  <!-- GLYPH DIALOG -->'


def _read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _data_url(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    return f'data:{mime};base64,' + _base64(path)


def _base64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode('ascii')


def _script_text(value: str) -> str:
    return re.sub(r'</script', lambda match: r'<\/' + match[0][2:], value, flags=re.I)


def _route(page: str, name: str, doc: str = '') -> str:
    attr = f'data-page="{name}"'
    if doc:
        attr += f' data-document="{doc}"'
    page = page.replace('data-page="workshop"', attr, 1)
    page = page.replace('data-nav="workshop" aria-current="page"', 'data-nav="workshop"', 1)
    return page.replace(f'data-nav="{name}"', f'data-nav="{name}" aria-current="page"', 1)


def _without_page_content(page: str, content: str) -> str:
    return PAGE_CONTENT.sub(lambda _: content, page, count=1)


def _images(root: Path, site: Path) -> None:
    pictures = site / 'imgs'
    pictures.mkdir()
    for source in sorted((root / 'imgs').glob('*.svg')):
        shutil.copyfile(source, pictures / source.name)


def assemble_pages(root: Path, site: Path) -> None:
    """Generate real routes from one shared site shell and package the docs."""
    template = _read(root / 'web/index.html')
    alphabet, glyph_dialog = _read(root / 'web/templates/alphabet.html').split('  <dialog', 1)
    glyph_dialog = '  <dialog' + glyph_dialog
    docs = _read(root / 'web/templates/docs.html')
    home = template
    (site / 'index.html').write_text(home, encoding='utf-8')

    explorer = _route(_without_page_content(home, alphabet), 'alphabet')
    explorer = explorer.replace(GLYPH_MARKER, glyph_dialog)
    (site / 'alphabet.html').write_text(explorer, encoding='utf-8')

    manual = site / 'manual'
    manual.mkdir()
    _images(root, site)
    for source in DOCUMENTS.values():
        shutil.copyfile(root / source, manual / source)
    for key in ('docs', *DOCUMENTS):
        page = _route(_without_page_content(home, docs), 'docs', key if key != 'docs' else '')
        page = page.replace(MODULE_TAG, f'{MARKED_TAG}\n  {MODULE_TAG}')
        (site / f'{key}.html').write_text(page, encoding='utf-8')


def assemble_offline(root: Path, site: Path) -> None:
    """Package the same workshop, alphabet and docs as one file for file URLs."""
    template = _read(root / 'web/index.html')
    alphabet, glyph = _read(root / 'web/templates/alphabet.html').split('  <dialog', 1)
    docs = _read(root / 'web/templates/docs.html')
    workshop = PAGE_CONTENT.search(template)[1]
    page = _route(_without_page_content(template, workshop + alphabet + docs), 'offline')
    page = page.replace(GLYPH_MARKER, '  <dialog' + glyph)
    page = page.replace('id="install-open"', 'id="install-open" hidden')
    page = page.replace('<link rel="manifest" href="./manifest.webmanifest">', '')

    for name in ('index', 'alphabet', 'docs', *DOCUMENTS):
        if name == 'index':
            page = page.replace('href="./index.html"', 'href="#write"')
            continue
        # Standalone document routes put heading anchors after a slash.
        page = page.replace(f'href="./{name}.html#', f'href="#{name}/')
        page = page.replace(f'href="./{name}.html"', f'href="#{name}"')

    for stylesheet in ('portfolio.css', 'site.css'):
        css = _read(site / stylesheet)
        css = re.sub(r'url\("\./(assets/[^"]+)"\)', lambda match: f'url("{_data_url(site / match[1])}")', css)
        page = page.replace(f'<link rel="stylesheet" href="./{stylesheet}">', f'<style>\n{css}\n</style>')
    page = page.replace('./assets/enter.svg', _data_url(site / 'assets/enter.svg'))

    modules = []
    for name in MODULES:
        source = _read(site / name)
        modules.append(re.sub(r'^import .*?;\n|^export ', '', source, flags=re.M))
    scripts = [
        '<script>' + _script_text(_read(site / 'assets/marked.umd.js')) + '</script>',
        '<script type="module">\n' + _script_text('\n'.join(modules)) + '</script>',
    ]
    page = page.replace(MODULE_TAG, '\n'.join(scripts))
    runtime = {path.name: _base64(path) for path in sorted((site / 'runtime').iterdir())}
    payload = {
        'documents': {name: _read(root / filename) for name, filename in DOCUMENTS.items()},
        'images': {f'imgs/{path.name}': _data_url(path) for path in sorted((site / 'imgs').glob('*.svg'))},
    }
    licenses = '\n\n'.join(_read(path) for path in sorted((site / 'assets').glob('*-LICENSE.*')))
    page = page.replace('<body>', '<body>\n' + '\n'.join((
        '<script type="application/json" id="offline-python">' + _script_text(json.dumps(runtime)) + '</script>',
        '<script type="application/json" id="offline-docs">' + _script_text(json.dumps(payload)) + '</script>',
        '<script type="text/plain" id="licenses">' + _script_text(licenses) + '</script>',
    )))
    offline = site / 'offline'
    offline.mkdir()
    (offline / 'index.html').write_text(page, encoding='utf-8')
