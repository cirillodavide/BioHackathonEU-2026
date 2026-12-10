"""Mark the preprints and find their published version.

Step 7 of the November work (path B; step 6 of the data guide). The sheet lists
153 preprints (Europe PMC IDs starting with PPR). For each, November recorded
whether it was published, where, and the evidence (published_evidence). The
script was not found; this one follows the rules the November values show.

Reads
  results/04_full_authors/works.csv   the works of the searches
  results/05_hand_papers/works.csv    the works completed by hand
  curation/hand_papers.csv            which sheet rows step 5 replaces

Writes (in results/07_preprints/; the counts go to logs/07_preprints.json)
  works.csv   all works: the columns of step 2's works.csv (plus abstract of step 5), then
              is_preprint, published_status, published_doi, published_journal,
              published_year, published_evidence, published_version_row_id
  cache/europepmc.jsonl   the Europe PMC answers (Europe PMC can take 20 s per answer:
                          the first run takes about an hour, the next ones seconds)

Rules
  - is_preprint = yes when the Europe PMC ID starts with PPR or the OpenAlex type
    is preprint, except a Genome Research article (DOI 10.1101/gr.), whose
    status is "not a preprint (Genome Research journal article; 10.1101 is its
    DOI prefix)" and is_preprint = no.
  - For each preprint, in this order:
    1. Europe PMC record of the preprint (search EXT_ID:<PPR…> AND SRC:PPR,
       resultType=core) has a "Preprint of" link: the linked record gives
       published_doi, published_journal (MEDLINE abbreviation) and
       published_year; evidence 'Europe PMC "Preprint of" link'. Status "peer
       reviewed on F1000/Wellcome/ORE platform (indexed in PubMed)" when that DOI
       is an F1000 / Wellcome Open Research / Open Research Europe one (10.12688),
       else "published in peer-reviewed journal".
    2. An F1000 / Wellcome / ORE DOI (10.12688) found in Europe PMC with source
       MED: status as above, published_doi = the DOI, published_journal =
       "<abbreviation> (PubMed)", no year; evidence "Europe PMC: indexed in
       PubMed". Not found there: "F1000/ORE platform, not indexed in PubMed (peer
       review not completed or not found)".
    3. OpenAlex gave a work that is not a preprint (it merged the preprint with
       its journal version): published_doi, published_journal (OpenAlex source)
       and published_year of that work; evidence "OpenAlex merged preprint with
       journal version".
    4. Otherwise "no published version found", with what was checked:
       BioHackrXiv (10.37044) "(BioHackrXiv; checked Europe PMC)"; bioRxiv or
       medRxiv (10.1101) "(checked Europe PMC, bioRxiv/medRxiv API, OpenAlex)";
       anything else "(checked Europe PMC, Crossref, OpenAlex)".
  - published_version_row_id: another row of the list, not a preprint, whose
    DOI is the published DOI.

Usage (from elixir_papers_authors/)
  python scripts/07_preprints.py
"""
import pandas as pd

from common import CURATION, get_json, read_table, step_folder, write_log, write_table

STEP = "07_preprints"
EUROPEPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
PLATFORM = "10.12688/"  # F1000Research, Wellcome Open Research, Open Research Europe
JOURNAL = "published in peer-reviewed journal"
PLATFORM_PUBMED = "peer reviewed on F1000/Wellcome/ORE platform (indexed in PubMed)"
PLATFORM_NOT = "F1000/ORE platform, not indexed in PubMed (peer review not completed or not found)"
GENOME_RESEARCH = "not a preprint (Genome Research journal article; 10.1101 is its DOI prefix)"
PUBLISHED_COLUMNS = ["published_status", "published_doi", "published_journal", "published_year",
                     "published_evidence"]


# --- Europe PMC ------------------------------------------------------------------

def europepmc_search(query):
    """The records Europe PMC finds for a query (resultType=core), from the cache or asked now."""
    params = {"query": query, "resultType": "core", "format": "json", "pageSize": 25}
    answer = get_json("europepmc", query, EUROPEPMC, params=params)
    if answer is None:
        return []
    return answer.get("resultList", {}).get("result", [])


def journal_abbreviation(record):
    """The journal of a Europe PMC record: its MEDLINE abbreviation if it has one."""
    journal = record.get("journalInfo", {}).get("journal", {})
    for name in ["medlineAbbreviation", "isoabbreviation", "title"]:
        if journal.get(name):
            return journal[name]
    return ""


def preprint_of_link(europepmc_id):
    """The record a preprint's 'Preprint of' link points to, or None."""
    for record in europepmc_search(f"EXT_ID:{europepmc_id} AND SRC:PPR"):
        links = record.get("commentCorrectionList", {}).get("commentCorrection", [])
        for link in links:
            if link.get("type") == "Preprint of":
                found = europepmc_search(f"EXT_ID:{link['id']} AND SRC:{link['source']}")
                if found:
                    return found[0]
    return None


# --- The published version of one preprint ------------------------------------------

