"""Check that each step gives the same tables as in November.

Not a November step: it only checks the reproduction. For every November file
in tests/november/<step>/ (and its subfolders), it compares the file with the
same path in results/<step>/ and prints whether they are identical, or where
they differ.

Reads
  tests/november/<step>/<path>   the November tables, figures and reports of that step
  results/<step>/<path>          ours, with the same path

Rules
  - Tables (.csv, .tsv): read as text, so "2017.0" and "2017" are different;
    rows are compared in order, columns by name. identical: the same columns in
    the same order, the same number of rows and every cell equal.
  - Figures (.png): identical when every pixel is the same; "same picture" when
    the size is the same and fewer than 0.05% of the pixels change clearly (by
    more than 40 of 255): only the anti-aliasing of a few edges differs, as when
    the same figure is drawn on another computer.
  - Anything else (reports .md): identical when the text is the same, apart from
    a line that only says when the report was generated ("_Generated <date>_").
  - It ends with an error when a file differs or is not made yet.

Usage (from elixir_papers_authors/)
  python tests/same_as_november.py                    every step
  python tests/same_as_november.py 01_fine_papers     one step
"""
import argparse
import pathlib
import sys

from PIL import Image, ImageChops

# The shared code is in scripts/; this file is in tests/
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
from common import NOVEMBER, read_table, step_folder  # noqa: E402


def compare_figures(ours_path, november_path):
    """'identical' when every pixel is the same, else 'differs'."""
    ours = Image.open(ours_path).convert("RGB")
    november = Image.open(november_path).convert("RGB")
    if ours.size != november.size:
        return "differs", [f"size: ours {ours.size}, November {november.size}"]
    difference = ImageChops.difference(ours, november)
    if difference.getbbox() is None:
        return "identical", []
    # How many pixels change clearly (by more than 40 of 255, in grey)?
    counts = difference.convert("L").histogram()  # counts[v] = pixels that change by v
    clear_changes = 0
    for change in range(41, 256):
        clear_changes += counts[change]
    share = clear_changes / (ours.size[0] * ours.size[1]) * 100
    if share < 0.05:
        return "same picture", [f"{clear_changes} pixels change clearly ({share:.4f}%)"]
    return "differs", [f"{clear_changes} pixels change clearly ({share:.4f}%)"]


def without_date_lines(lines):
    """The lines of a report, without the one that says when it was generated."""
    kept = []
    for line in lines:
        if not line.startswith("_Generated "):
            kept.append(line)
    return kept


def compare_texts(ours_path, november_path):
    """'identical' when the text is the same, else 'differs' with the first different line."""
    ours = without_date_lines(ours_path.read_text(encoding="utf-8").splitlines())
    november = without_date_lines(november_path.read_text(encoding="utf-8").splitlines())
    if ours == november:
        return "identical", []
    for i in range(min(len(ours), len(november))):
        if ours[i] != november[i]:
            return "differs", [f"line {i + 1}: ours={ours[i][:60]!r} November={november[i][:60]!r}"]
    return "differs", [f"lines: ours {len(ours)}, November {len(november)}"]


def compare(step, name):
    """'identical', 'not made yet' or 'differs', and up to 10 examples of what differs."""
    ours_path = step_folder(step) / name
    november_path = NOVEMBER / step / name
    if not ours_path.exists():
        return "not made yet", []
    if november_path.suffix == ".png":
        return compare_figures(ours_path, november_path)
    if november_path.suffix not in (".csv", ".tsv", ".gz"):
        return compare_texts(ours_path, november_path)
    november = read_table(november_path)
    ours = read_table(ours_path)
    problems = []

    # Same columns, in the same order?
    if list(ours.columns) != list(november.columns):
        only_november = []
        only_ours = []
        for column in november.columns:
            if column not in ours.columns:
                only_november.append(column)
        for column in ours.columns:
            if column not in november.columns:
                only_ours.append(column)
        problems.append(f"columns only in November: {only_november}; only in ours: {only_ours}")

    # Same number of rows?
    if len(ours) != len(november):
        problems.append(f"rows: ours {len(ours)}, November {len(november)}")

    # Same cells? (rows in order, for the columns both tables have)
    rows_to_compare = min(len(ours), len(november))
    for column in november.columns:
        if column not in ours.columns:
            continue
        ours_values = ours[column].tolist()
        november_values = november[column].tolist()
        for i in range(rows_to_compare):
            ours_value = ours_values[i]
            november_value = november_values[i]
            if ours_value != november_value:
                problems.append(f"{column}, row {i + 1}: ours={ours_value[:50]!r} November={november_value[:50]!r}")

    if problems:
        return "differs", problems[:10]
    return "identical", []


def main():
    parser = argparse.ArgumentParser(description="Check that each step gives the November tables.")
    parser.add_argument("steps", nargs="*", help="steps to check (default: every step in tests/november/)")
    args = parser.parse_args()
    steps = args.steps
    if not steps:
        steps = []
        for path in sorted(NOVEMBER.iterdir()):
            if path.is_dir():
                steps.append(path.name)

    all_identical = True
    for step in steps:
        for path in sorted((NOVEMBER / step).rglob("*")):
            if not path.is_file():
                continue
            name = path.relative_to(NOVEMBER / step).as_posix()  # e.g. results/figures/a.png
            verdict, problems = compare(step, name)
            if verdict not in ("identical", "same picture"):
                all_identical = False
            print(f"{step}/{name}: {verdict}")
            for line in problems:
                print(f"    {line}")
    if all_identical:
        sys.exit(0)
    sys.exit(1)


if __name__ == "__main__":
    main()
