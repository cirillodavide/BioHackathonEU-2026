"""One row per distinct author: name split, first names recovered, groups marked.

Step 9 of the November work (path B; step 7 of the data guide). From the
authors table, one row per OpenAlex author ID, plus one per name of the
authorships without an ID (11,852 rows in November). Names are split into first
and last name; first names that are only an initial are recovered from ORCID or
from OpenAlex's name variants; groups and consortia are marked is_person = no.
The script was not found; this one follows the rules the November table shows.

Reads
  results/08_final_tables/elixir_all_authors_openalex.csv   the authorships

Writes (in results/09_unique_authors/; the counts go to logs/09_unique_authors.json)
  elixir_unique_authors.csv   first_name, last_name, full_name, openalex_author_id, orcid,
                              n_elixir_papers, note, first_name_original, first_name_source, is_person
  cache/orcid_names.jsonl, cache/openalex_names.jsonl   the answers of the APIs

Rules
  - One row per OpenAlex author ID; for authorships without an ID, one row per
    name. full_name is the OpenAlex name (author_name), with typographic hyphens
    (U+2010, U+2011) written as "-"; orcid is the most frequent ORCID of that
    author's authorships.
  - n_elixir_papers: the distinct papers of the author among the rows kept for
    the index (keep_for_index = yes).
  - first_name: the first word of the name; last_name: the last word, with the
    particles before it (van, von, de, del, della, der, den, di, da, dos, du, la,
    le, ten, ter, y). A name of one word has no first name.
  - A first name that is one to three initials ("J", "J.", "J.M.") is replaced by
    the first given name in the person's ORCID record
    (pub.orcid.org/v3.0/<orcid>/personal-details) or, failing that, by the first
    name of an OpenAlex name variant with the same last name (/authors/<id>,
    display_name_alternatives). The initial goes to first_name_original and the
    origin to first_name_source.
  - is_person = no for groups: names with the word group(s), members,
    investigators or consortium, or of one word.
  - note: "same person has another OpenAlex ID (same ORCID)" when two IDs with the
    same last name share an ORCID; "ORCID shared with a different name in
    OpenAlex (check)" when the last names differ; "name also appears with an
    OpenAlex ID (likely same person)" for a name without ID that is also the
    name of an ID.
  - Sorted by last name, then first name.

Usage (from elixir_papers_authors/)
  python scripts/09_unique_authors.py
"""
import pandas as pd

from common import get_json, read_table, step_folder, write_log, write_table

STEP = "09_unique_authors"
PARTICLES = ["van", "von", "de", "del", "della", "der", "den", "di", "da", "dos", "du", "la", "le", "ten", "ter", "y"]
GROUP_WORDS = ["group", "groups", "members", "investigators", "consortium"]
COLUMNS = ["first_name", "last_name", "full_name", "openalex_author_id", "orcid", "n_elixir_papers", "note",
           "first_name_original", "first_name_source", "is_person"]


# --- Names ----------------------------------------------------------------------------

def split_name(name):
    """'Johann Sebastian De Bono' -> ('Johann', 'De Bono'); a one-word name has no first name."""
    words = name.split()
    if len(words) < 2:
        return "", name
    last = [words[-1]]
    position = len(words) - 2
    while position >= 1 and words[position].lower() in PARTICLES:
        last.insert(0, words[position])
        position -= 1
    return words[0], " ".join(last)


def is_capital_letter(character):
    """A capital letter, A to Z or À to Ý."""
    return ("A" <= character <= "Z") or ("À" <= character <= "Ý")


def is_initial(word):
    """'J', 'J.', 'J.M.' or 'J.-M.' are initials; 'Li' or 'Jo' are not."""
    if len(word) == 1:
        return is_capital_letter(word)
    letters = 0
    position = 0
    while position < len(word):
        # each initial is a capital letter followed by a dot, maybe then a hyphen
        if not is_capital_letter(word[position]):
            return False
        if position + 1 >= len(word) or word[position + 1] != ".":
            return False
        position += 2
        if position < len(word) and word[position] == "-":
            position += 1
        letters += 1
    return 1 <= letters <= 3


def is_group(name):
    """True for 'BEAT-COVID Group', 'RSBI Members'... or a name of one word."""
    if len(name.split()) < 2:
        return True
    # Split into words at anything that is not a letter or a digit ("group," -> "group")
    cleaned = ""
    for character in name.lower():
        if character.isalnum() or character == "_":
            cleaned += character
        else:
            cleaned += " "
    for word in cleaned.split():
        if word in GROUP_WORDS:
            return True
    return False


# --- First names from ORCID and OpenAlex -------------------------------------------------

