"""Put together the papers of steps 2 and 3, with the full author list of each.

Step 4 of the November work (path B). OpenAlex cuts the author list at 100 in
the batch searches of steps 2 and 3 (is_authors_truncated); the record of one
work, asked alone, has them all. The data guide says every author of every
paper was downloaded, and the November table has the full lists (e.g. 4,308
authorships for the 15 papers with more than 100 authors). The script that did
it was not found; this one asks those works one at a time.

Reads
  results/02_openalex/works.csv, authorships.csv, works_raw.jsonl   step 2
  results/03_lookups/works.csv, authorships.csv, works_raw.jsonl    step 3

Writes (in results/04_full_authors/; the counts go to logs/04_full_authors.json)
  works.csv        the works of steps 2 and 3 (authors_count = the full count)
  authorships.csv  their authorships, with the full list where step 2 or 3 had a cut one
  works_raw.jsonl  the OpenAlex records, the full one where it was asked again
  cache/openalex_works.jsonl   the OpenAlex answers

Rules
  - A work is asked again (GET /works/<id>) when its record says
    is_authors_truncated.
  - The authorships of such a work are those of the full record; its other
    columns stay as steps 2 and 3 wrote them.

Usage (from elixir_papers_authors/)
  python scripts/04_full_authors.py
"""
import json

import pandas as pd

from common import get_json, load_november_fetch_openalex, read_table, step_folder, write_log, write_table

STEP = "04_full_authors"
EARLIER_STEPS = ["02_openalex", "03_lookups"]
API = "https://api.openalex.org"


def main():
    fetch_openalex = load_november_fetch_openalex()  # its function writes the authorships as step 2 does

    # The works and authorships of steps 2 and 3, one after the other
    works = pd.concat([read_table(step_folder("02_openalex") / "works.csv"),
                       read_table(step_folder("03_lookups") / "works.csv")])
    authorships = pd.concat([read_table(step_folder("02_openalex") / "authorships.csv"),
                             read_table(step_folder("03_lookups") / "authorships.csv")])

    # 1. Ask again, alone, every work whose author list OpenAlex cut; keep its full authorships
    out = step_folder(STEP)
    out.mkdir(parents=True, exist_ok=True)
    full_authorships = {}  # {row_id: list of authorship rows}
    with open(out / "works_raw.jsonl", "w", encoding="utf-8") as raw:
        for step in EARLIER_STEPS:
            with open(step_folder(step) / "works_raw.jsonl", encoding="utf-8") as f:
                for line in f:
                    record = json.loads(line)
                    if record["work"].get("is_authors_truncated"):
                        work_id = record["work"]["id"].split("/")[-1]  # https://openalex.org/W123 -> W123
                        work = get_json("openalex_works", "works/" + work_id, f"{API}/works/{work_id}")
                        record["work"] = work
                        full_authorships[record["row_id"]] = fetch_openalex.flatten_authorships(record["row_id"], work)
                    raw.write(json.dumps(record) + "\n")

    # 2. The full list replaces the cut one; the papers keep the order of steps 2 and 3
    parts = []
    for row_id in authorships["row_id"].unique():
        if row_id in full_authorships:
            parts.append(pd.DataFrame(full_authorships[row_id]).fillna("").astype(str))
        else:
            parts.append(authorships[authorships["row_id"] == row_id])
    complete = pd.concat(parts)
    for row_id in full_authorships:
        works.loc[works["row_id"] == row_id, "authors_count"] = str(len(full_authorships[row_id]))

    write_table(works, out / "works.csv")
    write_table(complete, out / "authorships.csv")
    write_log(STEP, {
        "works": len(works),
        "works_asked_again": len(full_authorships),
        "authorships_before": len(authorships),
        "authorships_after": len(complete),
    })


if __name__ == "__main__":
    main()
