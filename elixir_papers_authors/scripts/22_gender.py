"""Gender of every person, with prenomen, on a model of your cluster or a hosted one.

Not a November step: November's gender run (step 13) is an input made on MN5
with prenomen 1.x on November's OpenAlex IDs. This step runs prenomen 2.x
(same prompt, byte for byte) on the persons of step 9, so the gender is keyed
by today's IDs and anyone can make it again, on their own resources:
  backend hpc   a model served with vLLM on your cluster (MareNostrum 5: scripts/mn5/gender.sbatch)
  backend api   a hosted model, with your own credits (sends the names to the provider)
The backend and the model are chosen in config/config.yaml (gender).

Reads
  results/09_unique_authors/elixir_unique_authors.csv       the persons
  results/08_final_tables/elixir_all_authors_openalex.csv   the countries of their ELIXIR affiliations

Writes (in results/22_gender/; the counts go to logs/22_gender.json)
  elixir_persons_gender.tsv   one row per person: person_key, openalex_author_id, full_name,
                              countries, then prenomen's columns (gender, llm_confidence,
                              reasoning_code, dict_bypass, <dictionary>_gender/_freq, cached, error),
                              backend and model
  run.json                    how it was made: prenomen version, backend, model, endpoint host,
                              parameters, dictionaries (never a key)

Rules
  - Persons: the rows of step 9 with is_person = yes. person_key is the OpenAlex
    ID, or "name:<full_name>" for a name without ID (as step 9 groups them).
  - first_name and last_name as step 9 split them (first names that were initials
    already recovered); countries: the countries of the person's ELIXIR
    authorships, sorted, as November's "affiliation countries".
  - prenomen: dictionaries first; below dict_bypass_threshold the model decides,
    with the dictionary evidence in the prompt.
  - Restartable: the output is the record of what is done. A person already
    answered is not asked again; a row with an error is asked again on the next
    run. Run the step until it reports 0 errors.
  - backend api stops unless send_names_outside is true in config.yaml.

Usage (from elixir_papers_authors/, with config/requirements_gender.txt installed)
  python scripts/22_gender.py               every person
  python scripts/22_gender.py --limit 20    a test with 20 persons (a separate file)
"""
import argparse
import csv
import json
import os
import urllib.parse
from importlib.metadata import version

import pandas as pd

from common import config, read_table, step_folder, write_log

STEP = "22_gender"
RECORD_KEYS = ["person_key", "openalex_author_id", "full_name", "countries"]


def persons_with_countries():
    """The persons of step 9 (is_person = yes) with person_key and their countries."""
    persons = read_table(step_folder("09_unique_authors") / "elixir_unique_authors.csv")
    persons = persons[persons["is_person"] == "yes"].copy()
    persons["person_key"] = [author_id if author_id else "name:" + name
                             for author_id, name in zip(persons["openalex_author_id"], persons["full_name"])]
    authorships = read_table(step_folder("08_final_tables") / "elixir_all_authors_openalex.csv")
    countries = {}
    for author_id, name, codes in zip(authorships["openalex_author_id"], authorships["author_name"],
                                      authorships["countries"]):
        key = author_id.split("/")[-1] if author_id else "name:" + name.replace("‐", "-").replace("‑", "-")
        for code in codes.replace(",", ";").split(";"):
            if code.strip():
                countries.setdefault(key, set()).add(code.strip().upper())
    persons["countries"] = [";".join(sorted(countries.get(key, set()))) for key in persons["person_key"]]
    return persons.drop_duplicates("person_key")


