"""Record the files of inputs/ in inputs/MANIFEST.csv with their sha256.

Run it after copying a file into inputs/. Files already listed keep their
origin and notes; their sha256 and date are updated when the file changed.
New files get an empty origin: fill it in by hand (where the copy comes from).

Reads
  inputs/**            every file except the manifest itself
Writes
  inputs/MANIFEST.csv  file, origin, date, sha256, notes

Usage
  python scripts/update_manifest.py
"""
import csv
import datetime

from common import INPUTS, MANIFEST, MANIFEST_COLUMNS, read_manifest, sha256


def files_in_inputs():
    """Every file of inputs/ (and its subfolders) except the manifest, sorted."""
    files = []
    for path in INPUTS.rglob("*"):
        if path.is_file() and path != MANIFEST:
            files.append(path)
    return sorted(files)


def main():
    listed = read_manifest()
    today = datetime.date.today().isoformat()
    rows = []
    new = []
    changed = []
    for path in files_in_inputs():
        name = path.relative_to(INPUTS).as_posix()
        digest = sha256(path)
        if name not in listed:
            rows.append({"file": name, "origin": "", "date": today, "sha256": digest, "notes": ""})
            new.append(name)
            continue
        row = dict(listed[name])
        if row["sha256"] != digest:
            row["sha256"] = digest
            row["date"] = today
            changed.append(name)
        rows.append(row)

    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"{len(rows)} files in inputs/MANIFEST.csv")
    for name in new:
        print(f"  new: {name} (fill in its origin)")
    for name in changed:
        print(f"  changed: {name}")
    still_there = []
    for row in rows:
        still_there.append(row["file"])
    for name in sorted(listed):
        if name not in still_there:
            print(f"  no longer in inputs/: {name}")


if __name__ == "__main__":
    main()
