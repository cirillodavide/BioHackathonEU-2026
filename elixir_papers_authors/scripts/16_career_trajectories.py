"""Career trajectories of the first and last authors, women and men, with the November scripts.

Step 16 of the November work (12 Nov, career_trajectories). From the
publication lists and career indicators (step 15) and the gender of every
authorship (step 14), career_trajectories.py made the tables and figures of
career stages, gaps, first/last-author shares and how fast women and men reach
last authorship; report_pdf.py put them in a PDF report. One of its figures is
on the project slide ("Women become senior authors later": 8 years against 6).
Both scripts survive and run here unchanged, in a folder laid out as in November.

Reads
  inputs/career_trajectories/scripts/career_trajectories.py, report_pdf.py, README.md   the November code
  results/14_authors_gender/elixir_all_authors_openalex_gender.csv          every authorship with gender
  results/15_career_indicators/career_indicators_first_last_corresponding.tsv   the career indicators
  inputs/author_careers/data/author_works_first_last_corresponding.tsv.gz    the publication lists

Writes (in results/16_career_trajectories/, laid out as the November folder)
  scripts/, README.md, data/   the copies the November scripts read
  results/*.csv                the tables (stages, gaps, positions, reaching last authorship, summary)
  results/career_trajectories_figures/*.png   the 14 figures
  results/career_trajectories_report.md, .pdf  the report
  (the counts go to logs/16_career_trajectories.json)

Usage (from elixir_papers_authors/)
  python scripts/16_career_trajectories.py
"""
from common import INPUTS, check_input, copy_into, run_script, step_folder, write_log

STEP = "16_career_trajectories"
SCOPE = "first_last_corresponding"


def main():
    code = INPUTS / "career_trajectories"
    works = INPUTS / "author_careers" / "data" / f"author_works_{SCOPE}.tsv.gz"
    for path in [code / "scripts" / "career_trajectories.py", code / "scripts" / "report_pdf.py",
                 code / "README.md", works]:
        check_input(path)

    # 1. A folder laid out as career_trajectories/ was in November: scripts/, README.md, data/
    folder = step_folder(STEP)
    copy_into(code / "scripts", folder / "scripts")
    copy_into(code / "README.md", folder / "README.md")
    copy_into(step_folder("14_authors_gender") / "elixir_all_authors_openalex_gender.csv",
              folder / "data" / "elixir_all_authors_openalex_gender.csv")
    copy_into(step_folder("15_career_indicators") / f"career_indicators_{SCOPE}.tsv",
              folder / "data" / f"career_indicators_{SCOPE}.tsv")
    copy_into(works, folder / "data" / f"author_works_{SCOPE}.tsv.gz")

    # 2. The two commands of its README
    run_script(["scripts/career_trajectories.py"], folder)
    run_script(["scripts/report_pdf.py"], folder)

    figures = list((folder / "results" / "career_trajectories_figures").glob("*.png"))
    tables = list((folder / "results").glob("*.csv"))
    write_log(STEP, {"figures": len(figures), "tables": len(tables)})


if __name__ == "__main__":
    main()
