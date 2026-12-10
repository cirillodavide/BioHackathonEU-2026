"""Record, as data, the decisions the on-site team made by hand in November.

Not a November step: a tool. In November some decisions were made by a person
and exist only inside the final tables. This tool takes them out of those
tables into curation/, one CSV per kind, so that the steps can apply them with
a script and nobody has to repeat them by hand. Run it once; the steps never
read the November tables, only curation/.

Reads
  tests/november/08_final_tables/elixir_works_metadata_openalex.csv  the November works table
  tests/november/10_first_gender/elixir_all_authors_openalex.csv     the November authors table

Writes
  curation/hand_papers.csv       one row per paper completed by hand (step 5): row_id,
                                 sheet_row_id, openalex_work_id, match_method, title,
                                 abstract, no_metrics, reason, decided_by, date
  curation/hand_authorships.csv  their 51 authorships as typed in November, with the DOI, title
                                 and year written on them (not in git)

Rules
  - A paper completed by hand is a row whose match_method is not one of the
    searches of steps 2 and 3 (doi, pmid, pmcid, doi (single lookup),
    pmcid (single lookup)).
  - title and abstract are kept only where they are not the OpenAlex record's
    (the two ESHG 2017 posters); no_metrics = yes for them, as November left
    their citations, topics and funders empty.
  - decided_by and date: "BSC on-site team", 2026-11-10 (data guide).

Usage (from elixir_papers_authors/)
  python scripts/record_hand_decisions.py
"""
import pandas as pd

from common import CURATION, NOVEMBER, read_table, write_table

SEARCHES = {"doi", "pmid", "pmcid", "doi (single lookup)", "pmcid (single lookup)"}
REASONS = {
    "544": "preprint; metadata and authors of its published version, row 566",
    "559": "ACL workshop paper not found by its identifiers; found by title",
    "1110_P14.020D": "the sheet row is the ESHG 2017 abstract book; it holds two ELIXIR posters",
    "1110_P16.22B": "the sheet row is the ESHG 2017 abstract book; it holds two ELIXIR posters",
    "1160": "policy brief; DOI read on its PMC page",
    "1477": "BioHackJP report on OSF not found by its identifiers; found by title",
}
AUTHOR_COLUMNS = ["row_id", "doi", "title", "pub_year", "author_order", "n_authors", "author_position", "is_corresponding",
                  "author_name", "raw_author_name", "orcid", "openalex_author_id",
                  "institutions", "countries", "raw_affiliations", "orcid_source"]


def main():
    works = read_table(NOVEMBER / "08_final_tables" / "elixir_works_metadata_openalex.csv")
    authors = read_table(NOVEMBER / "10_first_gender" / "elixir_all_authors_openalex.csv")

    # 1. The papers completed by hand: not found by any of the searches of steps 2 and 3
    papers = []
    for _, work in works.iterrows():
        if work["match_method"] in SEARCHES:
            continue
        is_poster = work["match_method"].startswith("poster ")
        title, abstract, no_metrics = "", "", "no"
        if is_poster:  # the posters have their own title and abstract, and no metrics
            title, abstract, no_metrics = work["title"], work["abstract"], "yes"
        papers.append({
            "row_id": work["row_id"],
            "sheet_row_id": work["row_id"].split("_")[0],  # 1110_P14.020D -> 1110
            "openalex_work_id": work["openalex_work_id"],
            "match_method": work["match_method"],
            "title": title,
            "abstract": abstract,
            "no_metrics": no_metrics,
            "reason": REASONS.get(work["row_id"], ""),
            "decided_by": "BSC on-site team",
            "date": "2026-11-10",
        })
    papers = pd.DataFrame(papers)
    write_table(papers, CURATION / "hand_papers.csv")

    # 2. Their authorships, as typed in November
    typed = authors[authors["row_id"].isin(papers["row_id"])]
    write_table(typed[AUTHOR_COLUMNS], CURATION / "hand_authorships.csv")
    print(f"{len(papers)} papers completed by hand, {len(typed)} authorships")


if __name__ == "__main__":
    main()
