"""The final table: one row per paper and author, with every variable.

Not a November step: the table to analyse. Each authorship of an ELIXIR paper
(step 8) with the variables of its paper, its BIP! indicators, its person,
gender (step 22, and November's to compare), corrected academic age (step 18)
and corrected affiliation summaries (step 19), in one file.

Reads
  results/22_gender/elixir_persons_gender.tsv                    gender (prenomen, today's IDs)
  results/08_final_tables/elixir_works_metadata_openalex.csv     the papers
  results/08_final_tables/elixir_all_authors_openalex.csv        the authorships
  results/09_unique_authors/elixir_unique_authors.csv            the persons (names split, is_person)
  results/18_academic_age/elixir_authors_academic_age.csv        the corrected academic age
  results/19_affiliations_clean/elixir_author_affiliation_summary_fullcareer.csv   whole career
  results/19_affiliations_clean/elixir_author_affiliation_summary.csv              2013-2026
  inputs/topic_analysis/data/elixir_works_metadata_openalex_bip.csv              BIP! (November)
  inputs/topic_analysis/data/elixir_unique_authors_dedup_countries_gender.tsv    gender (November, to compare)

Writes (in results/23_big_table/; the counts go to logs/23_big_table.json)
  elixir_authorships_all_variables.csv   one row per authorship; the columns, by block:
    row_id, openalex_work_id, openalex_author_id, orcid     the identifiers
    paper_*     every column of the papers table (step 8)
    bip_*       the BIP! indicators and classes (none for the 6 papers completed by hand)
    the authorship: author_order, author_position, is_corresponding, author_name,
                raw_author_name, institutions, countries, raw_affiliations, orcid_source
    person_*    the person (step 9): first and last name, is_person, note
    gender, gender_llm_confidence, gender_reasoning_code, gender_dict_bypass, gender_model   (step 22)
    gender_november, gender_november_match   November's gender (see Rules)
    age_*       academic age (step 18), and at the paper: age_at_paper, researcher_stage
    career_*    whole-career affiliation summary (step 19)
    window_*    2013-2026 affiliation summary (step 19)
  columns.csv   every column with its block and the table it comes from

Rules
  - gender: step 22, joined by the person's key (the OpenAlex ID, or
    "name:<full_name>" for an authorship without ID).
  - gender_november: the November table of persons (the one every analysis
    read), whose OpenAlex IDs are November's. Matched, in this order
    (gender_november_match): "openalex id" (the person's ID or one of their
    other_openalex_ids), "orcid", "name" (full name without accents, case or
    punctuation; only when it names one person), else "none".
  - age_at_paper = publication year - age_first_pub_year; researcher_stage as
    the November analysis: R1 0-4, R2 5-10, R3 11-20, R4 21 or more,
    "implausible" below 0 or above 60, "unknown" without an age.

Usage (from elixir_papers_authors/)
  python scripts/23_big_table.py
"""
import re
import unicodedata

import pandas as pd

from common import INPUTS, read_table, step_folder, write_log, write_table

STEP = "23_big_table"
GENDER_NOW = {"gender": "gender", "llm_confidence": "gender_llm_confidence",
              "reasoning_code": "gender_reasoning_code", "dict_bypass": "gender_dict_bypass", "model": "gender_model"}
BIP_COLUMNS = ["popularity", "pop_class", "influence", "inf_class", "impulse", "imp_class", "cc", "cc_class",
               "bip_db_version"]
AUTHORSHIP_COLUMNS = ["author_order", "author_position", "is_corresponding", "author_name", "raw_author_name",
                      "institutions", "countries", "raw_affiliations", "orcid_source"]
PERSON_COLUMNS = ["first_name", "last_name", "full_name", "is_person", "note", "first_name_source"]
GENDER_COLUMNS = {"gender": "gender_november"}  # November's table: only to compare
AGE_COLUMNS = ["first_pub_year", "first_pub_year_raw", "last_pub_year", "academic_age", "dropped_years",
               "n_works_dropped"]