def orcid_given_name(orcid):
    """The first given name in the ORCID record, unless it is also an initial."""
    record = get_json("orcid_names", orcid, f"https://pub.orcid.org/v3.0/{orcid}/personal-details",
                      headers={"Accept": "application/json"})
    if record is None:
        return ""
    given = ((record.get("name") or {}).get("given-names") or {}).get("value") or ""
    if not given.split():
        return ""
    first = given.split()[0]
    if is_initial(first):
        return ""
    return first


def openalex_variant(author_id, last_name):
    """The first name of an OpenAlex name variant with the same last name, unless it is an initial."""
    record = get_json("openalex_names", author_id, f"https://api.openalex.org/authors/{author_id}")
    if record is None:
        return ""
    for variant in record.get("display_name_alternatives") or []:
        first, last = split_name(variant)
        if last.lower() == last_name.lower() and first != "" and not is_initial(first):
            return first
    return ""


# --- Main --------------------------------------------------------------------------------

def main():
    authorships = read_table(step_folder("08_final_tables") / "elixir_all_authors_openalex.csv")

    # 1. Group the authorships by person: the OpenAlex ID, or "name:<name>" when there is no ID
    people = {}  # {key: {"full_name", "openalex_author_id", "orcids", "papers"}}, in first-seen order
    for _, author in authorships.iterrows():
        if author["openalex_author_id"] != "":
            key = author["openalex_author_id"]
        else:
            key = "name:" + author["author_name"]
        if key not in people:
            full_name = author["author_name"].replace("‐", "-").replace("‑", "-")
            openalex_id = author["openalex_author_id"]
            people[key] = {"full_name": full_name, "openalex_author_id": openalex_id, "orcids": [], "papers": set()}
        if author["orcid"] != "":
            people[key]["orcids"].append(author["orcid"])
        if author["keep_for_index"] == "yes":
            people[key]["papers"].add(author["row_id"])

    rows = []
    for key in people:
        person = people[key]
        orcid = ""
        if person["orcids"]:
            orcid = pd.Series(person["orcids"]).value_counts().index[0]  # the most frequent
        first_name, last_name = split_name(person["full_name"])
        rows.append({"first_name": first_name, "last_name": last_name, "full_name": person["full_name"],
                     "openalex_author_id": person["openalex_author_id"], "orcid": orcid,
                     "n_elixir_papers": str(len(person["papers"])), "note": "",
                     "first_name_original": "", "first_name_source": "", "is_person": ""})

    # 2. First names that are only an initial
    recovered = 0
    for row in rows:
        if not is_initial(row["first_name"]):
            continue
        found, source = "", ""
        if row["orcid"] != "":
            found, source = orcid_given_name(row["orcid"]), "ORCID given-names"
        if found == "" and row["openalex_author_id"] != "":
            found, source = openalex_variant(row["openalex_author_id"], row["last_name"]), "OpenAlex name variants"
        if found != "":
            row["first_name_original"] = row["first_name"]
            row["first_name"] = found
            row["first_name_source"] = source
            recovered += 1

    # 3. Groups and consortia
    not_persons = 0
    for row in rows:
        if is_group(row["full_name"]):
            row["is_person"] = "no"
            not_persons += 1
        else:
            row["is_person"] = "yes"

    # 4. Notes: IDs that share an ORCID, and names without ID that are also the name of an ID
    ids_of_orcid = {}  # {orcid: rows with an OpenAlex ID}
    names_with_id = set()
    for row in rows:
        if row["openalex_author_id"] != "":
            names_with_id.add(row["full_name"])
            if row["orcid"] != "":
                if row["orcid"] not in ids_of_orcid:
                    ids_of_orcid[row["orcid"]] = []
                ids_of_orcid[row["orcid"]].append(row)
    for orcid in ids_of_orcid:
        same_orcid = ids_of_orcid[orcid]
        if len(same_orcid) < 2:
            continue
        last_names = set()
        for row in same_orcid:
            last_names.add(row["last_name"].lower())
        if len(last_names) == 1:
            note = "same person has another OpenAlex ID (same ORCID)"
        else:
            note = "ORCID shared with a different name in OpenAlex (check)"
        for row in same_orcid:
            row["note"] = note
    for row in rows:
        if row["openalex_author_id"] == "" and row["full_name"] in names_with_id:
            row["note"] = "name also appears with an OpenAlex ID (likely same person)"

    table = pd.DataFrame(rows, columns=COLUMNS).sort_values(["last_name", "first_name"], kind="stable")
    write_table(table, step_folder(STEP) / "elixir_unique_authors.csv")
    with_id = 0
    for row in rows:
        if row["openalex_author_id"] != "":
            with_id += 1
    write_log(STEP, {
        "rows": len(rows),
        "with_openalex_id": with_id,
        "names_without_id": len(rows) - with_id,
        "first_names_recovered": recovered,
        "not_persons": not_persons,
    })


if __name__ == "__main__":
    main()
