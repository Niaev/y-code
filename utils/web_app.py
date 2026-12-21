"""Package and serve the Python-powered static Y Code app."""

import hashlib
import json
import shutil
import sys
import tarfile
import tempfile
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from os import environ
from pathlib import Path
from threading import Thread
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from utils.web_pages import assemble_offline, assemble_pages

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'
VERSION = '314.0.8'
ARCHIVE_NAME = f'pyodide-{VERSION}.tgz'
ARCHIVE_URL = f'https://registry.npmjs.org/pyodide/-/{ARCHIVE_NAME}'
ARCHIVE_SHA256 = '9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb'
RUNTIME_FILES = (
    'pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'pyodide-lock.json', 'python_stdlib.zip',
)
DOWNLOAD_NAME = 'y-code-desktop.zip'


def _check_archive(path: Path) -> None:
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError(f'Pyodide {VERSION} archive checksum does not match.')


def _runtime_archive(*, allow_download: bool = False) -> Path:
    cache_root = environ.get('XDG_CACHE_HOME') or environ.get('LOCALAPPDATA') or Path.home() / '.cache'
    cache = Path(cache_root) / 'y-code'
    archive = cache / ARCHIVE_NAME
    if not archive.is_file():
        if not allow_download:
            raise ValueError('Run python3 index.py web --setup while online to prepare the offline runtime.')
        cache.mkdir(parents=True, exist_ok=True)
        print(f'[+] Downloading Pyodide {VERSION}.', file=sys.stderr)
        # A cancelled or concurrent download must not leave an incomplete cache entry.
        with tempfile.TemporaryDirectory(dir=cache) as scratch:
            pending = Path(scratch) / ARCHIVE_NAME
            with urlopen(ARCHIVE_URL, timeout=30) as source, pending.open('wb') as target:
                shutil.copyfileobj(source, target)
            _check_archive(pending)
            pending.replace(archive)
    return archive


def _has_bundled_runtime() -> bool:
    return (WEB / 'runtime' / 'y-code-python.zip').is_file()


def prepare_runtime() -> None:
    """Make the browser runtime available for future offline launches."""
    if not _has_bundled_runtime():
        _check_archive(_runtime_archive(allow_download=True))
    print('[+] Offline runtime ready. Run python3 index.py web to launch Y Code.', file=sys.stderr)


def _add_runtime(destination: Path, archive: Path) -> None:
    destination.mkdir()
    with tarfile.open(archive, 'r:gz') as upstream:
        for name in RUNTIME_FILES:
            with upstream.extractfile(f'package/{name}') as source, (destination / name).open('wb') as target:
                shutil.copyfileobj(source, target)
    with ZipFile(destination / 'y-code-python.zip', 'w', ZIP_DEFLATED) as bundle:
        for name in ('__init__', 'alphabet', 'handle_images', 'handle_matrix', 'handle_text', 'web_bridge'):
            module = Path('utils') / f'{name}.py'
            bundle.write(ROOT / module, module.as_posix())


def _offline_download(site: Path) -> None:
    with ZipFile(site / DOWNLOAD_NAME, 'w', ZIP_DEFLATED) as bundle:
        instructions = (
            'Y Code for Windows, macOS and Linux\n\n'
            'Extract this entire archive. With Python 3.10 or newer, open a terminal '
            'in the extracted y-code folder and run:\n\n'
            '    python3 index.py web\n\n'
            'On Windows you can also use: py -3 index.py web\n'
            'Keep the terminal open while using the app. Press Ctrl+C to stop it.\n'
            'The archive includes the browser runtime and works without internet access.\n'
            'You can also open web/offline/index.html directly in your browser.\n'
        )
        bundle.writestr('y-code/START-HERE.txt', instructions)
        bundle.write(ROOT / 'index.py', 'y-code/index.py')
        for source in sorted((ROOT / 'utils').glob('*.py')):
            bundle.write(source, f'y-code/utils/{source.name}')
        for source in sorted(site.rglob('*')):
            if source.is_file() and source.name != DOWNLOAD_NAME:
                bundle.write(source, f'y-code/web/{source.relative_to(site).as_posix()}')


def build_site(destination: Path, archive: Path | None = None, *, download: bool = True) -> None:
    """Write a complete static site into an empty directory."""
    if destination.exists() and any(destination.iterdir()):
        raise ValueError('Choose a new or empty directory for the web build.')
    if destination.resolve().is_relative_to(WEB.resolve()):
        raise ValueError('Choose a build directory outside the web source directory.')
    archive = archive or _runtime_archive(allow_download=True)
    _check_archive(archive)
    shutil.copytree(WEB, destination, dirs_exist_ok=True, ignore=shutil.ignore_patterns('templates'))
    if not (destination / 'runtime').exists():
        _add_runtime(destination / 'runtime', archive)
    assemble_pages(ROOT, destination)
    if download:
        for page in destination.glob('*.html'):
            source = page.read_text(encoding='utf-8').replace('<html lang="en"', '<html lang="en" data-offline-file')
            page.write_text(source, encoding='utf-8')

    # The cached files must all come from one build, including the Python modules.
    digest = hashlib.sha256()
    paths = ['./', './embed/']
    for asset in sorted(destination.rglob('*')):
        if asset.is_file() and asset.name != 'service-worker.js':
            path = asset.relative_to(destination).as_posix()
            paths.append('./' + path)
            digest.update(path.encode('utf-8'))
            digest.update(asset.read_bytes())
    worker = destination / 'service-worker.js'
    source = worker.read_text(encoding='utf-8')
    digest.update(source.encode('utf-8'))
    digest.update(bytes([download]))
    source = source.replace('__BUILD_ID__', digest.hexdigest()[:16]).replace('__ASSETS__', json.dumps(paths))
    worker.write_text(source, encoding='utf-8')

    if download:
        assemble_offline(ROOT, destination)
        _offline_download(destination)
        for page in destination.glob('*.html'):
            source = page.read_text(encoding='utf-8').replace('data-local-download hidden', 'data-local-download')
            page.write_text(source, encoding='utf-8')


class _LocalHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      '.mjs': 'text/javascript', '.wasm': 'application/wasm'}

    def list_directory(self, path):
        self.send_error(404)
        return None

    def log_message(self, format, *args):
        pass


def _open_browser(url: str) -> None:
    try:
        webbrowser.open(url)
    except webbrowser.Error:
        pass


def _serve(site: Path, port: int, open_browser: bool, view: str) -> None:
    handler = partial(_LocalHandler, directory=site)
    with ThreadingHTTPServer(('127.0.0.1', port), handler) as server:
        path = 'alphabet.html' if view == 'alphabet' else f'#{view}'
        url = f'http://127.0.0.1:{server.server_port}/{path}'
        print(f'[+] Y Code is running at {url} (Ctrl+C to stop).', file=sys.stderr)
        if open_browser:
            Thread(target=_open_browser, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def launch(port: int, open_browser: bool, view: str) -> None:
    """Open the website locally with the bundled or previously prepared runtime."""
    if not 0 <= port <= 65535:
        raise ValueError('Choose a port between 0 and 65535.')
    if _has_bundled_runtime():
        _serve(WEB, port, open_browser, view)
    else:
        archive = _runtime_archive()
        with tempfile.TemporaryDirectory(prefix='y-code-web-') as scratch:
            site = Path(scratch)
            build_site(site, archive, download=False)
            _serve(site, port, open_browser, view)
