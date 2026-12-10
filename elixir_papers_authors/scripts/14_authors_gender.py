"""Put the gender of each person on every authorship, with the November script.

Step 14 of the November work (12 Nov). authors_gender.py (the second linker of
authorships to persons) gave every authorship of the authors table the gender of
its person (gender run 2). Its output, elixir_all_authors_openalex_gender.csv,
is the table every analysis read: careers, trajectories, exploratory, Nodes.
The script survives and runs here unchanged.

As in November, it reads the EARLIER authors table (22,091 authorships,
def_inputs/), not the final one (22,142): this is how the analyses lost the six
papers completed by hand (see lineage.html).

Reads
  inputs/authors_gender/scripts/authors_gender.py         the November code
  inputs/def_inputs/elixir_all_authors_openalex.csv        the earlier authors table
  inputs/gender_folder/biohack26/results/elixir_unique_authors_dedup_countries_gender.tsv   gender run 2

Writes (in results/14_authors_gender/; the counts go to logs/14_authors_gender.json)
  elixir_all_authors_openalex_gender.csv   every authorship with the gender of its person

Usage (from elixir_papers_authors/)
  python scripts/14_authors_gender.py
"""
from common import INPUTS, PIECE, check_input, read_table, run_script, step_folder, write_log

STEP = "14_authors_gender"


def main():
    script = INPUTS / "authors_gender" / "scripts" / "authors_gender.py"
    authors = INPUTS / "def_inputs" / "elixir_all_authors_openalex.csv"
    gender = INPUTS / "gender_folder" / "biohack26" / "results" / "elixir_unique_authors_dedup_countries_gender.tsv"
    for path in [script, authors, gender]:
        check_input(path)

    out = step_folder(STEP) / "elixir_all_authors_openalex_gender.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    run_script([str(script), str(authors), "--gender", str(gender), "--out", str(out)], PIECE)

    table = read_table(out)
    with_gender = table[table["gender"] != ""]
    write_log(STEP, {"authorships": len(table), "with_gender": len(with_gender)})


if __name__ == "__main__":
    main()
