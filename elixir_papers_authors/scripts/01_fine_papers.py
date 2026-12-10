"""Keep the Fine/Probably Fine rows of the ELIXIR sheet and add their clean identifiers.

Step 1 of the November work (path B). The ELIXIR Impact sheet lists 2,918
papers with two statuses. On 9 Nov the team kept the 1,331 marked
Fine/Probably Fine, numbered the rows of the sheet, and added the DOI and the
Europe PMC identifiers in the form fetch_openalex.py searches with. The script
of that day was not found; this one makes the same table, cell by cell.

Reads
  inputs/Publications_Oct2026.xlsx   the ELIXIR Impact sheet: Status, DOI, EuroPMC ID (pmid)

Writes (in results/01_fine_papers/; the counts go to logs/01_fine_papers.json)
  elixir_fine_probably_fine.csv  one row per Fine/Probably Fine row of the sheet: its columns,
                                 plus row_id, doi_clean, pmid, pmcid and ppr_id

Rules
  - The sheet is read as in November: pandas guesses the type of each column,
    so a year is written 2017.0 and a date 2021-05-01 00:00:00. Its first
    column, an unnamed row index, is dropped.
  - row_id is the row number in the sheet, from 1, counted before keeping rows.
  - A row is kept when its Status is "Fine/Probably Fine" (config.yaml).
  - doi_clean is the DOI without spaces, in lower case, without
    "https://doi.org/" (or http://, dx.doi.org/).
  - The EuroPMC ID goes to pmid when it is only digits, to pmcid when it starts
    with PMC, and to ppr_id when it starts with PPR (a Europe PMC preprint), in
    upper case. Any other value goes to none of the three.

Usage (from elixir_papers_authors/)
  python scripts/01_fine_papers.py               all rows
  python scripts/01_fine_papers.py --limit 20    the first 20 rows of the sheet, to try it
"""
import argparse
import pathlib

import pandas as pd

from common import INPUTS, check_input, config, step_folder, write_log, write_table

STEP = "01_fine_papers"
DOI_PREFIXES = ["https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/",
                "doi.org/", "dx.doi.org/"]


# --- Identifiers -------------------------------------------------------------------

def clean_doi(doi):
    """' https://doi.org/10.12688/F1000Research.109080.2' -> '10.12688/f1000research.109080.2'"""
    doi = doi.strip().lower()
    for prefix in DOI_PREFIXES:
        if doi.startswith(prefix):
            return doi[len(prefix):]
    return doi


def split_europepmc_id(value):
    """'28874117' -> pmid, 'PMC7225634' -> pmcid, 'PPR43611' -> ppr_id; anything else -> none of them."""
    value = value.strip()
    pmid, pmcid, ppr_id = "", "", ""
    if value.isdigit():
        pmid = value
    if value.upper().startswith("PMC"):
        pmcid = value.upper()
    if value.upper().startswith("PPR"):
        ppr_id = value.upper()
    return pmid, pmcid, ppr_id


def count_filled(values):
    """How many values are not empty."""
    count = 0
    for value in values:
        if value != "":
            count += 1
    return count


# --- Main ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Keep the Fine/Probably Fine rows of the ELIXIR sheet.")
    parser.add_argument("--sheet", type=pathlib.Path, default=INPUTS / "Publications_Oct2026.xlsx")
    parser.add_argument("--limit", type=int, help="only the first N rows of the sheet")
    args = parser.parse_args()
    status = config()["fine_papers"]["status"]

    # 1. Read the sheet as in November (pandas guesses the types) and drop its index column
    check_input(args.sheet)
    sheet = pd.read_excel(args.sheet)
    for column in sheet.columns:
        if str(column).startswith("Unnamed"):
            sheet = sheet.drop(columns=column)
    if args.limit:
        sheet = sheet.head(args.limit)

    # 2. Number every row of the sheet (from 1), then keep one status
    sheet.insert(0, "row_id", range(1, len(sheet) + 1))
    kept = sheet[sheet["Status"] == status].copy()

    # 3. Clean identifiers
    dois, pmids, pmcids, ppr_ids = [], [], [], []
    for _, row in kept.iterrows():
        doi = row["DOI"]
        europepmc_id = row["EuroPMC ID (pmid)"]
        if pd.isna(doi):
            doi = ""
        if pd.isna(europepmc_id):
            europepmc_id = ""
        dois.append(clean_doi(str(doi)))
        pmid, pmcid, ppr_id = split_europepmc_id(str(europepmc_id))
        pmids.append(pmid)
        pmcids.append(pmcid)
        ppr_ids.append(ppr_id)
    kept["doi_clean"] = dois
    kept["pmid"] = pmids
    kept["pmcid"] = pmcids
    kept["ppr_id"] = ppr_ids

    write_table(kept, step_folder(STEP) / "elixir_fine_probably_fine.csv")
    without_any = 0
    for i in range(len(dois)):
        if dois[i] == "" and pmids[i] == "" and pmcids[i] == "" and ppr_ids[i] == "":
            without_any += 1
    write_log(STEP, {
        "sheet_rows": len(sheet),
        "rows_kept": len(kept),
        "with_doi": count_filled(dois),
        "with_pmid": count_filled(pmids),
        "with_pmcid": count_filled(pmcids),
        "with_ppr_id": count_filled(ppr_ids),
        "without_any_identifier": without_any,
    })


if __name__ == "__main__":
    main()
