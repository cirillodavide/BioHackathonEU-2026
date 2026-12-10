"""Gender of every person, with the November scripts of MareNostrum 5.

Step 13 of the November work (path B). On 10-11 Nov, in the gender folder on
MN5 (b4w_biohackathon_2024): dedup_elixir_authors.py made one row per person
from the unique authors table, with the affiliation countries of the authors
table; the gender tool (prenomen with Qwen3.6-27B-FP8 on 4 GPUs) ran twice on
it (run 1 names only, run 2 names and countries); link_gender_to_authorships.py
put the gender of each person on every authorship and listed the persons to
review. Both scripts survive and run here unchanged: only their file paths
(module constants, which pointed at /gpfs) are pointed at inputs/ and
results/ after importing them. The gender tool needs the GPUs: its two
November outputs are inputs.

As in November, both scripts read the EARLIER authors table (22,091
authorships, def_inputs/), not the final one of step 10 (22,142), and the
unique authors table of Drive (11,852 rows; the one step 9 reproduces).

Reads
  inputs/gender_folder/dedup_elixir_authors.py, link_gender_to_authorships.py   the November code
  inputs/gender_folder/elixir_unique_authors.csv                     unique authors (Drive, 10 Nov)
  inputs/def_inputs/elixir_all_authors_openalex.csv                  the earlier authors table
  inputs/gender_folder/biohack26/results/elixir_unique_authors_dedup_gender.tsv            run 1
  inputs/gender_folder/biohack26/results/elixir_unique_authors_dedup_countries_gender.tsv  run 2

Writes (in results/13_gender/; the counts go to logs/13_gender.json)
  elixir_unique_authors_dedup_countries.csv   one row per person, with countries (input of run 2)
  elixir_all_authors_openalex_gender.tsv      every authorship with the gender of its person
  review_gender.tsv                           the persons to check by hand (never checked in November)

Rules
  - The November scripts decide everything (see their docstrings); this step
    only gives them their files.

Usage (from elixir_papers_authors/)
  python scripts/13_gender.py
"""
import sys

from common import INPUTS, check_input, read_table, step_folder, write_log

STEP = "13_gender"
FOLDER = INPUTS / "gender_folder"
AUTHORSHIPS = INPUTS / "def_inputs" / "elixir_all_authors_openalex.csv"


def main():
    # 1. Check that every file is the copy listed in inputs/MANIFEST.csv
    check_input(AUTHORSHIPS)
    for path in sorted(FOLDER.rglob("*")):
        if path.is_file():
            check_input(path)
    out = step_folder(STEP)
    out.mkdir(parents=True, exist_ok=True)

    # 2. Import the two November scripts from inputs/gender_folder/ (importing does not run them)
    sys.dont_write_bytecode = True  # do not leave __pycache__ inside inputs/
    sys.path.insert(0, str(FOLDER))
    import dedup_elixir_authors
    import link_gender_to_authorships

    # 3. One row per person, with countries: point its file paths at inputs/ and results/, then run it
    dedup_elixir_authors.SOURCE = FOLDER / "elixir_unique_authors.csv"
    dedup_elixir_authors.METADATA = AUTHORSHIPS
    dedup_elixir_authors.TARGET = out / "elixir_unique_authors_dedup_countries.csv"
    dedup_elixir_authors.main()

    # 4. The gender tool ran on that file on MN5 (GPU): its outputs are inputs/gender_folder/biohack26/results/

    # 5. Gender of every authorship and the review list: the same for link_gender_to_authorships.py
    results = FOLDER / "biohack26" / "results"
    link_gender_to_authorships.RESULTS = results
    link_gender_to_authorships.PEOPLE = results / "elixir_unique_authors_dedup_countries_gender.tsv"
    link_gender_to_authorships.FIRST_RUN = results / "elixir_unique_authors_dedup_gender.tsv"
    link_gender_to_authorships.AUTHORSHIPS = AUTHORSHIPS
    link_gender_to_authorships.LINKED = out / "elixir_all_authors_openalex_gender.tsv"
    link_gender_to_authorships.REVIEW = out / "review_gender.tsv"
    link_gender_to_authorships.main()

    persons = read_table(out / "elixir_unique_authors_dedup_countries.csv")
    linked = read_table(out / "elixir_all_authors_openalex_gender.tsv")
    with_gender = linked[linked["gender"] != ""]
    write_log(STEP, {"persons": len(persons), "authorships": len(linked),
                     "authorships_with_gender": len(with_gender),
                     "to_review": len(read_table(out / "review_gender.tsv"))})


if __name__ == "__main__":
    main()
