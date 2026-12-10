"""ELIXIR against OpenAlex by topic, gender and academic age, with the November scripts.

Step 17 of the November work (11-12 Nov, topic_analysis in the team repo,
branch topics-comparison). For the five most frequent OpenAlex topics of the
ELIXIR papers it compares the BIP! indicators of ELIXIR with 500 random OpenAlex
samples of the same topic and years, then splits the ELIXIR papers by the gender
(and academic age) of their first and of their last author. Three of its figures
are on the project slide ("ELIXIR papers are highly cited", "Few women lead
ELIXIR papers", "...but papers led by women are cited just as much"). The
scripts survive and run here unchanged, in a folder laid out as in November,
with the commands of its README.

Reads
  inputs/topic_analysis/scripts/*.py, README.md            the November code
  inputs/topic_analysis/data/                              the 4 tables it read (BIP! table of 1,331
                                                           rows, works, persons with gender, academic age)
  inputs/topic_analysis/results/cache/bip_scores.jsonl     BIP! answers saved in November
  inputs/topic_analysis/results/topic_comparison_samples/  the random OpenAlex samples saved in November

Writes (in results/17_topics/, laid out as the November folder)
  scripts/, data/, README.md   the copies the November scripts read
  results/*.csv, results/reports/*.md, results/figures/**/*.png   the tables, reports and figures
  (the counts go to logs/17_topics.json)

Rules
  - The commands of the November README, in its order. The comparison uses
    --reuse-samples: the samples are drawn at random from OpenAlex, so the
    November ones are reused instead of drawing new ones.
  - Then the two gender comparisons and the first-author age comparison again
    with --skip-plots. The README does not say so, but the November reports were
    written that way: with --skip-plots a report lists the figures already made
    in alphabetical order, and the November reports have that order.
  - In November the figures of topics and gender were drawn with matplotlib
    3.11.0: run this step with that Python (--python) to draw them the same way.
    Without it the tables and reports are the same, the figures look slightly
    different (fonts, anti-aliasing).

Usage (from elixir_papers_authors/)
  python3 -m venv --copies .venv-topics && rm -f .venv-topics/lib64                     (once)
  .venv-topics/bin/pip install -r config/requirements_topics.txt                         (once)
  python scripts/17_topics.py --python .venv-topics/bin/python
"""
import argparse

from common import INPUTS, check_input, copy_into, run_script, step_folder, write_log

STEP = "17_topics"
COMMANDS = [
    ["scripts/count_topics.py"],
    ["scripts/compare_topic_bip_openalex.py", "--reuse-samples"],
    ["scripts/attach_first_author_gender.py", "--role", "first"],
    ["scripts/compare_topic_gender_bip.py", "--role", "first", "--top", "5"],
    ["scripts/attach_first_author_gender.py", "--role", "last"],
    ["scripts/compare_topic_gender_bip.py", "--role", "last", "--top", "5"],
    ["scripts/attach_author_academic_age.py", "--role", "first"],
    ["scripts/compare_topic_age_gender_bip.py", "--role", "first"],
    ["scripts/attach_author_academic_age.py", "--role", "last"],
    ["scripts/compare_topic_age_gender_bip.py", "--role", "last"],
    # the reports again, from the figures already made (as the November reports were written)
    ["scripts/compare_topic_gender_bip.py", "--role", "first", "--top", "5", "--skip-plots"],
    ["scripts/compare_topic_gender_bip.py", "--role", "last", "--top", "5", "--skip-plots"],
    ["scripts/compare_topic_age_gender_bip.py", "--role", "first", "--skip-plots"],
]


def main():
    parser = argparse.ArgumentParser(description="ELIXIR against OpenAlex by topic, gender and age.")
    parser.add_argument("--python", help="the Python to run the November scripts with (e.g. .venv-topics/bin/python)")
    args = parser.parse_args()

    code = INPUTS / "topic_analysis"
    for path in sorted(code.rglob("*")):
        if path.is_file():
            check_input(path)

    # 1. A folder laid out as topic_analysis/ was in November
    folder = step_folder(STEP)
    copy_into(code, folder)

    # 2. The commands of its README, in order
    for command in COMMANDS:
        run_script(command, folder, python=args.python)

    figures = list((folder / "results" / "figures").rglob("*.png"))
    tables = list((folder / "results").glob("*.csv"))
    write_log(STEP, {"figures": len(figures), "tables": len(tables)})


if __name__ == "__main__":
    main()
