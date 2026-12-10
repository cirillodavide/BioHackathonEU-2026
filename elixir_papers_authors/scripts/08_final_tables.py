"""Flag the duplicates and write the final works and authors tables.

Step 8 of the November work (path B; steps 3 to 7 of the data guide end here).
The November works table has 69 columns, 44 more than fetch_openalex.py makes
(abstract, MeSH terms, APC, funders, per-paper author lists...): a later version
of that script, not found, read them from the same OpenAlex records. This step
builds them from the records kept by steps 4 and 5, flags the duplicate rows
(keep_for_index), and writes the authors table (without gender, which step 10
adds).

Reads
  results/01_fine_papers/elixir_fine_probably_fine.csv   the sheet: DOI, EuroPMC ID, title, year
  results/07_preprints/works.csv                         the works with their preprint columns
  results/04_full_authors/works_raw.jsonl                the OpenAlex records of the searches
  results/05_hand_papers/works_raw.jsonl                 the OpenAlex records of the papers done by hand
  results/06_orcids/authorships.csv                      every authorship, with orcid_source
  curation/hand_papers.csv                               title, abstract and no_metrics of the posters
  curation/hand_authorships.csv                          DOI, title and year typed on the hand papers' authors

Writes (in results/08_final_tables/; the counts go to logs/08_final_tables.json)
  elixir_works_metadata_openalex.csv   one row per row of the list (1,332 in November), 69 columns
  elixir_all_authors_openalex.csv      one row per authorship, the November columns but gender

Rules (columns as in the November tables)
  - Paper metadata comes from the OpenAlex record: title (display_name), source,
    ISSN-L, publisher (host organisation), abstract (rebuilt from the inverted
    index), FWCI, citations, references, related works, percentiles, topics,
    keywords, MeSH terms, SDGs, open access, APC in USD, funders, awards
    ("funder:award id"), counts by year (JSON). Lists are joined with "; ".
  - Per-paper author lists follow author order and are joined with " | ":
    names, printed names, ORCIDs, OpenAlex IDs, ORCID sources, countries,
    institutions, affiliations; first and last author; corresponding authors.
  - The posters (no_metrics) keep their own title and abstract and have no
    citations, topics, keywords, MeSH, SDGs, APC or funders.
  - Duplicates: a preprint whose published version is another row of the list
    is "preprint; published version in list", a duplicate of that row. Of the
    other rows with the same OpenAlex work, the lowest row_id is kept and the
    rest are "same OpenAlex work as another row". The two posters share the
    abstract book's work and are both kept. keep_for_index = no for duplicates.
  - The authors table takes DOI, title and year from the sheet (for the papers
    completed by hand, those typed in November, from curation/), the OpenAlex
    work ID as a URL, TRUE/FALSE for is_corresponding (as in the November
    table), and is_preprint and keep_for_index from the works table.

Usage (from elixir_papers_authors/)
  python scripts/08_final_tables.py
"""
import json

import pandas as pd

from common import CURATION, read_table, step_folder, write_log, write_table

STEP = "08_final_tables"
WORKS_COLUMNS = [
    "row_id", "elixir_doi", "europepmc_id", "openalex_work_id", "doi", "match_method", "is_preprint", "title",
    "publication_year", "publication_date", "type", "language", "source", "source_type", "issn_l", "publisher",
    "n_authors", "first_author", "last_author", "corresponding_authors", "authors_full", "authors_raw",
    "authors_orcid", "authors_openalex_id", "authors_orcid_source", "n_authors_with_orcid", "authors_countries",
    "authors_institutions", "authors_affiliations", "institutions", "institutions_count", "countries",
    "countries_count", "abstract", "fwci", "cited_by_count", "cites_referenced_works", "related_works_count",
    "citation_percentile", "top_1_percent", "top_10_percent", "topic", "topic_score", "subfield", "field",
    "domain", "all_topics", "keywords", "mesh_terms", "sdgs", "is_oa", "oa_status", "oa_url", "apc_list_usd",
    "apc_paid_usd", "funders", "awards", "award_ids", "is_retracted", "counts_by_year", "published_status",
    "published_doi", "published_journal", "published_year", "published_evidence", "published_version_row_id",
    "keep_for_index", "duplicate_of_row_id", "duplicate_reason"]
