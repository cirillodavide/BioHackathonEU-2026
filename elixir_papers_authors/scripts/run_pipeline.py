"""Run the steps that make the final table, in order, with one command.

Not a November step: a runner. From the ELIXIR sheet to the table of every
authorship with all its variables (step 22), through the steps it needs:

  01-11  the November tables, reproduced (papers, authorships, unique authors, affiliations)
  18     academic age without the years of namesakes        (needs OPENALEX_API_KEY)
  19     affiliation history and summaries without them
  20     the age x gender analysis again, compared with November (a check)
  21     10 authors checked against ORCID (a check)
  22     gender of every person, with prenomen (needs a model: config.yaml, gender)
  23     the final table: one row per paper and author, every variable

Steps 12 to 17 run the November analyses on November inputs; the final table
does not need them, and they are not run here.

Every answer of a web API is kept in cache/, so running the pipeline again asks
nothing twice: after a failure, run it again (or with --from <step>) and it goes
on from where it stopped. A step that fails is tried again up to 3 times (the
web APIs drop connections now and then); then the pipeline stops.

Jumping in at the authors (to analyse the data without rebuilding the papers)
  Steps 01-08 find the ELIXIR papers and their authorships in OpenAlex (slow:
  Europe PMC and many OpenAlex lookups). Someone who only wants to analyse the
  authors can start at step 09, the authors extraction, with --start authors.
  It needs, from whoever ran 01-08 (not in git: they name people):
    results/08_final_tables/elixir_works_metadata_openalex.csv   the papers
    results/08_final_tables/elixir_all_authors_openalex.csv      the authorships
    inputs/p29_openalex_authors_fix_gender.tsv                   (step 10) and
    inputs/topic_analysis/                                       (steps 18-23), as listed in inputs/MANIFEST.csv
  and then runs 09 (unique authors), 10, 11 (affiliations), 18-21, 22 (gender) and 23.

The gender step needs a language model, chosen in config/config.yaml (gender):
one served on your cluster (backend hpc; on MareNostrum 5, scripts/mn5/gender.sbatch
starts it and runs the pipeline) or a hosted one with your own credits (backend api).

Usage (from elixir_papers_authors/, with the packages of config/requirements.txt)
  python scripts/run_pipeline.py                 every step, 01 to 23
  python scripts/run_pipeline.py --start authors from the authors extraction (step 09) to the final table
  python scripts/run_pipeline.py --from 18       from step 18 on (01-11 already done)
  python scripts/run_pipeline.py --to 11         only 01 to 11
  python scripts/run_pipeline.py --list          the steps, without running them

The OpenAlex key goes in the environment variable OPENALEX_API_KEY (never in a
file). In PowerShell, when it is saved in the Windows user variables:
  $env:OPENALEX_API_KEY = [Environment]::GetEnvironmentVariable("OPENALEX_API_KEY", "User")
"""
import argparse
import os
import subprocess
import sys
import time

from common import PIECE

# (step, arguments after the script name, needs the OpenAlex key)
STEPS = [
    ("01_fine_papers", [], False),
    ("02_openalex", ["--input", "results/01_fine_papers/elixir_fine_probably_fine.csv", "--out", "results/02_openalex"],
     False),
    ("03_lookups", [], False),
    ("04_full_authors", [], False),
    ("05_hand_papers", [], False),
    ("06_orcids", [], False),
    ("07_preprints", [], False),
    ("08_final_tables", [], False),
    ("09_unique_authors", [], False),
    ("10_first_gender", [], False),
    ("11_affiliations", [], False),
    ("18_academic_age", [], True),
    ("19_affiliations_clean", [], False),
    ("20_topics_age_corrected", [], False),
    ("21_age_orcid_check", [], False),
    ("22_gender", [], False),
    ("23_big_table", [], False),
]
TRIES = 3
# Named starting points: the first step, and the files it needs that earlier steps make
STARTS = {
    "papers": (1, []),
    "authors": (9, ["results/08_final_tables/elixir_works_metadata_openalex.csv",
                    "results/08_final_tables/elixir_all_authors_openalex.csv",
                    "inputs/p29_openalex_authors_fix_gender.tsv",
                    "inputs/topic_analysis/data/elixir_authors_academic_age.csv"]),
}


def number(step):
    """'07_preprints' -> 7."""
    return int(step.split("_")[0])


def main():
    parser = argparse.ArgumentParser(description="Run the steps that make the final table, in order.")
    parser.add_argument("--from", dest="first", type=int, default=1, help="the first step to run (e.g. 18)")
    parser.add_argument("--to", dest="last", type=int, default=99, help="the last step to run (e.g. 11)")
    parser.add_argument("--start", choices=sorted(STARTS),
                        help="a named starting point: papers (step 01) or authors (step 09, the authors extraction)")
    parser.add_argument("--list", action="store_true", help="show the steps and stop")
    args = parser.parse_args()
    if args.start:
        args.first, needed = STARTS[args.start]
        missing = [path for path in needed if not (PIECE / path).exists()]
        if missing and not args.list:
            raise SystemExit(f"--start {args.start} needs these files, made by the earlier steps "
                             f"(ask whoever ran them; they are not in git):\n  " + "\n  ".join(missing))

    chosen = [s for s in STEPS if args.first <= number(s[0]) <= args.last]
    if args.list:
        for step, arguments, needs_key in chosen:
            print(f"  {step} {' '.join(arguments)}{'   (OPENALEX_API_KEY)' if needs_key else ''}")
        return
    for step, _, needs_key in chosen:
        if not (PIECE / "scripts" / f"{step}.py").exists():
            raise SystemExit(f"scripts/{step}.py does not exist")
        if needs_key and not os.environ.get("OPENALEX_API_KEY"):
            raise SystemExit(f"step {step} needs the environment variable OPENALEX_API_KEY (see --help)")

    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PYTHONIOENCODING"] = "utf-8"
    for step, arguments, _ in chosen:
        for attempt in range(1, TRIES + 1):
            started = time.time()
            print(f"=== {step} (try {attempt})", flush=True)
            result = subprocess.run([sys.executable, f"scripts/{step}.py"] + arguments, cwd=PIECE, env=environment)
            if result.returncode == 0:
                print(f"=== {step} done in {time.time() - started:.0f} s", flush=True)
                break
            if attempt == TRIES:
                raise SystemExit(f"step {step} failed {TRIES} times; run again with --from {number(step)}")
            time.sleep(30)
    print("final table: results/23_big_table/elixir_authorships_all_variables.csv")


if __name__ == "__main__":
    main()
