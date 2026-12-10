"""Fill the OpenAlex author ID from the ORCID, and say where each ORCID comes from.

Step 6 of the November work (path B). Some authorships in OpenAlex carry an
ORCID but no OpenAlex author ID. In November the ID of those was filled from the
ORCID (111 IDs, 78 persons), and every ORCID got orcid_source. The script was
not found; this one asks OpenAlex for the author of each such ORCID.

Reads
  results/04_full_authors/authorships.csv   the authorships of the papers found by the searches
  results/05_hand_papers/authorships.csv    the authorships of the papers completed by hand
  curation/hand_papers.csv                  which sheet rows step 5 replaces

Writes (in results/06_orcids/; the counts go to logs/06_orcids.json)
  authorships.csv   all authorships: the columns of step 2's authorships.csv, plus orcid_source
  cache/openalex_orcid.jsonl   the OpenAlex answers

Rules
  - The authorships of a sheet row completed by hand (544, 559, 1110, 1160, 1477)
    are those of step 5; the ones the searches found for that row are dropped.
  - An authorship with an ORCID and no OpenAlex author ID gets the ID of
    GET /authors/orcid:<orcid>, when OpenAlex has one.
  - orcid_source: "OpenAlex (paper authorship)" for an ORCID that came with the
    paper in OpenAlex; the value of step 5 for the authors completed by hand;
    empty when there is no ORCID.

Usage (from elixir_papers_authors/)
  python scripts/06_orcids.py
"""
import pandas as pd

from common import CURATION, get_json, read_table, step_folder, write_log, write_table

STEP = "06_orcids"
API = "https://api.openalex.org"


def main():
    # 1. The authorships of the searches, without the sheet rows completed by hand
    hand_rows = list(read_table(CURATION / "hand_papers.csv")["sheet_row_id"])
    searched = read_table(step_folder("04_full_authors") / "authorships.csv")
    searched = searched[~searched["row_id"].isin(hand_rows)].copy()
    sources = []
    for orcid in searched["orcid"]:
        if orcid != "":
            sources.append("OpenAlex (paper authorship)")
        else:
            sources.append("")
    searched["orcid_source"] = sources

    # 2. Add the authorships typed in November (step 5)
    authorships = pd.concat([searched, read_table(step_folder("05_hand_papers") / "authorships.csv")])

    # 3. For an ORCID without OpenAlex author ID, ask OpenAlex which author has that ORCID
    missing = (authorships["orcid"] != "") & (authorships["author_id"] == "")
    found_ids = {}  # {orcid URL: OpenAlex author ID}
    for orcid in sorted(set(authorships.loc[missing, "orcid"])):
        short_orcid = orcid.split("/")[-1]  # https://orcid.org/0000-0001-... -> 0000-0001-...
        author = get_json("openalex_orcid", "authors/orcid:" + short_orcid, f"{API}/authors/orcid:{short_orcid}")
        if author is not None:
            found_ids[orcid] = author["id"]
    new_ids = []
    for orcid in authorships.loc[missing, "orcid"]:
        new_ids.append(found_ids.get(orcid, ""))
    authorships.loc[missing, "author_id"] = new_ids

    filled = 0
    for author_id in new_ids:
        if author_id != "":
            filled += 1
    write_table(authorships, step_folder(STEP) / "authorships.csv")
    write_log(STEP, {
        "authorships": len(authorships),
        "with_orcid_no_id": len(new_ids),
        "ids_filled_from_orcid": filled,
        "persons_filled": len(found_ids),
    })


if __name__ == "__main__":
    main()