SUMMARY_KEYS = ["openalex_author_id", "author_name", "orcid", "window"]


def short_id(value):
    """'https://openalex.org/A123' -> 'A123'; 'https://orcid.org/0000-...' -> '0000-...'."""
    return value.strip().split("/")[-1]


def normal_name(name):
    """'Marie‐José Núñez' -> 'marie jose nunez': no accents, case or punctuation."""
    text = unicodedata.normalize("NFKD", name)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def stage(age):
    """The researcher stage of the November analysis."""
    if age is None:
        return "unknown"
    if age < 0 or age > 60:
        return "implausible"
    if age <= 4:
        return "R1"
    if age <= 10:
        return "R2"
    if age <= 20:
        return "R3"
    return "R4"


def gender_index(persons):
    """Three lookups to a gender row: by OpenAlex ID, by ORCID, by name (names of one person only)."""
    by_id, by_orcid, by_name, name_count = {}, {}, {}, {}
    for _, person in persons.iterrows():
        row = {new: person[old] for old, new in GENDER_COLUMNS.items()}
        for author_id in [person["oa_author_id"]] + re.split(r"[;|,\s]+", person["other_openalex_ids"]):
            if author_id.strip():
                by_id.setdefault(short_id(author_id), row)
        if person["orcid"]:
            by_orcid.setdefault(short_id(person["orcid"]), row)
        name = normal_name(person["full_name"])
        if name:
            name_count[name] = name_count.get(name, 0) + 1
            by_name[name] = row
    for name, count in name_count.items():
        if count > 1:
            del by_name[name]  # two persons with this name: the name says nothing
    return by_id, by_orcid, by_name


def prefixed(table, prefix, key, skip):
    """table with its columns renamed prefix + name, but key (kept) and the columns of skip (dropped)."""
    keep = [c for c in table.columns if c == key or c not in skip]
    return table[keep].rename(columns={c: prefix + c for c in keep if c != key})


