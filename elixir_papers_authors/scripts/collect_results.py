"""Gather the results of all the steps in one folder, all_results/, ordered by kind.

Not a November step: a tool. Each step writes into its own folder,
results/<step>/, and steps 16 and 17 also keep there the copies of the November
scripts and data they ran. This tool copies only the results (final tables,
figures and reports) into all_results/, ordered by kind, and writes an index
saying which step made each file and whether it is the same as in November.
Run it after the steps.

Reads
  results/<step>/...           the outputs of the steps
  tests/november/<step>/...    the November files, to say whether each result is the same

Writes
  all_results/tables/                 the tables of the data (steps 1 and 8 to 15)
  all_results/career_trajectories/    tables, figures and report of step 16
  all_results/topics/                 tables, figures and reports of step 17
  all_results/slide/                  the four figures of the project slide
  all_results/README.md               the index: file, step, same as November?

Usage (from elixir_papers_authors/)
  python scripts/collect_results.py
"""
import pathlib
import shutil
import sys

from common import NOVEMBER, PIECE, step_folder

sys.path.insert(0, str(PIECE / "tests"))
from same_as_november import compare  # noqa: E402

ALL_RESULTS = PIECE / "all_results"

# (step, file inside results/<step>/, where it goes in all_results/)
TABLES = [
    ("01_fine_papers", "elixir_fine_probably_fine.csv"),
    ("08_final_tables", "elixir_works_metadata_openalex.csv"),
    ("09_unique_authors", "elixir_unique_authors.csv"),
    ("10_first_gender", "elixir_all_authors_openalex.csv"),
    ("11_affiliations", "elixir_author_affiliation_history.csv"),
    ("11_affiliations", "elixir_author_affiliation_summary.csv"),
    ("11_affiliations", "elixir_author_affiliation_summary_fullcareer.csv"),
    ("12_bip", "elixir_works_metadata_openalex_bip.csv"),
    ("12_bip", "elixir_works_metadata_openalex_bip_extra.csv"),
    ("13_gender", "elixir_unique_authors_dedup_countries.csv"),
    ("13_gender", "elixir_all_authors_openalex_gender.tsv"),
    ("13_gender", "review_gender.tsv"),
    ("14_authors_gender", "elixir_all_authors_openalex_gender.csv"),
    ("15_career_indicators", "career_indicators_first_last_corresponding.tsv"),
]
SLIDE = [
    ("16_career_trajectories", "results/career_trajectories_figures/reaching_last_authorship_first_authors.png",
     "women_become_senior_authors_later.png"),
    ("17_topics", "results/figures/topic_comparison_figures/forest_pct_cc_top10.png",
     "elixir_papers_are_highly_cited.png"),
    ("17_topics", "results/figures/topic_last_author_gender_figures/share_by_topic.png",
     "few_women_lead_elixir_papers.png"),
    ("17_topics", "results/figures/topic_gender_figures/bars_pct_cc_top10.png",
     "papers_led_by_women_are_cited_as_much.png"),
]


def copy(step, name, destination, index):
    """Copy results/<step>/<name> to all_results/<destination> and add a row to the index."""
    source = step_folder(step) / name
    target = ALL_RESULTS / destination
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    if (NOVEMBER / step / name).exists():
        verdict, _ = compare(step, name)
    else:
        verdict = "no November copy"
    index.append((destination, step, verdict))


def copy_analysis(step, destination_folder, index):
    """Copy the results/ of an analysis step (tables, figures, reports), not its scripts and data."""
    outputs = step_folder(step) / "results"
    for path in sorted(outputs.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(outputs)
        if relative.parts[0] in ("cache", "topic_comparison_samples"):
            continue  # inputs the analysis keeps in results/, not results
        copy(step, "results/" + relative.as_posix(), destination_folder + "/" + relative.as_posix(), index)


def main():
    if ALL_RESULTS.exists():
        shutil.rmtree(ALL_RESULTS)  # made again from results/ every time
    index = []
    for step, name in TABLES:
        copy(step, name, "tables/" + name, index)
    copy_analysis("16_career_trajectories", "career_trajectories", index)
    copy_analysis("17_topics", "topics", index)
    for step, name, new_name in SLIDE:
        copy(step, name, "slide/" + new_name, index)

    lines = ["# all_results: every result of the reproduction, in one place", "",
             "Made by `scripts/collect_results.py` from `results/<step>/` (copies; run it again after the steps).",
             "`same as November` is what `tests/same_as_november.py` says: identical, same picture (figures",
             "drawn on another computer, ≤ 0.05% of pixels differ), differs (see steps.md for why).", "",
             "| File | Made by step | Same as November |", "|---|---|---|"]
    for destination, step, verdict in index:
        lines.append(f"| `{destination}` | `{step}` | {verdict} |")
    (ALL_RESULTS / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    counts = {}
    for destination, step, verdict in index:
        counts[verdict] = counts.get(verdict, 0) + 1
    print(f"{len(index)} files in all_results/: {counts}")


if __name__ == "__main__":
    main()
