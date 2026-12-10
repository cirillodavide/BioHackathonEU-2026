"""Affiliation history of every author, and how much each one moved.

Step 11 of the November work (path B; "Affiliations and mobility" in the data
guide). For every OpenAlex author ID, the institutions and years OpenAlex
records (the affiliations of the author), and a summary of mobility since
ELIXIR's founding (December 2013, counted from the year 2013) and over the
whole career. The script was not found; the rules below are read from the
November tables, and the ones marked (inferred) were checked against them.

Reads
  results/09_unique_authors/elixir_unique_authors.csv       the authors and their ELIXIR papers
  results/10_first_gender/elixir_all_authors_openalex.csv   the institutions on their ELIXIR papers

Writes (in results/11_affiliations/; the counts go to logs/11_affiliations.json)
  elixir_author_affiliation_history.csv            one row per author and institution
  elixir_author_affiliation_summary.csv            one row per author, years 2013-2026
  elixir_author_affiliation_summary_fullcareer.csv one row per author, all years
  cache/openalex_authors.jsonl                     the OpenAlex author records

Rules
  - Records: GET /authors?filter=openalex:<A1>|…&per-page=200, 50 IDs at a time.
  - History: one row per institution in the author's affiliations, with its
    years (sorted, space-separated), first and last year and number of years;
    sorted by institution ID as text.
  - In each summary, an active year is a year with at least one affiliation.
    (inferred) A year-to-year change is a pair of consecutive active years whose
    set of institutions differs; changes_per_year divides by span_years.
    mean_years_per_affiliation = (span_years + 1) / affiliations. A stable
    affiliation has two years or more within the summary's years; stable
    changes, means and rates use only the years with a stable affiliation. The
    main institution of a year is, of that year's stable affiliations, the one
    with most years (ties: the first in the history table); its sequence gives
    the main institutions, moves, countries and country moves;
    internationally_mobile = yes when there is more than one main country.
    flag_possible_merged_profile = yes with 21 or more simultaneous
    affiliations or 51 or more affiliations (inferred: 99.8% of November rows).
  - affiliation_history: "<institution> (<first>-<last>)", or "(<year>)" for one
    year, sorted by first year, then by the order of the history table.
  - Years and counts are written as November wrote them (2013.0 in the window
    table; 2013 in the whole-career one); rates with 3 decimals, means with 2.
  - Not exact against the November history (11,097 authors): the main
    institution of a year (its path matches for 65% of the authors, the counts
    of main institutions and moves for 97%) and the merged-profile flag (99.6%).
    Everything else gives the November value for every author.

Usage (from elixir_papers_authors/)
  python scripts/11_affiliations.py
"""
import time

import pandas as pd
import requests

from common import load_cache, read_table, save_answer, step_folder, write_log, write_table

STEP = "11_affiliations"
FIRST_YEAR = 2013
WINDOW = "Dec 2013 (year 2013) - 2026"
WINDOW_COLUMNS = [
    "openalex_author_id", "author_name", "orcid", "works_count", "window", "n_elixir_papers",
    "n_affiliations_in_elixir_papers", "elixir_institutions", "last_known_institutions", "first_year", "last_year",
    "span_years", "n_active_years", "n_affiliations", "n_countries", "countries", "max_simultaneous_affiliations",
    "n_year_to_year_changes", "changes_per_year", "mean_years_per_affiliation", "n_new_affiliations_after_first_year",
    "n_stable_affiliations", "n_stable_changes", "stable_changes_per_year", "stable_mean_years_per_affiliation",
    "n_main_institutions", "n_main_institution_moves", "main_moves_per_year", "years_per_main_institution",
    "n_main_countries", "n_country_moves", "country_moves_per_year", "internationally_mobile",
    "main_institution_path", "affiliation_history", "flag_possible_merged_profile"]
