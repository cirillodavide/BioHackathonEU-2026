"""Academic age of every author, without the years of older namesakes.

Correction after November (not a November step). In November, calc_acad_age.py
(Drive) asked OpenAlex for the publication years of each author and took the
earliest one. OpenAlex attaches to some living authors old works of a namesake,
so the November table (topic_analysis/data/elixir_authors_academic_age.csv) has
first years such as 1676, 1829, 1862 or 1881 (OpenAlex A5068643623, A5030731998,
A5055611974, A5112832589), and last years in 2027. This step asks the
same question again and drops those years before taking the first and last.

Reads
  results/09_unique_authors/elixir_unique_authors.csv           the authors with an OpenAlex ID
  inputs/topic_analysis/data/elixir_authors_academic_age.csv    the November table (only to compare)

Writes (in results/18_academic_age/; the counts go to logs/18_academic_age.json)
  elixir_authors_academic_age.csv   the November columns (openalex_author_id, author_name, orcid,
                                    n_papers_in_input, first_pub_year, last_pub_year, academic_age)
                                    plus first_pub_year_raw, dropped_years, n_works_dropped
  changed_vs_november.csv           the authors whose first_pub_year is not November's, and why
  cache/openalex_works_by_year.jsonl   the answers of OpenAlex, one per author
  cache/openalex_works_by_year_anchored.jsonl   the answers of rule 4

Rules (parameters in config/config.yaml, career_years)
  - One question per author:
    GET https://api.openalex.org/works?filter=author.id:<A>&group_by=publication_year
    which gives the number of works of each publication year.
  - 1. Years before min_year (1940) and after the current year are dropped.
    2. Career start: walking back from the latest year, stop at the first gap
       longer than max_gap (10) years; the years before it are dropped.
    3. Years >= protect_from (2013) are never dropped.
    4. (academic_age.anchor_above_age) An author whose academic age is still
       above 50 after rules 1-3 has a profile where OpenAlex merged namesakes
       with continuous years (A5068643623: works every decade since 1951). For
       them one more question counts only the works signed with the
       institutions, or their children, of their ELIXIR authorships (from the
       downloads of steps 2 to 5):
         GET /works?filter=author.id:<A>,authorships.institutions.lineage:<I1>|<I2>&group_by=publication_year
       and rules 1-3 apply to those years. anchor says "elixir institutions";
       first_pub_year_unanchored keeps the year before rule 4. Without
       institutions or anchored works, anchor = "none available" and rules 1-3
       stand. A5068643623: 1951 -> 1980 (the ORCID record starts in 1979).
  - first_pub_year and last_pub_year are the first and last of the years kept;
    academic_age = last_pub_year - first_pub_year (as in November).
    first_pub_year_raw is the earliest year OpenAlex gives, before the rule;
    dropped_years the years dropped (space-separated) and n_works_dropped the
    number of works in them.
  - author_name is full_name and n_papers_in_input is n_elixir_papers of the
    unique authors table. November's table had also one empty row per author
    without an OpenAlex ID; this one has only the authors with an ID.
  - changed_vs_november.csv: reason "rule" when OpenAlex gives the same earliest
    year as November and the rule moved it; "openalex changed" when OpenAlex's
    earliest year is no longer November's (works added, removed or regrouped
    since November); "not in november" for IDs November did not have.

The OpenAlex key is read from the environment variable OPENALEX_API_KEY and is
never written anywhere (it is not part of the cache key, and errors are shown
without it). Answers already in the cache need no key.

Usage (from elixir_papers_authors/)
  python scripts/18_academic_age.py                 every author
  python scripts/18_academic_age.py --sample 20     a test: the authors of test_ids plus random ones,
                                                    written to elixir_authors_academic_age_sample20.csv
"""
import argparse
import datetime
import os
import random
import time

import pandas as pd
import requests

from common import INPUTS, config, load_cache, read_table, save_answer, step_folder, write_log, write_table

STEP = "18_academic_age"
CACHE_NAME = "openalex_works_by_year"
ANCHORED_CACHE_NAME = "openalex_works_by_year_anchored"
AUTHORSHIP_FOLDERS = ["02_openalex", "03_lookups", "04_full_authors", "05_hand_papers"]  # they have institution_ids
NOVEMBER_TABLE = INPUTS / "topic_analysis" / "data" / "elixir_authors_academic_age.csv"
COLUMNS = ["openalex_author_id", "author_name", "orcid", "n_papers_in_input", "first_pub_year", "last_pub_year",
           "academic_age", "first_pub_year_raw", "dropped_years", "n_works_dropped", "anchor",
           "first_pub_year_unanchored"]


# --- The rule (step 19 uses it too) ----------------------------------------------------

def career_start(years, max_gap):
    """First year of the continuous career: walking back from the latest year, stop at
    the first gap longer than max_gap years."""
    ys = sorted(set(years))
    start = ys[-1]
    for a, b in zip(reversed(ys[:-1]), reversed(ys[1:])):
        if b - a > max_gap:
            break
        start = a
    return start


