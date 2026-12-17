"""Check the corrected first publication year of 10 authors against their ORCID records.

Correction after November (not a November step). For the authors of test_ids
(the four worst November first years) and a few drawn at random among those with years
dropped by step 18, the ORCID record says when their own works,
studies and jobs started. A corrected first year close to the ORCID one, and
far from the raw OpenAlex one, supports the rule.

Reads
  results/18_academic_age/elixir_authors_academic_age.csv      the corrected academic age
  inputs/topic_analysis/data/elixir_authors_academic_age.csv   the November table

Writes (in results/21_age_orcid_check/; the counts go to logs/21_age_orcid_check.json)
  orcid_check.csv   one row per author: November, raw and corrected first year; the
                    earliest year of the works, educations and employments in ORCID;
                    the distance of the corrected and raw first years to ORCID's
  cache/orcid_activities.jsonl   the ORCID answers

Rules (parameters in config/config.yaml, academic_age)
  - Authors: test_ids, plus orcid_check_random authors drawn with seed among those
    with an ORCID and with dropped years.
  - ORCID: GET https://pub.orcid.org/v3.0/<orcid>/activities. The earliest
    publication year of its works, and the earliest start year of its
    educations and employments.
  - orcid_first_year: the earliest work year (the education or employment start
    when the record has no dated works). The distances are first year - orcid_first_year.

Usage (from elixir_papers_authors/)
  python scripts/21_age_orcid_check.py
"""
import pandas as pd

from common import INPUTS, config, get_json, read_table, step_folder, write_log, write_table

STEP = "21_age_orcid_check"
NOVEMBER_TABLE = INPUTS / "topic_analysis" / "data" / "elixir_authors_academic_age.csv"


def year_of(date):
    """The year of an ORCID date ({"year": {"value": "2004"}, ...}), or None."""
    try:
        return int(((date or {}).get("year") or {}).get("value"))
    except (TypeError, ValueError):
        return None


def orcid_years(orcid):
    """(works years, education start years, employment start years) of an ORCID record."""
    record = get_json("orcid_activities", orcid, f"https://pub.orcid.org/v3.0/{orcid}/activities",
                      headers={"Accept": "application/json"})
    if record is None:
        return None
    works = []
    for group in ((record.get("works") or {}).get("group") or []):
        for summary in group.get("work-summary") or []:
            year = year_of(summary.get("publication-date"))
            if year is not None:
                works.append(year)
    starts = {}
    for kind in ["educations", "employments"]:
        starts[kind] = []
        for group in ((record.get(kind) or {}).get("affiliation-group") or []):
            for summary in group.get("summaries") or []:
                item = summary.get(kind[:-1] + "-summary") or {}
                year = year_of(item.get("start-date"))
                if year is not None:
                    starts[kind].append(year)
    return works, starts["educations"], starts["employments"]


def main():
    settings = config()["academic_age"]
    ages = read_table(step_folder("18_academic_age") / "elixir_authors_academic_age.csv")
    november = read_table(NOVEMBER_TABLE)
    november_first = dict(zip(november["openalex_author_id"], november["first_pub_year"]))

    named = ages[ages["openalex_author_id"].isin(settings["test_ids"])]
    pool = ages[(ages["orcid"] != "") & (ages["dropped_years"] != "")
                & ~ages["openalex_author_id"].isin(settings["test_ids"])]
    chosen = pd.concat([named.assign(why="named"),
                        pool.sample(n=settings["orcid_check_random"], random_state=settings["seed"])
                        .assign(why="random, with dropped years")])

    rows = []
    for _, author in chosen.iterrows():
        row = {"openalex_author_id": author["openalex_author_id"], "author_name": author["author_name"],
               "orcid": author["orcid"], "why": author["why"],
               "november_first_pub_year": november_first.get(author["openalex_author_id"], ""),
               "first_pub_year_raw": author["first_pub_year_raw"], "first_pub_year": author["first_pub_year"],
               "dropped_years": author["dropped_years"], "orcid_n_dated_works": "", "orcid_first_work_year": "",
               "orcid_first_education_year": "", "orcid_first_employment_year": "", "orcid_first_year": "",
               "corrected_minus_orcid": "", "raw_minus_orcid": ""}
        years = orcid_years(author["orcid"]) if author["orcid"] != "" else None
        if years is not None:
            works, educations, employments = years
            row["orcid_n_dated_works"] = str(len(works))
            row["orcid_first_work_year"] = str(min(works)) if works else ""
            row["orcid_first_education_year"] = str(min(educations)) if educations else ""
            row["orcid_first_employment_year"] = str(min(employments)) if employments else ""
            reference = min(works) if works else (min(educations + employments) if educations + employments else None)
            if reference is not None:
                row["orcid_first_year"] = str(reference)
                if author["first_pub_year"] != "":
                    row["corrected_minus_orcid"] = str(int(author["first_pub_year"]) - reference)
                if author["first_pub_year_raw"] != "":
                    row["raw_minus_orcid"] = str(int(author["first_pub_year_raw"]) - reference)
        rows.append(row)
    table = pd.DataFrame(rows)
    write_table(table, step_folder(STEP) / "orcid_check.csv")

    compared = table[table["corrected_minus_orcid"] != ""]
    write_log(STEP, {
        "authors": len(table),
        "with_orcid_year": len(compared),
        "corrected_within_5_years_of_orcid": int((compared["corrected_minus_orcid"].astype(int).abs() <= 5).sum()),
        "raw_within_5_years_of_orcid": int((compared["raw_minus_orcid"].astype(int).abs() <= 5).sum()),
    })


if __name__ == "__main__":
    main()
