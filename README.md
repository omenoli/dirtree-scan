# dirtree-scan

Pruned directory tree lister for quick filesystem audits. It walks a root, skips ignore globs, stops at a depth limit, and can filter large files before printing. An optional SQLite index keeps the last scan for later queries.

## Quick start

```sh
python dirtree.py . --depth 2 --ignore .git --ignore node_modules
```

Example output:

```text
/home/you/project
  src/
    dirtree.py  6.4 KB
    tree_store.py  3.1 KB
  tests/
    test_dirtree.py  2.8 KB
    test_tree_store.py  1.9 KB
  README.md  2.3 KB
```

Add `--db scan.sqlite3` to write the same scan to SQLite. Add `--json` to emit machine-readable entries.

## What it does

- Resolves the root before walking so relative paths are stable.
- Skips names that match any ignore glob; `.git`, `__pycache__`, and `node_modules` are skipped by default.
- Limits recursion with `--depth`, where direct children are depth 1.
- Drops files larger than `--max-size` without dropping their parent directory.
- Sorts directories and files by name inside each directory.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `root` | `.` | Directory to scan |
| `--depth` | `3` | Maximum depth to visit |
| `--ignore` | built-ins | Additional glob name to skip; repeatable |
| `--max-size` | none | File size ceiling, e.g. `512k`, `4m` |
| `--db` | none | Write scan rows to a SQLite file |
| `--json` | off | Print entries as JSON instead of text |

Exit code `2` means the root was missing, not a directory, or a limit was invalid.

## SQLite index

`--db` creates `scans` and `entries` tables. The schema is applied with `CREATE TABLE IF NOT EXISTS`, so the same database can hold many scans. Query the newest scan with:

```sql
SELECT path, size FROM entries
WHERE scan_id = (SELECT MAX(id) FROM scans) AND is_dir = 0
ORDER BY size DESC LIMIT 10;
```

## Development

Run the tests and syntax check from the project root:

```sh
python -m unittest discover -s tests
python -m py_compile dirtree.py tree_store.py
```

The project uses only the Python standard library.

## Limitations

Symlinks are followed only as far as `pathlib` reports them during a normal walk. Permission errors are skipped silently. The SQLite file is an index, not a backup, and is safe to delete.