def published_version(row):
    """The published_* values of one preprint (a dictionary; missing ones stay empty)."""
    doi = row["doi"]

    # 1. "Preprint of" link of the preprint's Europe PMC record
    if row["europepmc_id"].upper().startswith("PPR"):
        target = preprint_of_link(row["europepmc_id"])
        if target is not None:
            target_doi = target.get("doi", "").lower()
            if target_doi.startswith(PLATFORM):
                status = PLATFORM_PUBMED
            else:
                status = JOURNAL
            return {"published_status": status, "published_doi": target_doi,
                    "published_journal": journal_abbreviation(target),
                    "published_year": target.get("pubYear", ""),
                    "published_evidence": 'Europe PMC "Preprint of" link'}

    # 2. F1000 / Wellcome / ORE: is the article indexed in PubMed?
    if doi.startswith(PLATFORM):
        found = europepmc_search(f'DOI:"{doi}" AND SRC:MED')
        if found:
            return {"published_status": PLATFORM_PUBMED, "published_doi": doi,
                    "published_journal": journal_abbreviation(found[0]) + " (PubMed)", "published_year": "",
                    "published_evidence": "Europe PMC: indexed in PubMed"}
        return {"published_status": PLATFORM_NOT}

    # 3. OpenAlex merged the preprint with its journal version
    if row["type"] != "preprint":
        return {"published_status": JOURNAL, "published_doi": doi, "published_journal": row["source_name"],
                "published_year": row["publication_year"],
                "published_evidence": "OpenAlex merged preprint with journal version"}

    # 4. No published version found
    if doi.startswith("10.37044/"):
        return {"published_status": "no published version found (BioHackrXiv; checked Europe PMC)"}
    if doi.startswith("10.1101/"):
        return {"published_status": "no published version found (checked Europe PMC, bioRxiv/medRxiv API, OpenAlex)"}
    return {"published_status": "no published version found (checked Europe PMC, Crossref, OpenAlex)"}


# --- Main ----------------------------------------------------------------------

def main():
    # The works of the searches, without the sheet rows completed by hand, then the hand ones
    hand_rows = list(read_table(CURATION / "hand_papers.csv")["sheet_row_id"])
    searched = read_table(step_folder("04_full_authors") / "works.csv")
    searched = searched[~searched["row_id"].isin(hand_rows)]
    hand = read_table(step_folder("05_hand_papers") / "works.csv")
    works = pd.concat([searched, hand], ignore_index=True).fillna("")

    # Two helper columns, removed before writing: the OpenAlex DOI and the sheet's Europe PMC ID
    works["doi"] = works["oa_doi"].str.lower().str.replace("https://doi.org/", "", regex=False)
    works["europepmc_id"] = works["elixir_pmid_or_id"]

    # 1. Which rows are preprints
    for column in ["is_preprint"] + PUBLISHED_COLUMNS + ["published_version_row_id"]:
        works[column] = ""
    for i in works.index:
        doi = works.at[i, "doi"]
        if doi.startswith("10.1101/gr."):
            works.at[i, "is_preprint"] = "no"
            works.at[i, "published_status"] = GENOME_RESEARCH
        elif works.at[i, "europepmc_id"].upper().startswith("PPR") or works.at[i, "type"] == "preprint":
            works.at[i, "is_preprint"] = "yes"
        else:
            works.at[i, "is_preprint"] = "no"

    # 2. The published version of each preprint
    for i in works.index:
        if works.at[i, "is_preprint"] == "yes":
            values = published_version(works.loc[i])
            for column in values:
                works.at[i, column] = str(values[column])

    # 3. The published version, when another row of the list (not a preprint) has its DOI
    for i in works.index:
        published_doi = works.at[i, "published_doi"]
        if published_doi == "":
            continue
        for j in works.index:
            if (works.at[j, "is_preprint"] == "no" and works.at[j, "doi"] == published_doi
                    and works.at[j, "row_id"] != works.at[i, "row_id"]):
                works.at[i, "published_version_row_id"] = works.at[j, "row_id"]
                break

    write_table(works.drop(columns=["doi", "europepmc_id"]), step_folder(STEP) / "works.csv")
    counts = {"journal": 0, "platform_indexed": 0, "platform_not": 0, "none": 0, "in_list": 0}
    preprints = 0
    for i in works.index:
        status = works.at[i, "published_status"]
        if works.at[i, "is_preprint"] == "yes":
            preprints += 1
            if status == JOURNAL:
                counts["journal"] += 1
            elif status == PLATFORM_PUBMED:
                counts["platform_indexed"] += 1
            elif status == PLATFORM_NOT:
                counts["platform_not"] += 1
            elif status.startswith("no published"):
                counts["none"] += 1
        if works.at[i, "published_version_row_id"] != "":
            counts["in_list"] += 1
    write_log(STEP, {
        "works": len(works),
        "preprints": preprints,
        "published_in_journal": counts["journal"],
        "on_platform_indexed": counts["platform_indexed"],
        "on_platform_not_indexed": counts["platform_not"],
        "no_published_version": counts["none"],
        "published_version_in_list": counts["in_list"],
    })


if __name__ == "__main__":
    main()