def main():
    works = read_table(step_folder("08_final_tables") / "elixir_works_metadata_openalex.csv")
    authorships = read_table(step_folder("08_final_tables") / "elixir_all_authors_openalex.csv")
    persons = read_table(step_folder("09_unique_authors") / "elixir_unique_authors.csv")
    ages = read_table(step_folder("18_academic_age") / "elixir_authors_academic_age.csv")
    career = read_table(step_folder("19_affiliations_clean") / "elixir_author_affiliation_summary_fullcareer.csv")
    window = read_table(step_folder("19_affiliations_clean") / "elixir_author_affiliation_summary.csv")
    bip = read_table(INPUTS / "topic_analysis" / "data" / "elixir_works_metadata_openalex_bip.csv")
    genders = read_table(INPUTS / "topic_analysis" / "data" / "elixir_unique_authors_dedup_countries_gender.tsv")
    gender_now = read_table(step_folder("22_gender") / "elixir_persons_gender.tsv")

    # 1. The identifiers and the authorship
    table = authorships[["row_id", "openalex_work_id", "openalex_author_id", "orcid"] + AUTHORSHIP_COLUMNS].copy()
    table["openalex_author_id"] = table["openalex_author_id"].map(short_id)
    table["orcid"] = table["orcid"].map(short_id)
    table["openalex_work_id"] = table["openalex_work_id"].map(short_id)

    # 2. The paper and its BIP! indicators
    table = table.merge(prefixed(works, "paper_", "row_id", {"openalex_work_id"}), on="row_id", how="left")
    table = table.merge(prefixed(bip[["row_id"] + BIP_COLUMNS], "bip_", "row_id", set()), on="row_id", how="left")

    # 3. The person (authors with an ID; those without one have only their authorship)
    people = persons[persons["openalex_author_id"] != ""].drop_duplicates("openalex_author_id")
    table = table.merge(prefixed(people[["openalex_author_id"] + PERSON_COLUMNS], "person_", "openalex_author_id",
                                 set()), on="openalex_author_id", how="left")

    # 4. Gender of step 22, by the person's key
    table["person_key"] = [author_id if author_id else "name:" + name.replace("‐", "-").replace("‑", "-")
                           for author_id, name in zip(table["openalex_author_id"], table["author_name"])]
    now = gender_now[["person_key"] + [c for c in GENDER_NOW if c in gender_now.columns]].rename(columns=GENDER_NOW)
    table = table.merge(now, on="person_key", how="left").drop(columns="person_key")

    # November's gender, to compare: by OpenAlex ID, then ORCID, then name
    by_id, by_orcid, by_name = gender_index(genders)
    found, how = [], []
    for _, row in table.iterrows():
        for lookup, key, label in [(by_id, row["openalex_author_id"], "openalex id"),
                                   (by_orcid, row["orcid"], "orcid"),
                                   (by_name, normal_name(row["author_name"]), "name")]:
            if key and key in lookup:
                found.append(lookup[key])
                how.append(label)
                break
        else:
            found.append({})
            how.append("none")
    gender = pd.DataFrame(found, index=table.index, columns=list(GENDER_COLUMNS.values()))
    table = pd.concat([table, gender], axis=1)
    table["gender_november_match"] = how

    # 5. Academic age, and the age and stage at the paper
    table = table.merge(prefixed(ages[["openalex_author_id"] + AGE_COLUMNS], "age_", "openalex_author_id", set()),
                        on="openalex_author_id", how="left")
    at_paper, stages = [], []
    for year, first in zip(table["paper_publication_year"], table["age_first_pub_year"]):
        age = None
        if str(year).strip() and str(first).strip() and first == first:  # first == first: not NaN
            age = int(float(year)) - int(float(first))
        at_paper.append("" if age is None else str(age))
        stages.append(stage(age))
    table["age_at_paper"] = at_paper
    table["researcher_stage"] = stages

    # 6. Affiliation summaries
    table = table.merge(prefixed(career, "career_", "openalex_author_id", set(SUMMARY_KEYS)),
                        on="openalex_author_id", how="left")
    table = table.merge(prefixed(window, "window_", "openalex_author_id", set(SUMMARY_KEYS)),
                        on="openalex_author_id", how="left")
    table = table.fillna("")

    out = step_folder(STEP)
    write_table(table, out / "elixir_authorships_all_variables.csv")
    blocks = []
    for column in table.columns:
        block, source = "authorship", "step 08 authorships"
        for prefix, name, origin in [("paper_", "paper", "step 08 papers"), ("bip_", "BIP!", "November BIP! table"),
                                     ("person_", "person", "step 09"), ("gender", "gender", "step 22 (prenomen)"),
                                     ("gender_november", "gender", "November gender table"),
                                     ("age_", "academic age", "step 18"), ("researcher_stage", "academic age", "step 23"),
                                     ("career_", "affiliations, whole career", "step 19"),
                                     ("window_", "affiliations, 2013-2026", "step 19")]:
            if column.startswith(prefix):
                block, source = name, origin
        blocks.append({"column": column, "block": block, "source": source})
    write_table(pd.DataFrame(blocks), out / "columns.csv")

    write_log(STEP, {
        "rows": len(table),
        "columns": len(table.columns),
        "papers": int(table["row_id"].nunique()),
        "authors_with_id": int(table.loc[table["openalex_author_id"] != "", "openalex_author_id"].nunique()),
        "with_bip": int((table["bip_cc"] != "").sum()),
        "gender": {k: int(v) for k, v in table["gender"].value_counts().items()},
        "gender_november_match": {k: int(v) for k, v in table["gender_november_match"].value_counts().items()},
        "gender_same_as_november": int(((table["gender"] == table["gender_november"])
                                        & (table["gender"] != "")).sum()),
        "with_academic_age": int((table["age_first_pub_year"] != "").sum()),
        "researcher_stage": {k: int(v) for k, v in table["researcher_stage"].value_counts().items()},
    })


if __name__ == "__main__":
    main()
