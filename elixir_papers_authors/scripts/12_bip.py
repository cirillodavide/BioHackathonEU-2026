"""Attach the BIP! DB v23 indicators to the works table, with the November script.

Step 12 of the November work (path B). openalex_bip.py of the group repo gave
each row of the works table the BIP! indicators of its paper: from the path A
results (bip_join.py on BIP! DB v23, filtered to the ELIXIR identifiers on MN5),
and, for papers path A did not match, from the filtered BIP! files by the
OpenAlex DOI. It survives, so it runs here unchanged, with the files it read in
November copied to inputs/group_repo/ in the layout it expects.

In November this step read an EARLIER version of the works table (1,326 rows,
48 columns, from def_inputs/), not the final table of step 8 (1,332 rows). To
reproduce November, it reads that same earlier version; the result has the
same 1,326 rows. This is one of the November mistakes (see lineage.html).

Reads
  inputs/def_inputs/elixir_works_metadata_openalex.csv     the works table November used
  inputs/group_repo/scripts/openalex_bip.py (+ bip_join.py, check_dois.py, dedup_papers.py, fetch_authors.py)
  inputs/group_repo/data/publications_october2026.csv       the sheet as CSV
  inputs/group_repo/results/publications_october2026/       doi_check.tsv, bip_indicators.tsv, bip_extras.tsv
  inputs/group_repo/pip-services/finder/                    filtered BIP! DB v23 files, OpenAlex cache

Writes (in results/12_bip/; the counts go to logs/12_bip.json)
  elixir_works_metadata_openalex_bip.csv         the works table with popularity, influence,
                                                 impulse, citation count and their classes
  elixir_works_metadata_openalex_bip_extra.csv   RAM, FWCI, 3-year FWCI, classes within the topic

Rules
  - The November script decides everything; this step only gives it its inputs:
    the works table as argument, --results, --out, and BIP_SERVICES_DIR for the
    filtered files and the cache.

Usage (from elixir_papers_authors/)
  python scripts/12_bip.py
"""
import os
import subprocess
import sys

from common import INPUTS, check_input, read_table, step_folder, write_log

STEP = "12_bip"
GROUP_REPO = INPUTS / "group_repo"


def main():
    # 1. Check that every file is the copy listed in inputs/MANIFEST.csv
    works = INPUTS / "def_inputs" / "elixir_works_metadata_openalex.csv"
    check_input(works)
    for path in sorted(GROUP_REPO.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            check_input(path)

    # 2. Run the November script as a separate program, exactly as it is, with its inputs
    out = step_folder(STEP)
    out.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment["BIP_SERVICES_DIR"] = str(GROUP_REPO / "pip-services")  # where it finds BIP! DB and the cache
    environment["PYTHONDONTWRITEBYTECODE"] = "1"  # do not leave __pycache__ inside inputs/
    command = [sys.executable, str(GROUP_REPO / "scripts" / "openalex_bip.py"), str(works),
               "--results", str(GROUP_REPO / "results" / "publications_october2026"), "--out", str(out)]
    subprocess.run(command, check=True, env=environment)

    table = read_table(out / "elixir_works_metadata_openalex_bip.csv")
    with_bip = table[table["popularity"] != ""]
    write_log(STEP, {"rows": len(table), "with_bip": len(with_bip),
                     "matched_by": table["matched_by"].value_counts().to_dict()})


if __name__ == "__main__":
    main()
