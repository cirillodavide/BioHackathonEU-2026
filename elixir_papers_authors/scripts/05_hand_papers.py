"""Add the papers the on-site team completed by hand, as they were recorded.

Step 5 of the November work (path B). Five rows of the sheet were not resolved
to one paper by steps 2 and 3: a preprint whose metadata came from its
published version (544), two papers found by title (559, 1477), a policy brief
whose DOI was read on its PMC page (1160), and the ESHG 2017 abstract book
(1110), split into its two ELIXIR posters. In November a person found them and
typed in their 51 authors. Here nothing is done by hand: the decisions are in
curation/ (taken out of the November tables by record_hand_decisions.py) and
this step applies them.

Reads
  results/01_fine_papers/elixir_fine_probably_fine.csv   DOI and EuroPMC ID of the sheet rows
  curation/hand_papers.csv                              row_id, openalex_work_id, match_method,
                                                        title, abstract, no_metrics
  curation/hand_authorships.csv                         the 51 authorships typed in November

Writes (in results/05_hand_papers/; the counts go to logs/05_hand_papers.json)
  works.csv        one row per paper: the columns of step 2's works.csv, plus abstract
                   (only where November typed one)
  authorships.csv  one row per author: the columns of step 2's authorships.csv, plus orcid_source
  works_raw.jsonl  the OpenAlex records, as in step 2
  cache/openalex_works.jsonl   the OpenAlex answers

Rules
  - The OpenAlex record is the one November chose: GET /works/<openalex_work_id>.
  - A row of hand_papers.csv with a title (the posters) keeps that title instead
    of the record's, and authors_count is the number of its own authors.
  - no_metrics = yes (the posters): citations, percentiles, topics, keywords,
    SDGs and grants are left empty; they belong to the abstract book, not to the
    poster.
  - Authors are those of hand_authorships.csv, in their order. OpenAlex IDs and
    ORCIDs are written as step 2 writes them (https://openalex.org/…,
    https://orcid.org/…); orcid_source says how November found each.

Usage (from elixir_papers_authors/)
  python scripts/05_hand_papers.py
"""
import json

import pandas as pd

from common import CURATION, get_json, load_november_fetch_openalex, read_table, step_folder, write_log, write_table

STEP = "05_hand_papers"
API = "https://api.openalex.org"
NO_METRICS = ["cited_by_count", "fwci", "citation_percentile", "top_1_percent", "top_10_percent",
              "cited_by_percentile_min", "cited_by_percentile_max", "referenced_works_count",
              "counts_by_year", "primary_topic", "primary_topic_score", "subfield", "field", "domain",
              "all_topics", "all_subfields", "keywords", "sdgs", "grants"]


def as_step2_authorship(author, work_id):
    """One author typed in November, with the columns and the ID format of step 2's authorships."""
    author_id = ""
    if author["openalex_author_id"] != "":
        author_id = "https://openalex.org/" + author["openalex_author_id"]
    orcid = ""
    if author["orcid"] != "":
        orcid = "https://orcid.org/" + author["orcid"]
    return {
        "row_id": author["row_id"],
        "openalex_work_id": work_id,
        "author_order": author["author_order"],
        "n_authors": author["n_authors"],
        "author_position": author["author_position"],
        "is_corresponding": author["is_corresponding"],
        "author_id": author_id,
        "author_name": author["author_name"],
        "raw_author_name": author["raw_author_name"],
        "orcid": orcid,
        "institutions": author["institutions"],
        "institution_ids": "",
        "institution_countries": "",
        "countries": author["countries"],
        "raw_affiliations": author["raw_affiliations"],
        "orcid_source": author["orcid_source"],
    }


def main():
    fetch_openalex = load_november_fetch_openalex()  # its function writes the work rows as step 2 does
    sheet = read_table(step_folder("01_fine_papers") / "elixir_fine_probably_fine.csv")
    sheet = sheet.set_index("row_id")
    papers = read_table(CURATION / "hand_papers.csv")
    hand_authors = read_table(CURATION / "hand_authorships.csv")

    out = step_folder(STEP)
    out.mkdir(parents=True, exist_ok=True)
    works = []
    authorships = []
    with open(out / "works_raw.jsonl", "w", encoding="utf-8") as raw:
        for _, paper in papers.iterrows():
            work_id = paper["openalex_work_id"]
            work = get_json("openalex_works", "works/" + work_id, f"{API}/works/{work_id}")
            if work is None:
                raise SystemExit(f"OpenAlex has no work {work_id} (row {paper['row_id']})")
            raw.write(json.dumps({"row_id": paper["row_id"], "match": paper["match_method"], "work": work}) + "\n")

            # The work row, as step 2 writes it
            sheet_row = sheet.loc[paper["sheet_row_id"]]
            row = {"row_id": paper["row_id"], "match_method": paper["match_method"],
                   "elixir_doi": sheet_row["DOI"], "elixir_pmid_or_id": sheet_row["EuroPMC ID (pmid)"]}
            row.update(fetch_openalex.flatten_work(work))
            row["abstract"] = paper["abstract"]

            # The decisions recorded for this paper
            own_authors = hand_authors[hand_authors["row_id"] == paper["row_id"]]
            if paper["title"] != "":
                row["oa_title"] = paper["title"]
                row["authors_count"] = len(own_authors)
            if paper["no_metrics"] == "yes":
                for column in NO_METRICS:
                    row[column] = ""
            works.append(row)

            for _, author in own_authors.iterrows():
                authorships.append(as_step2_authorship(author, work["id"]))

    posters = 0
    for value in papers["no_metrics"]:
        if value == "yes":
            posters += 1
    write_table(pd.DataFrame(works), out / "works.csv")
    write_table(pd.DataFrame(authorships), out / "authorships.csv")
    write_log(STEP, {"papers": len(works), "authorships": len(authorships), "posters": posters})


if __name__ == "__main__":
    main()