def years_to_keep(years, settings, current_year):
    """The years of an author the rule keeps, sorted (an empty list when none is left).

    settings: the career_years section of config.yaml."""
    valid = []
    for year in sorted(set(years)):
        if settings["min_year"] <= year <= current_year:
            valid.append(year)
    if not valid:
        return []
    start = min(career_start(valid, settings["max_gap"]), settings["protect_from"])
    kept = []
    for year in valid:
        if year >= start:
            kept.append(year)
    return kept


# --- OpenAlex ---------------------------------------------------------------------------

def works_by_year(author_id, api_key, institutions=None):
    """{year: number of works} of an author, from the cache or asked now.

    institutions: only the works signed with one of these institutions or their
    children (rule 4); its answers go to their own cache. Only a complete answer
    (HTTP 200) is saved, so a failed question is asked again on the next run."""
    cache_name, filters = CACHE_NAME, f"author.id:{author_id}"
    if institutions:
        cache_name = ANCHORED_CACHE_NAME
        filters += ",authorships.institutions.lineage:" + "|".join(sorted(institutions))
    answers = load_cache(cache_name)
    if author_id not in answers:
        if not api_key:
            raise SystemExit("OPENALEX_API_KEY is not set, and the answer for " + author_id + " is not in the cache")
        params = {"filter": filters, "group_by": "publication_year", "api_key": api_key}
        answer = None
        for attempt in range(6):
            try:
                response = requests.get("https://api.openalex.org/works", params=params, timeout=120)
            except requests.RequestException as error:
                # the message of the error has the URL, with the key: show only its kind
                print(f"  {author_id}: {type(error).__name__}, trying again")
                time.sleep(2 ** attempt)
                continue
            if response.status_code == 200:
                answer = response.json()
                break
            if response.status_code in (400, 401, 403, 404):
                raise SystemExit(f"OpenAlex answered HTTP {response.status_code} for {author_id}")
            time.sleep(2 ** attempt)
        time.sleep(0.12)
        if answer is None:
            raise SystemExit(f"OpenAlex did not answer for {author_id} after 6 tries; run the step again later")
        save_answer(cache_name, author_id, answer)
    counts = {}
    for group in answers[author_id].get("group_by") or []:
        try:
            year = int(group["key"])
        except (TypeError, ValueError):
            continue  # a group without a year
        if group.get("count", 0) > 0:
            counts[year] = group["count"]
    return counts


# --- One row per author -------------------------------------------------------------------

def elixir_institutions():
    """{author ID: institution IDs on their ELIXIR authorships}, from the downloads of steps 2 to 5,
    only for the (paper, author) pairs of the final authors table (step 8)."""
    final = read_table(step_folder("08_final_tables") / "elixir_all_authors_openalex.csv")
    pairs = set(zip(final["openalex_work_id"].str.split("/").str[-1],
                    final["openalex_author_id"].str.split("/").str[-1]))
    institutions = {}
    for folder in AUTHORSHIP_FOLDERS:
        path = step_folder(folder) / "authorships.csv"
        if not path.exists():
            continue
        table = read_table(path)
        for work, author, ids in zip(table["openalex_work_id"], table["author_id"], table["institution_ids"]):
            work, author = work.split("/")[-1], author.split("/")[-1]
            if author and (work, author) in pairs:
                for institution in ids.replace(",", ";").split(";"):
                    if institution.strip():
                        institutions.setdefault(author, set()).add(institution.strip().split("/")[-1])
    return institutions


def age_row(person, counts, settings, current_year):
    """The row of one author: the November columns and what the rule dropped."""
    row = {"openalex_author_id": person["openalex_author_id"], "author_name": person["full_name"],
           "orcid": person["orcid"], "n_papers_in_input": person["n_elixir_papers"],
           "first_pub_year": "", "last_pub_year": "", "academic_age": "", "first_pub_year_raw": "",
           "dropped_years": "", "n_works_dropped": "0", "anchor": "", "first_pub_year_unanchored": ""}
    if not counts:
        return row
    kept = years_to_keep(list(counts), settings, current_year)
    dropped = []
    works_dropped = 0
    for year in sorted(counts):
        if year not in kept:
            dropped.append(str(year))
            works_dropped += counts[year]
    row["first_pub_year_raw"] = str(min(counts))
    row["dropped_years"] = " ".join(dropped)
    row["n_works_dropped"] = str(works_dropped)
    if kept:
        row["first_pub_year"] = str(kept[0])
        row["last_pub_year"] = str(kept[-1])
        row["academic_age"] = str(kept[-1] - kept[0])
    return row