CAREER_COLUMNS = [
    "openalex_author_id", "author_name", "orcid", "works_count", "n_elixir_papers", "n_affiliations",
    "n_stable_affiliations", "n_affiliations_in_elixir_papers", "n_year_to_year_changes", "changes_per_year",
    "n_stable_changes", "stable_changes_per_year", "mean_years_per_affiliation", "stable_mean_years_per_affiliation",
    "flag_possible_merged_profile", "n_countries", "countries", "first_year", "last_year", "span_years",
    "n_active_years", "n_new_affiliations_after_first_year", "max_simultaneous_affiliations", "last_known_institutions",
    "affiliation_history", "elixir_institutions", "n_main_institutions", "n_main_institution_moves",
    "main_moves_per_year", "years_per_main_institution", "n_main_countries", "n_country_moves",
    "country_moves_per_year", "internationally_mobile", "main_institution_path"]
# Counts written without decimals in the whole-career table (the window table writes 2013.0)
CAREER_INTEGERS = ["first_year", "last_year", "span_years", "n_active_years", "n_affiliations", "n_countries",
                   "max_simultaneous_affiliations", "n_year_to_year_changes", "n_new_affiliations_after_first_year",
                   "n_stable_affiliations", "n_stable_changes"]


# --- OpenAlex author records, with a cache --------------------------------------------

def author_records(ids):
    """{author ID: OpenAlex record}: from cache/openalex_authors.jsonl, the missing ones asked 50 at a time."""
    saved = load_cache("openalex_authors")
    missing = []
    for author_id in ids:
        if author_id not in saved:
            missing.append(author_id)
    for start in range(0, len(missing), 50):
        chunk = missing[start:start + 50]
        params = {"filter": "openalex:" + "|".join(chunk), "per-page": 200}
        for attempt in range(6):
            response = requests.get("https://api.openalex.org/authors", params=params, timeout=60)
            if response.status_code == 200:
                break
            time.sleep(2 ** attempt)
        for record in response.json().get("results", []):
            save_answer("openalex_authors", record["id"].split("/")[-1], record)
        time.sleep(0.12)
    return load_cache("openalex_authors")


# --- Writing numbers as November did --------------------------------------------------

def without_trailing_zero(number):
    """2.0 -> '2', 0.667 -> '0.667' (the whole-career table writes numbers like this)."""
    text = str(number)
    if text.endswith(".0"):
        text = text[:-2]
    return text


def ratio(numerator, denominator, decimals, drop_zero):
    """numerator / denominator, rounded; '' when the denominator is 0."""
    if denominator == 0:
        return ""
    value = round(numerator / denominator, decimals)
    if drop_zero:
        return without_trailing_zero(value)
    return str(value)


def count_text(value, name, career):
    """A count as November wrote it: 2013 in the whole-career table (some columns), else 2013.0."""
    if career and name in CAREER_INTEGERS:
        return str(int(value))
    return str(float(value))


def number_of_changes(sequence):
    """How many times a value differs from the one before: [A, A, B, A] -> 2."""
    changes = 0
    for k in range(1, len(sequence)):
        if sequence[k] != sequence[k - 1]:
            changes += 1
    return changes


# --- Mobility of one author ----------------------------------------------------------