def engine(settings):
    """The Prenomen object of the chosen backend, and a description of the run (without keys)."""
    from prenomen import Prenomen

    backend = settings["backend"]
    if backend not in settings["backends"]:
        raise SystemExit(f"gender.backend is {backend!r}; config.yaml has {sorted(settings['backends'])}")
    chosen = settings["backends"][backend]
    if backend == "api" and not settings.get("send_names_outside"):
        raise SystemExit("backend api sends the authors' names to a hosted provider: set "
                         "gender.send_names_outside: true in config.yaml once that is allowed (GDPR, ethics)")
    base_url = os.environ.get("GENDER_BASE_URL") or chosen["base_url"]
    key = {"api_key_env": chosen["api_key_env"]} if chosen.get("api_key_env") else {"api_key": "EMPTY"}
    p = Prenomen(model=chosen["model"], base_url=base_url, dictionaries=settings["dictionaries"],
                 dict_bypass_threshold=settings["dict_bypass_threshold"], parameters=chosen.get("parameters") or {},
                 max_workers=chosen.get("max_workers", settings["max_workers"]), preload=True, **key)
    run = {"prenomen": version("prenomen"), "backend": backend, "model": chosen["model"],
           "endpoint_host": urllib.parse.urlparse(base_url).netloc, "parameters": chosen.get("parameters") or {},
           "dictionaries": settings["dictionaries"], "dict_bypass_threshold": settings["dict_bypass_threshold"]}
    return p, run


def main():
    parser = argparse.ArgumentParser(description="Gender of every person, with prenomen.")
    parser.add_argument("--limit", type=int, help="a test with this many persons, written to a separate file")
    args = parser.parse_args()

    settings = config()["gender"]
    persons = persons_with_countries()
    out = step_folder(STEP)
    out.mkdir(parents=True, exist_ok=True)
    name = "elixir_persons_gender.tsv"
    if args.limit:
        persons = persons.head(args.limit)
        name = f"elixir_persons_gender_limit{args.limit}.tsv"
    output = out / name

    p, run = engine(settings)
    columns = p.columns(record_keys=RECORD_KEYS) + ["backend", "model"]

    # Resume: keep the answered rows, ask again the ones with an error
    done = {}
    if output.exists():
        previous = pd.read_csv(output, sep="\t", dtype=str, keep_default_na=False)
        for _, row in previous.iterrows():
            if not row["error"]:
                done[row["person_key"]] = row.to_dict()
    queries = []
    from prenomen import NameQuery
    for _, person in persons.iterrows():
        if person["person_key"] in done:
            continue
        queries.append(NameQuery(person["first_name"] or person["full_name"], person["last_name"],
                                 countries=person["countries"],
                                 record={k: person[k] for k in RECORD_KEYS}))
    print(f"  {len(done)} persons already answered, {len(queries)} to ask ({run['backend']}: {run['model']})")

    # Each answer is added to the file as it comes, so a run stopped halfway keeps its answers
    with open(output, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, columns, delimiter="\t", extrasaction="ignore")
        if f.tell() == 0:
            writer.writeheader()
        for count, result in enumerate(p.infer_many(queries), start=1):
            row = result.to_dict(columns=p.columns(record_keys=RECORD_KEYS))
            row.update({"backend": run["backend"], "model": run["model"]})
            writer.writerow(row)
            if count % 100 == 0:
                f.flush()
            if count % 500 == 0:
                print(f"  {count} of {len(queries)}", flush=True)
    # Then one row per person: the latest answer (an error superseded by an answer goes)
    table = pd.read_csv(output, sep="\t", dtype=str, keep_default_na=False)
    table = table.drop_duplicates("person_key", keep="last").reindex(columns=columns).fillna("")
    table.to_csv(output, sep="\t", index=False)
    with open(out / "run.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(run, indent=2) + "\n")

    write_log(STEP + (f"_limit{args.limit}" if args.limit else ""), {
        "persons": len(table),
        "asked_now": len(queries),
        "errors": int((table["error"] != "").sum()),
        "gender": {k: int(v) for k, v in table["gender"].value_counts().items()},
        "decided_by_dictionary": int((table["dict_bypass"].astype(str) == "True").sum()),
        "backend": run["backend"],
        "model": run["model"],
    })


if __name__ == "__main__":
    main()
