# linecount-cli

A small line counter for source trees. I built it while learning how to combine pathlib walking, simple text classification, and a SQLite history in one Python CLI.

## What it does

- Scans a file or directory for the extensions you pass with `--ext`.
- Counts code, comment, and blank lines per file.
- Treats `#` as a comment for Python and shell files, and `//` or `/*` for a few common languages.
- Stores every run in SQLite unless you pass `--no-save`.
- Prints either a fixed-width table or JSON with `--json`.

## Usage

```sh
python -m linecount src/ --ext py,sh
```

Sample output:

```text
file                                         code  comment  blank
src/linecount/counter.py                       71        1     14
src/linecount/cli.py                           42        1     12
total                                         113        2     26
saved run 1 to linecount.sqlite3
```

To keep the output machine-readable:

```sh
python -m linecount . --ext py --json --no-save
```

## Edge cases

- Unknown extensions are ignored, so an empty result is normal.
- A line with only whitespace counts as blank.
- Inline comments stay in the code count; only lines that start with a comment marker are comments.
- Missing paths return an empty report rather than an error.
- The SQLite file is created next to the command if `--db` is not set.

## Tests

```sh
python -m unittest discover -s tests
```

The store keeps one row per run and one row per file, so you can compare totals later without rescanning the tree.