def summary(history, since, career):
    """The mobility columns of one author from his history rows, over the years >= since (None: all)."""
    # Which institutions the author had each year
    years = {}  # {year: set of institution IDs}
    for _, row in history.iterrows():
        for year_text in row["years"].split():
            year = int(year_text)
            if since is None or year >= since:
                if year not in years:
                    years[year] = set()
                years[year].add(row["institution_id"])
    if not years:
        return {}

    name_of = {}
    country_of = {}
    position = {}  # order in the history table (sorted by institution ID)
    for k, (_, row) in enumerate(history.iterrows()):
        name_of[row["institution_id"]] = row["institution"]
        country_of[row["institution_id"]] = row["country"]
        position[row["institution_id"]] = k

    active = sorted(years)
    institutions = set()
    for year in active:
        institutions = institutions | years[year]
    institutions = sorted(institutions)
    held = {}  # {institution: number of active years with it}
    for institution in institutions:
        held[institution] = 0
        for year in active:
            if institution in years[year]:
                held[institution] += 1
    first, last = active[0], active[-1]
    span = last - first

    # Stable affiliations (two years or more), their years and changes
    stable = []
    for institution in institutions:
        if held[institution] >= 2:
            stable.append(institution)
    stable_years = []
    for year in active:
        if years[year] & set(stable):
            stable_years.append(year)
    stable_span = 0
    if stable_years:
        stable_span = stable_years[-1] - stable_years[0]
    stable_sets = []
    for year in stable_years:
        stable_sets.append(years[year] & set(stable))

    # The main institution of each year with a stable affiliation
    main = []
    for year in stable_years:
        best = None
        for institution in years[year] & set(stable):
            if (best is None or held[institution] > held[best]
                    or (held[institution] == held[best] and position[institution] < position[best])):
                best = institution
        main.append(best)
    main_path = []
    for institution in main:
        if not main_path or main_path[-1] != institution:
            main_path.append(institution)
    main_countries = []
    for institution in main:
        main_countries.append(country_of[institution])

    # Countries: whole career in the order of the history table, window sorted by name
    countries = []
    for institution in institutions:
        if country_of[institution] != "" and country_of[institution] not in countries:
            countries.append(country_of[institution])
    if not career:
        countries = sorted(countries)

    # affiliation_history: sorted by first year, then by the order of the history table
    periods = []
    for institution in institutions:
        years_of_institution = []
        for year in active:
            if institution in years[year]:
                years_of_institution.append(year)
        periods.append((years_of_institution[0], position[institution], years_of_institution[-1],
                        name_of[institution]))
    periods.sort()
    history_parts = []
    for start, _, end, name in periods:
        if start == end:
            history_parts.append(f"{name} ({start})")
        else:
            history_parts.append(f"{name} ({start}-{end})")

    most_at_once = 0
    for year in active:
        most_at_once = max(most_at_once, len(years[year]))
    new_after_first = 0
    for institution in institutions:
        if institution not in years[first]:
            new_after_first += 1
    moves = 0
    if main:
        moves = len(main_path) - 1
    counts = {
        "first_year": first, "last_year": last, "span_years": span, "n_active_years": len(active),
        "n_affiliations": len(institutions), "n_countries": len(countries),
        "max_simultaneous_affiliations": most_at_once,
        "n_year_to_year_changes": number_of_changes([years[year] for year in active]),
        "n_new_affiliations_after_first_year": new_after_first,
        "n_stable_affiliations": len(stable), "n_stable_changes": number_of_changes(stable_sets),
        "n_main_institutions": len(set(main)), "n_main_institution_moves": moves,
        "n_main_countries": len(set(main_countries)), "n_country_moves": number_of_changes(main_countries),
    }
    row = {}
    for name in counts:
        row[name] = count_text(counts[name], name, career)
    if career and not stable:  # the whole-career table leaves the stable and main columns empty
        for name in ["n_stable_changes", "n_main_institutions", "n_main_institution_moves", "n_main_countries",
                     "n_country_moves"]:
            row[name] = ""

    row["countries"] = "; ".join(countries)
    row["changes_per_year"] = ratio(counts["n_year_to_year_changes"], span, 3, career)
    row["mean_years_per_affiliation"] = ratio(span + 1, len(institutions), 2, career)
    row["stable_changes_per_year"] = ratio(counts["n_stable_changes"], stable_span, 3, career)
    row["stable_mean_years_per_affiliation"] = ""
    if stable:
        row["stable_mean_years_per_affiliation"] = ratio(stable_span + 1, len(stable), 2, career)
    row["main_moves_per_year"] = ""
    row["years_per_main_institution"] = ""
    row["country_moves_per_year"] = ""
    row["internationally_mobile"] = ""
    if main:
        row["main_moves_per_year"] = ratio(moves, stable_span, 3, False)  # 0.0, also in the career table
        row["years_per_main_institution"] = str(round((stable_span + 1) / len(set(main)), 2))
        row["country_moves_per_year"] = ratio(counts["n_country_moves"], stable_span, 3, False)
        if len(set(main_countries)) > 1:
            row["internationally_mobile"] = "yes"
        else:
            row["internationally_mobile"] = "no"
    path_names = []
    for institution in main_path:
        path_names.append(name_of[institution])
    row["main_institution_path"] = " > ".join(path_names)
    row["affiliation_history"] = "; ".join(history_parts)
    # (inferred, 99.8% of the November rows)
    if most_at_once >= 21 or len(institutions) >= 51:
        row["flag_possible_merged_profile"] = "yes"
    else:
        row["flag_possible_merged_profile"] = "no"
    return row