NO_METRICS = ["corresponding_authors", "fwci", "cited_by_count", "cites_referenced_works", "related_works_count",
              "citation_percentile", "top_1_percent", "top_10_percent", "topic", "topic_score", "subfield", "field",
              "domain", "all_topics", "keywords", "mesh_terms", "sdgs", "apc_list_usd", "apc_paid_usd", "funders",
              "awards", "award_ids", "counts_by_year"]
PUBLISHED_COLUMNS = ["published_status", "published_doi", "published_journal", "published_year",
                     "published_evidence", "published_version_row_id"]
AUTHOR_COLUMNS = ["row_id", "doi", "europepmc_id", "title", "pub_year", "openalex_work_id", "match_method",
                  "author_order", "n_authors", "author_position", "is_corresponding", "author_name",
                  "raw_author_name", "orcid", "openalex_author_id", "institutions", "countries",
                  "raw_affiliations", "is_preprint", "orcid_source", "keep_for_index"]


# --- Small helpers: values written as November wrote them -----------------------------

def text(value):
    """A JSON value as a cell: '' for None, 'true'/'false' for booleans, the text of anything else."""
    if value is None:
        return ""
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def short(url):
    """'https://openalex.org/A5040695447' -> 'A5040695447' (the last part of a URL)."""
    if url == "":
        return ""
    return url.split("/")[-1]


def distinct(values):
    """The values without repetitions or empty ones, in their first order."""
    seen = []
    for value in values:
        if value != "" and value not in seen:
            seen.append(value)
    return seen


def names_of(items, field="display_name"):
    """'; '-joined names of a list of OpenAlex objects (topics, keywords, funders...)."""
    names = []
    for item in items:
        names.append(item.get(field) or "")
    return "; ".join(names)


def abstract_text(inverted_index):
    """OpenAlex keeps the abstract as {'word': [positions]}; this puts the words back in order."""
    if not inverted_index:
        return ""
    words = []
    for word in inverted_index:
        for position in inverted_index[word]:
            words.append((position, word))
    words.sort()
    text_words = []
    for position, word in words:
        text_words.append(word)
    return " ".join(text_words)


# --- The columns of one paper ----------------------------------------------------------

def record_columns(work):
    """The metadata columns of one paper, from its OpenAlex record."""
    source = (work.get("primary_location") or {}).get("source") or {}
    topic = work.get("primary_topic") or {}
    percentile = work.get("citation_normalized_percentile") or {}
    access = work.get("open_access") or {}
    mesh_names = []
    for mesh in work.get("mesh") or []:
        mesh_names.append(mesh.get("descriptor_name"))
    awards = []
    award_ids = []
    for award in work.get("awards") or []:
        if award.get("display_name"):
            awards.append(award["display_name"])
        award_ids.append((award.get("funder_display_name") or "") + ":" + (award.get("funder_award_id") or ""))
    doi = (work.get("doi") or "").lower().replace("https://doi.org/", "")
    return {
        "openalex_work_id": short(work.get("id") or ""),
        "doi": doi,
        "title": text(work.get("display_name")),
        "publication_year": text(work.get("publication_year")),
        "publication_date": text(work.get("publication_date")),
        "type": text(work.get("type")),
        "language": text(work.get("language")),
        "source": text(source.get("display_name")),
        "source_type": text(source.get("type")),
        "issn_l": text(source.get("issn_l")),
        "publisher": text(source.get("host_organization_name")),
        "abstract": abstract_text(work.get("abstract_inverted_index")),
        "fwci": text(work.get("fwci")),
        "cited_by_count": text(work.get("cited_by_count")),
        "cites_referenced_works": text(work.get("referenced_works_count")),
        "related_works_count": str(len(work.get("related_works") or [])),
        "citation_percentile": text(percentile.get("value")),
        "top_1_percent": text(percentile.get("is_in_top_1_percent")),
        "top_10_percent": text(percentile.get("is_in_top_10_percent")),
        "topic": text(topic.get("display_name")),
        "topic_score": text(topic.get("score")),
        "subfield": text((topic.get("subfield") or {}).get("display_name")),
        "field": text((topic.get("field") or {}).get("display_name")),
        "domain": text((topic.get("domain") or {}).get("display_name")),
        "all_topics": names_of(work.get("topics") or []),
        "keywords": names_of(work.get("keywords") or []),
        "mesh_terms": "; ".join(distinct(mesh_names)),
        "sdgs": names_of(work.get("sustainable_development_goals") or []),
        "is_oa": text(access.get("is_oa")),
        "oa_status": text(access.get("oa_status")),
        "oa_url": text(access.get("oa_url")),
        "apc_list_usd": text((work.get("apc_list") or {}).get("value_usd")),
        "apc_paid_usd": text((work.get("apc_paid") or {}).get("value_usd")),
        "funders": names_of(work.get("funders") or []),
        "awards": "; ".join(awards),
        "award_ids": "; ".join(award_ids),
        "is_retracted": text(work.get("is_retracted")),
        "counts_by_year": json.dumps(work.get("counts_by_year") or [], separators=(",", ":")),
    }


