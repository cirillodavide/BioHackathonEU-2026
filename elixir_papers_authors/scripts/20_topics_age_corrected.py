"""The academic age x gender analysis again, with the academic age of step 18.

Correction after November (not a November step). Step 17 runs the topic
analysis of November with the November academic-age table, whose first years
include those of older namesakes (one goes back to 1676). This step runs its
academic-age part twice, in two copies of the November folder that differ only
in that table, with the same Python, so that any difference between them comes
from the correction and not from the computer:
  november/    data/elixir_authors_academic_age.csv as in November
  corrected/   data/elixir_authors_academic_age.csv = results/18_academic_age/elixir_authors_academic_age.csv
and compares their tables and figures.

Reads
  inputs/topic_analysis/                                  the November folder (as step 17)
  results/18_academic_age/elixir_authors_academic_age.csv the corrected academic age

Writes (in results/20_topics_age_corrected/; the counts go to logs/20_topics_age_corrected.json)
  november/, corrected/   the two copies, with their results/ (tables, reports, figures)
  comparison/<table>.csv  the age x gender counts and stats of both runs, side by side, with the difference
  comparison/figures/<role>_<figure>.png   each age x gender figure: November left, corrected right
  comparison/stages.csv   papers per researcher stage (R1-R4, implausible, unknown), by role and run

Rules
  - The commands of the November README for the age analysis, in its order:
    attach_first_author_gender.py, attach_author_academic_age.py and
    compare_topic_age_gender_bip.py, for --role first and --role last.
  - The November scripts join the age to a paper by the author's November
    OpenAlex ID (gender_oa_author_id). An ID that OpenAlex has merged or split
    since November is not in the corrected table, and its papers get the stage
    "unknown"; stages.csv counts them.

Usage (from elixir_papers_authors/)
  python scripts/20_topics_age_corrected.py
  python scripts/20_topics_age_corrected.py --python <the Python of step 17>   to draw as step 17 does
"""
import argparse
import shutil

import pandas as pd
from PIL import Image

from common import INPUTS, check_input, copy_into, read_table, run_script, step_folder, write_log, write_table

STEP = "20_topics_age_corrected"
AGE_TABLE = "data/elixir_authors_academic_age.csv"
COMMANDS = []
for ROLE in ["first", "last"]:
    COMMANDS.append(["scripts/attach_first_author_gender.py", "--role", ROLE])
    COMMANDS.append(["scripts/attach_author_academic_age.py", "--role", ROLE])
    COMMANDS.append(["scripts/compare_topic_age_gender_bip.py", "--role", ROLE])
# What compare_topic_age_gender_bip.py writes, by role (its own paths)
OUTPUTS = {
    "first": {"counts": "results/openalex_age_gender_counts.csv", "stats": "results/openalex_age_gender_stats.csv",
              "figures": "results/figures/age_gender_figures",
              "papers": "results/elixir_works_with_first_author_gender_age.csv"},
    "last": {"counts": "results/openalex_last_author_age_gender_counts.csv",
             "stats": "results/openalex_last_author_age_gender_stats.csv",
             "figures": "results/figures/last_author_age_gender_figures",
             "papers": "results/elixir_works_with_last_author_gender_age.csv"},
}
RUNS = ["november", "corrected"]


def side_by_side(left, right, path):
    """One PNG with two figures next to each other (November left, corrected right)."""
    a = Image.open(left).convert("RGB")
    b = Image.open(right).convert("RGB")
    both = Image.new("RGB", (a.width + b.width, max(a.height, b.height)), "white")
    both.paste(a, (0, 0))
    both.paste(b, (a.width, 0))
    path.parent.mkdir(parents=True, exist_ok=True)
    both.save(path)


def compare_tables(november, corrected):
    """The two tables on their stage and gender, with corrected - november for every number."""
    keys = ["stage", "gender"]
    both = november.merge(corrected, on=keys, how="outer", suffixes=("_november", "_corrected")).fillna("")
    for name in november.columns:
        if name in keys:
            continue
        a = pd.to_numeric(both[name + "_november"], errors="coerce")
        b = pd.to_numeric(both[name + "_corrected"], errors="coerce")
        both[name + "_difference"] = (b - a).round(10)
    columns = keys[:]
    for name in november.columns:
        if name not in keys:
            columns += [name + "_november", name + "_corrected", name + "_difference"]
    return both[columns]


def main():
    parser = argparse.ArgumentParser(description="The academic age x gender analysis with the corrected age.")
    parser.add_argument("--python", help="the Python to run the November scripts with")
    args = parser.parse_args()

    code = INPUTS / "topic_analysis"
    for path in sorted(code.rglob("*")):
        if path.is_file():
            check_input(path)
    corrected_age = step_folder("18_academic_age") / "elixir_authors_academic_age.csv"
    if not corrected_age.exists():
        raise SystemExit(f"{corrected_age} not found: run scripts/18_academic_age.py first")

    # 1. Two copies of the November folder; the second with the corrected academic age
    out = step_folder(STEP)
    for run in RUNS:
        if (out / run).exists():
            shutil.rmtree(out / run)  # the November scripts add to results/: start from a clean copy
        copy_into(code, out / run)
    copy_into(corrected_age, out / "corrected" / AGE_TABLE)

    # 2. The age commands of the November README in each
    for run in RUNS:
        for command in COMMANDS:
            run_script(command, out / run, python=args.python)

    # 3. Tables, stages and figures side by side
    counts = {}
    stages = []
    figures = 0
    for role in ["first", "last"]:
        for kind in ["counts", "stats"]:
            november = read_table(out / "november" / OUTPUTS[role][kind])
            corrected = read_table(out / "corrected" / OUTPUTS[role][kind])
            table = compare_tables(november, corrected)
            write_table(table, out / "comparison" / f"{role}_author_age_gender_{kind}.csv")
        for run in RUNS:
            papers = read_table(out / run / OUTPUTS[role]["papers"])
            for stage, n in papers["researcher_stage"].value_counts().sort_index().items():
                stages.append({"role": role, "run": run, "researcher_stage": stage, "n_papers": n})
        for figure in sorted((out / "november" / OUTPUTS[role]["figures"]).glob("*.png")):
            other = out / "corrected" / OUTPUTS[role]["figures"] / figure.name
            if other.exists():
                side_by_side(figure, other, out / "comparison" / "figures" / f"{role}_{figure.name}")
                figures += 1
    stages = pd.DataFrame(stages).pivot_table(index=["role", "researcher_stage"], columns="run", values="n_papers",
                                              fill_value=0).reset_index()
    stages["difference"] = stages["corrected"] - stages["november"]
    write_table(stages[["role", "researcher_stage", "november", "corrected", "difference"]],
                out / "comparison" / "stages.csv")

    for _, row in stages.iterrows():
        counts[f"{row['role']}_{row['researcher_stage']}"] = f"{int(row['november'])} -> {int(row['corrected'])}"
    counts["figures_compared"] = figures
    write_log(STEP, counts)


if __name__ == "__main__":
    main()
