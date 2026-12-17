"""Affiliation history without the years of older namesakes, and the whole-career summary again.

Correction after November (not a November step). OpenAlex gives some authors
affiliation years of a namesake, as with the publication years of step 18
(earliest year 1900). This step applies the rule of step 18 to the history of
step 11 and computes the whole-career summary again with the formulas of
step 11. The namesake rule must not change the 2013-2026 summary: it is
computed again and checked.

Reads
  results/11_affiliations/elixir_author_affiliation_history.csv            the history
  results/11_affiliations/elixir_author_affiliation_summary.csv            the 2013-2026 summary (to compare)
  results/11_affiliations/elixir_author_affiliation_summary_fullcareer.csv the whole-career summary
                                                                          (its columns that do not come from
                                                                          the history are kept)

Writes (in results/19_affiliations_clean/; the counts go to logs/19_affiliations_clean.json)
  elixir_author_affiliation_history.csv             the history without the dropped years
  elixir_author_affiliation_summary_fullcareer.csv  the whole-career summary, from that history
  elixir_author_affiliation_summary.csv             the 2013-2026 summary, from that history
  author_affiliation_dropped_years.csv              one row per author with dropped years: career_start,
                                                    dropped_years, the institutions and history rows they removed
  fullcareer_first_year_changed.csv                 the authors whose first affiliation year changed
  window_summary_changed_by_future_years.csv        the authors whose 2013-2026 summary is not step 11's,
                                                    because of years after the current year (2027)

Rules (parameters in config/config.yaml, career_years)
  - The years of an author are the union of the years of all their history
    rows; the rule of step 18 (years_to_keep) decides which are kept. A
    history row keeps its kept years; first_year, last_year and n_years are
    counted again; a row with no year left is removed.
  - Summaries: the function summary() of step 11, unchanged, on the clean
    history. Authors without any history row left get empty summary columns.
  - The check of the 2013-2026 summary: years >= 2013 are never dropped by the
    namesake rule, but years after the current year are (rule 1), and step 11's
    window has no upper limit, so a 2027 year was in it. The clean window must
    be, cell by cell, the window of step 11's history with only the years after
    the current year dropped; otherwise the step stops. The authors whose window
    changes because of those years are listed.

Usage (from elixir_papers_authors/)
  python scripts/19_affiliations_clean.py
"""
import datetime
import importlib

import pandas as pd

from common import config, read_table, step_folder, write_log, write_table

STEP = "19_affiliations_clean"
rule = importlib.import_module("18_academic_age")        # years_to_keep
affiliations = importlib.import_module("11_affiliations")  # summary(), the column lists
# The summary columns step 11 does not take from the history (the "base" of its main())
BASE_COLUMNS = ["openalex_author_id", "author_name", "orcid", "works_count", "window", "n_elixir_papers",
                "n_affiliations_in_elixir_papers", "elixir_institutions", "last_known_institutions"]


def clean_history(history, settings, current_year):
    """(clean history, dropped years table): the rule of step 18 applied to each author's years."""
    years_of = {}  # {author ID: set of years in any history row}
    for _, row in history.iterrows():
        years_of.setdefault(row["openalex_author_id"], set()).update(int(y) for y in row["years"].split())
    kept_of = {}
    for author_id in years_of:
        kept_of[author_id] = set(rule.years_to_keep(list(years_of[author_id]), settings, current_year))

    clean_rows = []
    removed_rows = {}  # {author ID: institutions whose row was removed}
    for _, row in history.iterrows():
        author_id = row["openalex_author_id"]
        years = []
        for year in row["years"].split():
            if int(year) in kept_of[author_id]:
                years.append(int(year))
        if not years:
            removed_rows.setdefault(author_id, []).append(row["institution"])
            continue
        row = row.copy()
        row["years"] = " ".join(str(y) for y in years)
        row["first_year"] = str(years[0])
        row["last_year"] = str(years[-1])
        row["n_years"] = str(len(years))
        clean_rows.append(row)
    clean = pd.DataFrame(clean_rows, columns=history.columns)

    names = dict(zip(history["openalex_author_id"], history["author_name"]))
    dropped_rows = []
    for author_id in sorted(years_of):
        dropped = sorted(years_of[author_id] - kept_of[author_id])
        if not dropped:
            continue
        kept = sorted(kept_of[author_id])
        dropped_rows.append({
            "openalex_author_id": author_id, "author_name": names[author_id],
            "first_year_raw": str(min(years_of[author_id])),
            "career_start": str(kept[0]) if kept else "",
            "dropped_years": " ".join(str(y) for y in dropped),
            "n_history_rows_removed": str(len(removed_rows.get(author_id, []))),
            "institutions_removed": "; ".join(removed_rows.get(author_id, []))})
    dropped_table = pd.DataFrame(dropped_rows, columns=["openalex_author_id", "author_name", "first_year_raw",
                                                        "career_start", "dropped_years", "n_history_rows_removed",
                                                        "institutions_removed"])
    return clean, dropped_table