# --- Main ----------------------------------------------------------------------------

def main():
    people = read_table(step_folder("09_unique_authors") / "elixir_unique_authors.csv")
    authors = read_table(step_folder("10_first_gender") / "elixir_all_authors_openalex.csv")
    ids = sorted(people.loc[people["openalex_author_id"] != "", "openalex_author_id"])
    records = author_records(ids)

    # 1. History: one row per author and institution
    history_rows = []
    for author_id in ids:
        record = records.get(author_id) or {}
        for affiliation in record.get("affiliations") or []:
            institution = affiliation.get("institution") or {}
            years = sorted(affiliation.get("years") or [])
            if not years:
                continue
            year_texts = []
            for year in years:
                year_texts.append(str(year))
            history_rows.append({
                "openalex_author_id": author_id, "author_name": record.get("display_name", ""),
                "institution_id": (institution.get("id") or "").split("/")[-1],
                "institution": institution.get("display_name") or "", "country": institution.get("country_code") or "",
                "institution_type": institution.get("type") or "", "first_year": str(years[0]),
                "last_year": str(years[-1]), "n_years": str(len(years)), "years": " ".join(year_texts)})
    history = pd.DataFrame(history_rows).sort_values(["openalex_author_id", "institution_id"], kind="stable")

    # 2. What each summary needs besides the history
    institutions_on_papers = {}  # {author ID: set of institutions on their ELIXIR papers}
    for _, author in authors.iterrows():
        if author["openalex_author_id"] == "":
            continue
        if author["openalex_author_id"] not in institutions_on_papers:
            institutions_on_papers[author["openalex_author_id"]] = set()
        for institution in author["institutions"].split("; "):
            if institution != "":
                institutions_on_papers[author["openalex_author_id"]].add(institution)
    papers = {}
    for _, person in people.iterrows():
        if person["openalex_author_id"] != "":
            papers[person["openalex_author_id"]] = person["n_elixir_papers"]
    history_of = {}  # {author ID: their history rows}
    for author_id, rows in history.groupby("openalex_author_id"):
        history_of[author_id] = rows

    # 3. One summary row per author, for the window and for the whole career
    window_rows = []
    career_rows = []
    for author_id in ids:
        record = records.get(author_id) or {}
        elixir = sorted(institutions_on_papers.get(author_id, set()))
        last_known = []
        for institution in record.get("last_known_institutions") or []:
            last_known.append(institution.get("display_name", ""))
        base = {"openalex_author_id": author_id, "author_name": record.get("display_name", ""),
                "orcid": (record.get("orcid") or "").split("/")[-1], "works_count": str(record.get("works_count", "")),
                "n_elixir_papers": papers.get(author_id, ""), "n_affiliations_in_elixir_papers": str(len(elixir)),
                "elixir_institutions": "; ".join(elixir), "last_known_institutions": "; ".join(last_known)}
        window = dict(base)
        window["window"] = WINDOW
        career = dict(base)
        if author_id in history_of:
            window.update(summary(history_of[author_id], FIRST_YEAR, career=False))
            career.update(summary(history_of[author_id], None, career=True))
        window_rows.append(window)
        career_rows.append(career)

    out = step_folder(STEP)
    write_table(history, out / "elixir_author_affiliation_history.csv")
    write_table(pd.DataFrame(window_rows).reindex(columns=WINDOW_COLUMNS).fillna(""),
                out / "elixir_author_affiliation_summary.csv")
    write_table(pd.DataFrame(career_rows).reindex(columns=CAREER_COLUMNS).fillna(""),
                out / "elixir_author_affiliation_summary_fullcareer.csv")
    found = 0
    for author_id in ids:
        if author_id in records:
            found += 1
    write_log(STEP, {"authors": len(ids), "records_found": found, "history_rows": len(history)})


if __name__ == "__main__":
    main()