def author_columns(authors):
    """The per-paper author columns, from the authorships of one paper (a list of rows, in order)."""
    names, raw_names, orcids, author_ids, orcid_sources = [], [], [], [], []
    countries_per_author, institutions_per_author, affiliations = [], [], []
    corresponding = []
    all_institutions, all_countries = [], []
    with_orcid = 0
    for author in authors:
        names.append(author["author_name"])
        raw_names.append(author["raw_author_name"])
        orcids.append(short(author["orcid"]))
        author_ids.append(short(author["author_id"]))
        orcid_sources.append(author["orcid_source"])
        countries_per_author.append(author["countries"])
        institutions_per_author.append(author["institutions"])
        affiliations.append(author["raw_affiliations"])
        if author["is_corresponding"].lower() == "true":
            corresponding.append(author["author_name"])
        if author["orcid"] != "":
            with_orcid += 1
        for institution in author["institutions"].split("; "):
            all_institutions.append(institution)
        for country in author["countries"].split("; "):
            all_countries.append(country)
    first_author, last_author = "", ""
    if names:
        first_author = names[0]
        last_author = names[-1]
    return {
        "n_authors": str(len(authors)),
        "first_author": first_author,
        "last_author": last_author,
        "corresponding_authors": " | ".join(corresponding),
        "authors_full": " | ".join(names),
        "authors_raw": " | ".join(raw_names),
        "authors_orcid": " | ".join(orcids),
        "authors_openalex_id": " | ".join(author_ids),
        "authors_orcid_source": " | ".join(orcid_sources),
        "n_authors_with_orcid": str(with_orcid),
        "authors_countries": " | ".join(countries_per_author),
        "authors_institutions": " | ".join(institutions_per_author),
        "authors_affiliations": " | ".join(affiliations),
        "institutions": "; ".join(distinct(all_institutions)),
        "institutions_count": str(len(distinct(all_institutions))),
        "countries": "; ".join(distinct(all_countries)),
        "countries_count": str(len(distinct(all_countries))),
    }


# --- Duplicates ----------------------------------------------------------------------

def row_order(row):
    """Sort key of a row: '1110_P14.020D' comes after 1109 and before 1111."""
    return (int(row["row_id"].split("_")[0]), row["row_id"])


def author_number(author):
    """Sort key of an authorship: its position in the author list, as a number."""
    return int(author["author_order"])


def flag_duplicates(rows, posters):
    """Fill keep_for_index, duplicate_of_row_id and duplicate_reason of every row (a list of dicts)."""
    # 1. A preprint whose published version is in the list gives way to it
    for row in rows:
        row["duplicate_of_row_id"] = ""
        row["duplicate_reason"] = ""
        if row["published_version_row_id"] != "":
            row["duplicate_of_row_id"] = row["published_version_row_id"]
            row["duplicate_reason"] = "preprint; published version in list"

    # 2. Of the other rows with the same OpenAlex work, the lowest row_id stays (the posters stay both)
    rows_of_work = {}  # {OpenAlex work: rows not yet flagged}
    for row in rows:
        if row["row_id"] in posters or row["duplicate_reason"] != "":
            continue
        if row["openalex_work_id"] not in rows_of_work:
            rows_of_work[row["openalex_work_id"]] = []
        rows_of_work[row["openalex_work_id"]].append(row)
    for work_id in rows_of_work:
        group = sorted(rows_of_work[work_id], key=row_order)
        kept = group[0]
        for row in group[1:]:
            row["duplicate_of_row_id"] = kept["row_id"]
            row["duplicate_reason"] = "same OpenAlex work as another row"

    for row in rows:
        if row["duplicate_reason"] == "":
            row["keep_for_index"] = "yes"
        else:
            row["keep_for_index"] = "no"


# --- Main ----------------------------------------------------------------------------

