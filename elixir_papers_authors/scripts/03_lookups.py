"""Look up one by one, in OpenAlex, the papers step 2 did not find.

Step 3 of the November work (path B). The batch search of step 2 misses some
papers that OpenAlex does have, e.g. a preprint merged with its journal
version. In November 88 rows were found afterwards one at a time; the final
works table labels them "doi (single lookup)" (47) and "pmcid (single lookup)"
(41). The script of that day was not found; this one does what the labels say,
and writes its rows with the functions of step 2 (fetch_openalex.py), so the
columns are the same.

Reads
  results/02_openalex/unmatched.csv   the rows step 2 did not find: row_id, doi_clean, pmcid, ...

Writes (in results/03_lookups/; the counts go to logs/03_lookups.json)
  works.csv        one row per paper found: the columns of step 2's works.csv
  authorships.csv  one row per author of those papers: the columns of step 2's authorships.csv
  unmatched.csv    the rows still not found
  works_raw.jsonl  the OpenAlex records, as in step 2
  cache/openalex_works.jsonl   the OpenAlex answers

Rules
  - A row with a DOI is asked first as GET /works/doi:<doi_clean>
    → match_method "doi (single lookup)".
  - If that finds nothing and the row has a PMCID: GET /works/pmcid:<pmcid>
    → match_method "pmcid (single lookup)".
  - PMIDs are not asked again: no November row is labelled "pmid (single lookup)".

Usage (from elixir_papers_authors/)
  python scripts/03_lookups.py
  python scripts/03_lookups.py --limit 5     the first 5 unmatched rows, to try it
"""
import argparse
import json

import pandas as pd

from common import get_json, load_november_fetch_openalex, step_folder, write_log, write_table

STEP = "03_lookups"
API = "https://api.openalex.org"


def look_up(row):
    """The OpenAlex record of one row and how it was found, or (None, '') when OpenAlex has neither id."""
    if row["doi_clean"] != "":
        work = get_json("openalex_works", "works/doi:" + row["doi_clean"], f"{API}/works/doi:{row['doi_clean']}")
        if work is not None:
            return work, "doi (single lookup)"
    if row["pmcid"] != "":
        pmcid = row["pmcid"].upper()
        work = get_json("openalex_works", "works/pmcid:" + pmcid, f"{API}/works/pmcid:{pmcid}")
        if work is not None:
            return work, "pmcid (single lookup)"
    return None, ""


def main():
    parser = argparse.ArgumentParser(description="Look up one by one the papers step 2 did not find.")
    parser.add_argument("--limit", type=int, help="only the first N unmatched rows")
    args = parser.parse_args()

    fetch_openalex = load_november_fetch_openalex()  # its functions write the rows as step 2 does
    # Read as the November script wrote it (empty cells become "")
    rows = pd.read_csv(step_folder("02_openalex") / "unmatched.csv", dtype=str).fillna("")
    if args.limit:
        rows = rows.head(args.limit)

    out = step_folder(STEP)
    out.mkdir(parents=True, exist_ok=True)
    works = []
    authorships = []
    unmatched = []
    found_by_doi = 0
    found_by_pmcid = 0
    with open(out / "works_raw.jsonl", "w", encoding="utf-8") as raw:
        for _, row in rows.iterrows():
            work, how = look_up(row)
            if work is None:
                unmatched.append(row.to_dict())
                continue
            if how == "doi (single lookup)":
                found_by_doi += 1
            else:
                found_by_pmcid += 1
            raw.write(json.dumps({"row_id": row["row_id"], "match": how, "work": work}) + "\n")
            work_row = {"row_id": row["row_id"], "match_method": how, "elixir_doi": row["DOI"],
                        "elixir_pmid_or_id": row["EuroPMC ID (pmid)"]}
            work_row.update(fetch_openalex.flatten_work(work))
            works.append(work_row)
            for author in fetch_openalex.flatten_authorships(row["row_id"], work):
                authorships.append(author)

    write_table(pd.DataFrame(works), out / "works.csv")
    write_table(pd.DataFrame(authorships), out / "authorships.csv")
    write_table(pd.DataFrame(unmatched, columns=rows.columns), out / "unmatched.csv")
    write_log(STEP, {
        "rows_asked": len(rows),
        "found_by_doi": found_by_doi,
        "found_by_pmcid": found_by_pmcid,
        "still_unmatched": len(unmatched),
        "authorships": len(authorships),
    })


if __name__ == "__main__":
    main()
