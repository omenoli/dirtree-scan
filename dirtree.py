"""
List directory trees with depth, size, and ignore filters.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Iterable, Sequence

import tree_store

DEFAULT_IGNORES = ('.git', '__pycache__', 'node_modules')


@dataclass(frozen=True)
class Entry:
    path: str
    depth: int
    size: int
    is_dir: bool


def parse_size(value: str) -> int:
    text = value.strip().lower()
    if not text:
        raise argparse.ArgumentTypeError('size cannot be empty')
    units = {'b': 1, 'k': 1024, 'm': 1024 ** 2, 'g': 1024 ** 3}
    suffix = text[-1]
    if suffix in units:
        number, multiplier = text[:-1], units[suffix]
    else:
        number, multiplier = text, 1
    try:
        amount = int(number)
    except ValueError:
        raise argparse.ArgumentTypeError(f'invalid size: {value}') from None
    if amount < 0:
        raise argparse.ArgumentTypeError('size cannot be negative')
    return amount * multiplier


def ignored(name: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch(name, pattern) for pattern in patterns)


def human_size(size: int) -> str:
    if size < 1024:
        return f'{size} B'
    value = float(size)
    for unit in ('KB', 'MB', 'GB', 'TB'):
        value /= 1024
        if value < 1024:
            return f'{value:.1f} {unit}'
    return f'{value:.1f} PB'


def walk(root: Path, depth: int, ignores: Sequence[str], max_size: int | None = None) -> list[Entry]:
    root = root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    if depth < 1:
        raise ValueError('depth must be at least 1')
    entries: list[Entry] = []

    def visit(directory: Path, current_depth: int) -> None:
        try:
            children = sorted(directory.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
        except OSError:
            return
        for child in children:
            if ignored(child.name, ignores):
                continue
            try:
                stat = child.stat()
                is_dir = child.is_dir()
            except OSError:
                continue
            size = 0 if is_dir else stat.st_size
            if not is_dir and max_size is not None and size > max_size:
                continue
            entries.append(Entry(child.relative_to(root).as_posix(), current_depth, size, is_dir))
            if is_dir and current_depth < depth:
                visit(child, current_depth + 1)

    visit(root, 1)
    return entries


def render(entries: Iterable[Entry]) -> str:
    lines: list[str] = []
    for entry in entries:
        name = entry.path.rsplit('/', 1)[-1]
        indent = '  ' * (entry.depth - 1)
        if entry.is_dir:
            lines.append(f'{indent}{name}/')
        else:
            lines.append(f'{indent}{name}  {human_size(entry.size)}')
    return '\n'.join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='dirtree', description='Print a pruned directory tree.')
    parser.add_argument('root', nargs='?', default='.')
    parser.add_argument('--depth', type=int, default=3, help='maximum directory depth')
    parser.add_argument('--ignore', action='append', default=None, help='glob name to skip; repeatable')
    parser.add_argument('--max-size', type=parse_size, default=None, help='skip files larger than this size')
    parser.add_argument('--db', type=Path, default=None, help='write the scan to a SQLite database')
    parser.add_argument('--json', action='store_true', help='print entries as JSON')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ignores = DEFAULT_IGNORES + tuple(args.ignore or ())
    try:
        entries = walk(Path(args.root), args.depth, ignores, args.max_size)
    except (OSError, ValueError) as exc:
        print(f'dirtree: {exc}', file=sys.stderr)
        return 2
    if args.db is not None:
        tree_store.save_scan(args.db, Path(args.root).resolve(), entries)
    if args.json:
        print(json.dumps([entry.__dict__ for entry in entries], indent=2))
    else:
        print(Path(args.root).resolve())
        print(render(entries))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
