"""Prepare a static deployment and an offline download for Y Code."""

import argparse
from pathlib import Path

from utils.web_app import build_site


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New or empty directory to publish.')
    parser.add_argument('--runtime-archive', type=Path, help='Use a local copy of the pinned Pyodide archive.')
    args = parser.parse_args()
    try:
        build_site(args.output, args.runtime_archive)
    except (OSError, ValueError) as error:
        parser.exit(1, f'[-] {error}\n')
    print(f'[+] Built {args.output}')


if __name__ == '__main__':
    main()