def main():
    sheet = read_table(step_folder("01_fine_papers") / "elixir_fine_probably_fine.csv").set_index("row_id")
    works = read_table(step_folder("07_preprints") / "works.csv")
    authorships = read_table(step_folder("06_orcids") / "authorships.csv")
    hand = read_table(CURATION / "hand_papers.csv").set_index("row_id")
    posters = []
    for row_id in hand.index:
        if hand.at[row_id, "no_metrics"] == "yes":
            posters.append(row_id)

    # The OpenAlex record of every row
    records = {}
    for step in ["04_full_authors", "05_hand_papers"]:
        with open(step_folder(step) / "works_raw.jsonl", encoding="utf-8") as f:
            for line in f:
                record = json.loads(line)
                records[record["row_id"]] = record["work"]

    # The authorships of every row, in author order
    authors_of_row = {}  # {row_id: list of authorship rows}
    for _, author in authorships.iterrows():
        if author["row_id"] not in authors_of_row:
            authors_of_row[author["row_id"]] = []
        authors_of_row[author["row_id"]].append(author)
    for row_id in authors_of_row:
        authors_of_row[row_id].sort(key=author_number)

    # 1. One row per paper
    rows = []
    for _, work in works.iterrows():
        row_id = work["row_id"]
        sheet_row = sheet.loc[row_id.split("_")[0]]
        row = {"row_id": row_id, "elixir_doi": sheet_row["doi_clean"], "europepmc_id": sheet_row["EuroPMC ID (pmid)"],
               "match_method": work["match_method"], "is_preprint": work["is_preprint"]}
        row.update(record_columns(records[row_id]))
        row.update(author_columns(authors_of_row.get(row_id, [])))
        for column in PUBLISHED_COLUMNS:
            row[column] = work[column]
        # The decisions recorded for the papers completed by hand
        if row_id in hand.index and hand.at[row_id, "title"] != "":
            row["title"] = hand.at[row_id, "title"]
            row["abstract"] = hand.at[row_id, "abstract"]
        if row_id in posters:
            for column in NO_METRICS:
                row[column] = ""
        rows.append(row)

    # 2. Duplicates
    flag_duplicates(rows, posters)
    table = pd.DataFrame(rows)[WORKS_COLUMNS]

    # 3. The authors table: the authorships with the paper's columns as November wrote them
    paper = table.set_index("row_id")
    typed = read_table(CURATION / "hand_authorships.csv").drop_duplicates("row_id").set_index("row_id")
    columns = {"doi": [], "europepmc_id": [], "title": [], "pub_year": [], "match_method": [],
               "is_preprint": [], "keep_for_index": [], "orcid": [], "openalex_author_id": []}
    for _, author in authorships.iterrows():
        row_id = author["row_id"]
        sheet_row = sheet.loc[row_id.split("_")[0]]
        if row_id in typed.index:  # the papers completed by hand carry what November typed
            columns["doi"].append(typed.at[row_id, "doi"])
            columns["title"].append(typed.at[row_id, "title"])
            columns["pub_year"].append(typed.at[row_id, "pub_year"])
        else:
            columns["doi"].append(sheet_row["doi_clean"])
            columns["title"].append(sheet_row["Article Title"])
            columns["pub_year"].append(sheet_row["Pub Year"].removesuffix(".0"))
        columns["europepmc_id"].append(sheet_row["EuroPMC ID (pmid)"])
        columns["match_method"].append(paper.at[row_id, "match_method"])
        columns["is_preprint"].append(paper.at[row_id, "is_preprint"])
        columns["keep_for_index"].append(paper.at[row_id, "keep_for_index"])
        columns["orcid"].append(short(author["orcid"]))
        columns["openalex_author_id"].append(short(author["author_id"]))
    authors_table = authorships.copy()
    for name in columns:
        authors_table[name] = columns[name]
    authors_table["is_corresponding"] = authors_table["is_corresponding"].str.upper()
    authors_table = authors_table[AUTHOR_COLUMNS]

    out = step_folder(STEP)
    write_table(table, out / "elixir_works_metadata_openalex.csv")
    write_table(authors_table, out / "elixir_all_authors_openalex.csv")
    reasons = list(table["duplicate_reason"])
    write_log(STEP, {
        "works": len(table),
        "kept_for_index": reasons.count(""),
        "duplicates_preprint": reasons.count("preprint; published version in list"),
        "duplicates_same_work": reasons.count("same OpenAlex work as another row"),
        "authorships": len(authors_table),
    })


if __name__ == "__main__":
    main()
