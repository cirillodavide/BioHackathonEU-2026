"""Career indicators of every first, last or corresponding author, with the November script.

Step 15 of the November work (12 Nov, author_careers on MN5). For the persons
who are first, last or corresponding author of an ELIXIR paper, author_works.py
downloaded every work they published (OpenAlex), orcid_check.py checked their
ORCID, and career_indicators.py computed academic age, active years, gaps,
first- and last-author shares, h-index... per person. The downloads need days of
OpenAlex budget, so their November files are inputs; career_indicators.py runs
here unchanged.

Reads
  inputs/author_careers/scripts/career_indicators.py, common.py           the November code
  inputs/author_careers/data/author_works_first_last_corresponding.tsv.gz  the publication lists (November)
  inputs/author_careers/data/orcid_check_first_last_corresponding.tsv      the ORCID check (November)
  inputs/gender_folder/biohack26/results/elixir_unique_authors_dedup_countries_gender.tsv   the persons

Writes (in results/15_career_indicators/; the counts go to logs/15_career_indicators.json)
  career_indicators_first_last_corresponding.tsv   one row per person with works
  (and copies of the two downloads: the script reads and writes in the same folder)

Rules
  - The November script decides everything; it finds its files through the
    environment variables INPUTS_DIR (the persons) and CAREERS_DIR (downloads
    and output), which pointed at MN5 scratch in November.

Usage (from elixir_papers_authors/)
  python scripts/15_career_indicators.py
"""
from common import INPUTS, PIECE, check_input, copy_into, read_table, run_script, step_folder, write_log

STEP = "15_career_indicators"
SCOPE = "first_last_corresponding"


def main():
    code = INPUTS / "author_careers" / "scripts"
    downloads = INPUTS / "author_careers" / "data"
    persons_folder = INPUTS / "gender_folder" / "biohack26" / "results"
    for path in [code / "career_indicators.py", code / "common.py",
                 downloads / f"author_works_{SCOPE}.tsv.gz", downloads / f"orcid_check_{SCOPE}.tsv",
                 persons_folder / "elixir_unique_authors_dedup_countries_gender.tsv"]:
        check_input(path)

    # The script reads its downloads from, and writes its output to, the same folder (CAREERS_DIR)
    out = step_folder(STEP)
    copy_into(downloads / f"author_works_{SCOPE}.tsv.gz", out / f"author_works_{SCOPE}.tsv.gz")
    copy_into(downloads / f"orcid_check_{SCOPE}.tsv", out / f"orcid_check_{SCOPE}.tsv")
    run_script([str(code / "career_indicators.py"), "--authors", SCOPE], PIECE,
               {"INPUTS_DIR": str(persons_folder), "CAREERS_DIR": str(out)})

    table = read_table(out / f"career_indicators_{SCOPE}.tsv")
    write_log(STEP, {"persons": len(table)})


if __name__ == "__main__":
    main()