def summaries(history, base_table, since, career, columns):
    """The summary rows again, as step 11 builds them: the columns that do not come from
    the history (taken from base_table) plus summary() of the history; empty without history."""
    history_of = {}
    for author_id, rows in history.groupby("openalex_author_id"):
        history_of[author_id] = rows
    rows = []
    for _, before in base_table.iterrows():
        row = {}
        for name in BASE_COLUMNS:
            if name in before:
                row[name] = before[name]
        if before["openalex_author_id"] in history_of:
            row.update(affiliations.summary(history_of[before["openalex_author_id"]], since, career=career))
        rows.append(row)
    return pd.DataFrame(rows).reindex(columns=columns).fillna("")


def main():
    settings = config()["career_years"]
    current_year = datetime.date.today().year
    source = step_folder("11_affiliations")
    history = read_table(source / "elixir_author_affiliation_history.csv")
    window_before = read_table(source / "elixir_author_affiliation_summary.csv")
    career_before = read_table(source / "elixir_author_affiliation_summary_fullcareer.csv")

    clean, dropped = clean_history(history, settings, current_year)
    career_after = summaries(clean, career_before, None, True, affiliations.CAREER_COLUMNS)
    window_after = summaries(clean, window_before, affiliations.FIRST_YEAR, False, affiliations.WINDOW_COLUMNS)

    out = step_folder(STEP)
    write_table(clean, out / "elixir_author_affiliation_history.csv")
    write_table(career_after, out / "elixir_author_affiliation_summary_fullcareer.csv")
    write_table(window_after, out / "elixir_author_affiliation_summary.csv")
    write_table(dropped, out / "author_affiliation_dropped_years.csv")
    first_changed = career_before[["openalex_author_id", "author_name", "first_year"]].merge(
        career_after[["openalex_author_id", "first_year", "span_years"]], on="openalex_author_id",
        suffixes=("_before", "_after"))
    first_changed = first_changed[first_changed["first_year_before"] != first_changed["first_year_after"]]
    write_table(first_changed, out / "fullcareer_first_year_changed.csv")

    # The 2013-2026 summary: the namesake rule must not change it. Years after the current
    # year (2027) are out of the window and are dropped, so it is compared with the summary
    # of step 11's history with only those years dropped; the authors whose window changes
    # because of them are listed.
    only_future = {"min_year": 0, "max_gap": 10 ** 6, "protect_from": settings["protect_from"]}
    history_no_future, _ = clean_history(history, only_future, current_year)
    window_no_future = summaries(history_no_future, window_before, affiliations.FIRST_YEAR, False,
                                 affiliations.WINDOW_COLUMNS)
    rule_cells = int((window_after != window_no_future).to_numpy().sum())
    future_changed = (window_no_future != window_before.reset_index(drop=True)).any(axis=1)
    future_table = window_before[future_changed.to_numpy()][["openalex_author_id", "author_name"]].merge(
        dropped[["openalex_author_id", "dropped_years"]], on="openalex_author_id", how="left")
    write_table(future_table, out / "window_summary_changed_by_future_years.csv")

    years = clean["first_year"].astype(int)
    write_log(STEP, {
        "current_year": current_year,
        "history_rows_before": len(history),
        "history_rows_after": len(clean),
        "authors_with_dropped_years": len(dropped),
        "earliest_year_before": int(history["first_year"].astype(int).min()),
        "earliest_year_after": int(years.min()),
        "latest_year_after": int(clean["last_year"].astype(int).max()),
        "fullcareer_first_year_changed": len(first_changed),
        "window_cells_changed_by_namesake_rule": rule_cells,
        "window_authors_changed_by_future_years": int(future_changed.sum()),
    })
    if rule_cells:
        raise SystemExit(f"The namesake rule changed {rule_cells} cells of the 2013-2026 summary")


if __name__ == "__main__":
    main()