def compare_with_november(table):
    """The authors whose first_pub_year is not November's, with the reason (None without the November table)."""
    if not NOVEMBER_TABLE.exists():
        return None
    november = read_table(NOVEMBER_TABLE)
    november_first = {}
    for _, row in november.iterrows():
        if row["openalex_author_id"] != "":
            november_first[row["openalex_author_id"]] = row["first_pub_year"]
    rows = []
    for _, row in table.iterrows():
        author_id = row["openalex_author_id"]
        if author_id not in november_first:
            reason = "not in november"
        elif november_first[author_id] == row["first_pub_year"]:
            continue
        elif november_first[author_id] == row["first_pub_year_raw"]:
            reason = "rule"
        else:
            reason = "openalex changed"
        rows.append({"openalex_author_id": author_id, "author_name": row["author_name"], "orcid": row["orcid"],
                     "november_first_pub_year": november_first.get(author_id, ""),
                     "first_pub_year_raw": row["first_pub_year_raw"], "first_pub_year": row["first_pub_year"],
                     "dropped_years": row["dropped_years"], "reason": reason})
    return pd.DataFrame(rows, columns=["openalex_author_id", "author_name", "orcid", "november_first_pub_year",
                                       "first_pub_year_raw", "first_pub_year", "dropped_years", "reason"])


# --- Main -------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Academic age of every author, without the years of namesakes.")
    parser.add_argument("--sample", type=int, help="a test with this many authors (test_ids plus random ones)")
    args = parser.parse_args()

    settings = config()["career_years"]
    age_settings = config()["academic_age"]
    current_year = datetime.date.today().year
    api_key = os.environ.get("OPENALEX_API_KEY", "")

    people = read_table(step_folder("09_unique_authors") / "elixir_unique_authors.csv")
    people = people[people["openalex_author_id"] != ""].drop_duplicates("openalex_author_id")
    name = "elixir_authors_academic_age.csv"
    if args.sample:
        chosen = people[people["openalex_author_id"].isin(age_settings["test_ids"])]
        others = people[~people["openalex_author_id"].isin(age_settings["test_ids"])]
        extra = max(args.sample - len(chosen), 0)
        chosen = pd.concat([chosen, others.sample(n=extra, random_state=age_settings["seed"])])
        people = chosen
        name = f"elixir_authors_academic_age_sample{args.sample}.csv"

    anchors = elixir_institutions()
    rows = []
    for k, (_, person) in enumerate(people.iterrows()):
        author_id = person["openalex_author_id"]
        counts = works_by_year(author_id, api_key)
        row = age_row(person, counts, settings, current_year)
        # Rule 4: a profile still too long is anchored on the institutions of the ELIXIR papers
        if row["academic_age"] and int(row["academic_age"]) > age_settings["anchor_above_age"]:
            anchored = None
            if anchors.get(author_id):
                anchored = age_row(person, works_by_year(author_id, api_key, anchors[author_id]), settings,
                                   current_year)
            if anchored is not None and anchored["first_pub_year"]:
                anchored["first_pub_year_raw"] = row["first_pub_year_raw"]
                kept = set(range(int(anchored["first_pub_year"]), current_year + 1))
                anchored["dropped_years"] = " ".join(str(y) for y in sorted(counts) if y not in kept)
                anchored["n_works_dropped"] = str(sum(c for y, c in counts.items() if y not in kept))
                anchored["anchor"] = "elixir institutions"
                anchored["first_pub_year_unanchored"] = row["first_pub_year"]
                row = anchored
            else:
                row["anchor"] = "none available"
        rows.append(row)
        if (k + 1) % 500 == 0:
            print(f"  {k + 1} of {len(people)} authors")
    table = pd.DataFrame(rows, columns=COLUMNS)

    out = step_folder(STEP)
    write_table(table, out / name)
    with_year = table[table["first_pub_year"] != ""]
    counts = {
        "authors": len(table),
        "sample": args.sample or "",
        "current_year": current_year,
        "with_first_pub_year": len(with_year),
        "with_dropped_years": int((table["dropped_years"] != "").sum()),
        "works_dropped": int(table["n_works_dropped"].astype(int).sum()),
        "earliest_first_pub_year": int(with_year["first_pub_year"].astype(int).min()) if len(with_year) else "",
        "latest_last_pub_year": int(with_year["last_pub_year"].astype(int).max()) if len(with_year) else "",
        "academic_age_over_60": int((with_year["academic_age"].astype(int) > 60).sum()),
        "anchored_on_elixir_institutions": int((table["anchor"] == "elixir institutions").sum()),
        "anchor_none_available": int((table["anchor"] == "none available").sum()),
    }
    changed = compare_with_november(table)
    if changed is not None:
        write_table(changed, out / name.replace("elixir_authors_academic_age", "changed_vs_november"))
        for reason in ["rule", "openalex changed", "not in november"]:
            counts["first_year_changed_" + reason.replace(" ", "_")] = int((changed["reason"] == reason).sum())
    write_log(STEP + (f"_sample{args.sample}" if args.sample else ""), counts)


if __name__ == "__main__":
    main()
