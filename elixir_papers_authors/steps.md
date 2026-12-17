# The November steps (path B): what each did, its queries, and what was done by hand

Status: 10 Dec 2026. Every step the on-site team took on 9–11 Nov to build the
tables the analyses used, in order. For each: what it reads and writes (November
names), the script, **how the queries were made**, what was done **by hand**,
and how `elixir_papers_authors/` reproduces it (script numbers in the reproduction log at the end).

Sources: the scripts that survive (named in each step), the November tables
(their `match_method`, `orcid_source`, `published_evidence`,
`first_name_source` columns say how each row was obtained),
`BHEU26_P29_data_guide.docx`, `Pending Tasks.docx` and
`specs/reorganization/history.md`. Where a script was not found, the query is
**inferred** from those columns and is marked so; check it when the step is
written.

Rule for `elixir_papers_authors/`: nothing by hand. A hand decision of November is
reproduced by a script that applies it as it was recorded.

## Summary

| # | Step (script in `elixir_papers_authors/`) | November output | November script | Queries | By hand | Reproduced |
|---|---|---|---|---|---|---|
| 1 | Fine/Probably Fine rows (`01_fine_papers`) | `elixir_fine_probably_fine.csv` | not found; rewritten | none | nothing | **identical** |
| 2 | OpenAlex works and authors (`02_openalex`) | `openalex_out/works.csv`, `authorships.csv`, `authors.csv`, `unmatched.csv` | `fetch_openalex.py` (Drive; an earlier version, see below) | OpenAlex `/works`, `/authors` | nothing | **rerun 10 Dec** with the November script, unchanged |
| 3 | Papers step 2 missed (`03_lookups`) | rows of the works table | not found; rewritten | OpenAlex single lookups | not known | **rerun 10 Dec** |
| 4 | Papers completed by hand | 6 works, 51 authorships | none | OpenAlex and ORCID searches, by a person | **yes** | **applied from `curation/`** (`05_hand_papers`) |
| 5 | ORCIDs and OpenAlex IDs | `orcid_source`, IDs in the authors table | not found | OpenAlex `/authors/orcid:` (inferred) | **fixes of wrong IDs** | 86 IDs filled (`06_orcids`); the hand fixes cannot be told apart from OpenAlex changes |
| 6 | Preprints and published versions | `is_preprint`, `published_*` | not found | Europe PMC, OpenAlex (inferred) | **2 corrections** | **1,331 of 1,332 rows identical** (`07_preprints`) |
| 7 | Duplicates; final works and authors tables | `elixir_works_metadata_openalex.csv` (1,332 × 69), `elixir_all_authors_openalex.csv` (22,142 × 29) | not found | none | nothing recorded | **`keep_for_index` identical**; metadata differs where OpenAlex changed (`08_final_tables`) |
| 8 | Unique authors | `elixir_unique_authors.csv` (11,852) | not found | ORCID, OpenAlex (inferred) | nothing recorded | ≥ 99% of values (`09_unique_authors`) |
| 9 | First gender run, 146 papers | gender columns of the authors table | `gender_inference-main` (Drive) | dictionaries + LLM | nothing recorded | **gender columns identical** (`10_first_gender`) |
| 10 | Affiliations and mobility | 3 affiliation tables | not found | OpenAlex `/authors` (inferred) | nothing recorded | formulas checked on the November history; data differs (`11_affiliations`) |
| 11 | BIP! indicators | `elixir_works_metadata_openalex_bip.csv` (1,326) | `openalex_bip.py` (group repo) | none: BIP! DB v23 files | nothing | **identical**, byte for byte (`12_bip`) |
| 12 | Gender of every person | `elixir_unique_authors_dedup_countries_gender.tsv`, `elixir_all_authors_openalex_gender.tsv`, `review_gender.tsv` | `dedup_elixir_authors.py`, `infer_gender.py`, `link_gender_to_authorships.py` (MN5) | LLM on MN5 + dictionaries | **51 authors typed in; review list never done** | **identical**, byte for byte (`13_gender`) |

Steps 2–10 follow the order of the data guide; the exact order on 9–10 Nov is
not recorded. **Steps 11 and 12 read an earlier version of the tables of
steps 2–8** (1,326 works, 22,091 authorships: without the papers of step 4,
without `keep_for_index`), not the final tables of step 7. That version exists
as identical copies (checked by md5): in the group repo on the laptop, in
`def_inputs/` on MN5 and in the shared scratch `inputs/`. Step 11 read the group
repo copy, step 12 the `def_inputs/` copy, and `authors_gender.py` (12 Nov,
the table every analysis read) the shared `inputs/` copy. See `lineage.html`.

---

## 1. Fine/Probably Fine rows

- Reads `Publications_Oct2026.xlsx` (2,918 rows). Writes `elixir_fine_probably_fine.csv` (1,331 rows).
- Keeps `Status = Fine/Probably Fine`; adds `row_id` (row in the sheet, from 1),
  `doi_clean`, `pmid`, `pmcid`, `ppr_id`. Rules in `scripts/01_fine_papers.py`.
- Queries: none. By hand: nothing.
- **Reproduced: identical**, cell by cell and byte for byte.

## 2. OpenAlex works and authors (`fetch_openalex.py`)

Reads `elixir_fine_probably_fine.csv`. Writes `openalex_out/`: `works.csv`,
`authorships.csv`, `authors.csv`, `unmatched.csv`, `works_raw.jsonl`. None of
these is on Drive or MN5 (searched 10 Dec).

Queries (from the script):
1. `GET https://api.openalex.org/works?filter=doi:<doi1>|<doi2>|…&per-page=200`,
   50 DOIs per request (`doi_clean`).
2. The same with `filter=pmid:…` for the rows whose DOI was not found, then
   `filter=pmcid:…` for the rest.
3. A returned work is matched back to its row by its DOI (lower case, without
   `https://doi.org/`), its PMID or its PMCID. `match_method` = `doi`, `pmid`
   or `pmcid`. Not found → `unmatched.csv`.
4. Authors: `GET /authors?filter=openalex:<A1>|<A2>|…&per-page=200`, 50 per
   request: `summary_stats` (h-index, i10-index, 2-year mean citedness),
   `last_known_institutions`.
- Every request: optional `api_key` or `mailto`; up to 6 tries, waiting 2^i
  seconds, on HTTP 429/500/502/503/504; 0.12 s between requests.

**The Drive script is an earlier version.** It makes 25 of the 69 columns of the
final works table, with other names (`oa_title`, `primary_topic`,
`source_name`). The other 44 (abstract, MeSH terms, APC, funders and awards,
journal, ISSN, publisher, open access URL, related and referenced works, topic
score, per-paper author lists) are fields of the same OpenAlex work record
(`abstract_inverted_index`, `mesh`, `apc_list`, `apc_paid`,
`primary_location.source`, `open_access.oa_url`, `related_works`,
`referenced_works`, `primary_topic`): a later version of the script, not found,
also read them.

**OpenAlex has changed since November** (citations, merged records), so a new
download will not give the same values; the November download is needed for an
identical table.

By hand: nothing.

**Rerun on 10 Dec** (`scripts/02_openalex.py` is `fetch_openalex.py` byte for
byte; run with `--input results/01_fine_papers/elixir_fine_probably_fine.csv
--out results/02_openalex`): 1,279 of 1,331 rows found (1,200 by DOI, 43 by
PMCID, 36 by PMID), 52 unmatched, 18,297 authorships, 9,426 authors.
Against the final November works table: the same OpenAlex work for 1,273 rows,
another one for 5 (OpenAlex resolves the DOI differently now); 1,259 of those
1,273 have the same number of authors; citations changed for 969 (median +3).
The 41 rows November found by "pmcid (single lookup)" are found today by the
batch PMCID search.

## 3. Papers step 2 missed

`match_method` of the final works table: 1,205 `doi`, 33 `pmid`, and 88 rows
found one at a time:

| `match_method` | Rows | Query (inferred from the label) |
|---|---|---|
| `doi (single lookup)` | 47 | `GET /works/doi:<doi>`, one per paper |
| `pmcid (single lookup)` | 41 | `GET /works/pmcid:<pmcid>`, one per paper |

A single lookup returns the record OpenAlex considers canonical, which a batch
filter can miss (e.g. a preprint merged with its journal version). Script not
found. By hand: not known (`Pending Tasks`: "manually find in EuroPMC the
documents that weren't found on the first round").

**Rerun on 10 Dec** (`scripts/03_lookups.py`: does what the labels say, with
the functions of step 2): of the 52 rows step 2 missed, 49 found by
`/works/doi:` (including all 47 of November's "doi (single lookup)"), 0 by
PMCID, 3 still unmatched: 544, 559 and 1477, three of the papers completed by
hand in step 4. After steps 2 and 3, 1,322 of the 1,332 November rows have the
same OpenAlex work as in November; 5 have another one; 5 are step 4's.

## 4. Papers completed by hand

Five rows that OpenAlex did not resolve to one paper became six works, with
their author lists typed in (51 authorships).

| row_id | What it is | How it was found (`match_method`) | Authors | How the authors were identified (`orcid_source`) |
|---|---|---|---|---|
| 544 | Preprint | Metadata and authors copied from its published version, row 566 (W3017559857) | 11 | 10 OpenAlex paper authorship, 1 OpenAlex author search (EMBL/Heidelberg) |
| 559 | ACL workshop paper | OpenAlex title search | 2 | 2 OpenAlex paper authorship |
| 1110_P14.020D | Poster in the ESHG 2017 abstract book (PMC6777611) | Row 1110 split into its two ELIXIR posters; both on the abstract book's work W2988469632 | 9 | 8 name match to the same author in other ELIXIR papers, 1 "two OpenAlex profiles - verify" |
| 1110_P16.22B | Second poster of the same book | same | 17 | 15 name match, 1 "two OpenAlex profiles - verify", 1 OpenAlex author search (Univ. Aveiro) |
| 1160 | Policy brief, European Journal of Public Health | DOI read on its PMC page, then OpenAlex | 9 | 5 OpenAlex paper authorship, 1 none, 1 ORCID registry search (INSA employment verified), 1 OpenAlex author search (INSA) verified in ORCID, 1 OpenAlex author search (ELIXIR) |
| 1477 | BioHackJP report on OSF | OpenAlex title search | 3 | 2 OpenAlex paper authorship, 1 OpenAlex author profile (NIG Japan) not linked in the paper |

Queries, made by a person (inferred from the labels): OpenAlex title search
(`/works?search=<title>`), OpenAlex author search by name, chosen by
institution (`/authors?search=<name>`), ORCID registry search
(`pub.orcid.org`), and a match of names against the authors already in the
table. **By hand: all of it.** To reproduce it without a person, the six works
and 51 authorships become a recorded list that a script applies.

## 5. ORCIDs and OpenAlex IDs

- 111 OpenAlex IDs filled from ORCIDs, for 78 persons who had an ORCID but no
  ID on that paper. Query (inferred): `GET /authors/orcid:<orcid>` → `id`.
- **By hand:** wrong attributions fixed, e.g. a name written with initials
  only, linked to the wrong person (data guide; the full list is not
  recorded); 1 ORCID added (row 566, author 4).
- `orcid_source` records where each ORCID came from (19,159 OpenAlex paper
  authorship; the rest from step 4).

## 6. Preprints and published versions

- `is_preprint` = yes when OpenAlex `type` is preprint or the Europe PMC ID
  starts with PPR (data guide): 153 preprints.
- Published version (`published_evidence`), queries inferred:

| `published_evidence` | Rows | Query |
|---|---|---|
| Europe PMC "Preprint of" link | 46 | Europe PMC REST API record of the preprint (`/europepmc/webservices/rest/search?query=EXT_ID:<PPR…>&resultType=core`), its "Preprint of" link |
| OpenAlex merged preprint with journal version | 11 | the OpenAlex work found for the preprint is the journal article |
| Europe PMC: indexed in PubMed | 3 | Europe PMC record with source MED |

- `published_status`: journal, reviewed on F1000 / Wellcome / Open Research
  Europe, or none found. Script not found.
- **By hand:** 2 rows taken as preprints were Genome Research articles (data guide).

## 7. Duplicates; the final works and authors tables

- `duplicate_reason`: 37 "preprint; published version in list", 22 "same
  OpenAlex work as another row" → `keep_for_index` (1,273 yes, 59 no),
  `duplicate_of_row_id`. Queries: none (uses steps 2–6). Script not found.
- The works table gets its per-paper author columns, and the authors table
  (22,142 rows) gets `is_preprint`, `keep_for_index`, `orcid_source`.
- By hand: nothing recorded.

## 8. Unique authors

- One row per OpenAlex author ID (11,191) plus 661 names without an ID: 11,852
  rows. `is_person` = no for 12 groups and consortia.
- Name split into first and last name: middle names dropped, particles kept in
  the last name (`Pending Tasks`).
- First names of 108 of the 144 authors with only an initial
  (`first_name_source`), queries inferred: 85 `ORCID given-names` (ORCID public
  API, `pub.orcid.org/v3.0/<orcid>/person`), 23 `OpenAlex name variants`
  (`/authors/<id>`, `display_name_alternatives`).
- Script not found. By hand: nothing recorded.

## 9. First gender run (146 papers)

- `p29_openalex_authors_fix_gender.tsv`: the gender tool of Drive
  (`gender_inference-main`) on the authors of part of the papers; merged into
  the authors table (data guide: 6,218 author rows, 146 papers).
- Queries: name dictionaries (WGND 2.0, filtered by the author's countries;
  Chinese pinyin; Chinese characters; naampy), and an LLM through vLLM when the
  dictionary confidence is below 0.85 (`dict_bypass_threshold`), 512 requests in
  parallel.
- By hand: nothing recorded.

## 10. Affiliations and mobility

- `elixir_author_affiliation_history.csv` (author × institution: institution
  id, name, country, type, first and last year, years),
  `elixir_author_affiliation_summary.csv` (2013–2026) and
  `..._summary_fullcareer.csv` (whole career): changes, main institution,
  country moves, `flag_possible_merged_profile`.
- Query (inferred: the history has exactly the fields of an OpenAlex author's
  `affiliations`): `GET /authors?filter=openalex:<A1>|…`, field `affiliations`
  (institution and years). Script not found. By hand: nothing recorded.

## 11. BIP! indicators (`openalex_bip.py`, group repo)

- Reads, in November, **the earlier works table (1,326 rows)**, the copy then at
  the root of the group repo (its default input; the same version as
  `def_inputs/`), the sheet
  as CSV (`publications_october2026.csv` = `publications_despina.csv`) and the
  path A results `doi_check.tsv`, `bip_indicators.tsv`, `bip_extras.tsv`.
- Queries: **none**. The indicators come from BIP! DB v23 (Zenodo record
  22300293), downloaded to MN5 scratch (`download.sh`), filtered to the ELIXIR
  identifiers (`filter.sbatch`, 10 Nov 18:54) and joined by `bip_join.py` (path
  A). `openalex_bip.py` gives each row the values of its paper through the
  grouping of `dedup_papers.py`; papers not matched there are looked up by their
  OpenAlex DOI in the filtered files.
- Writes `elixir_works_metadata_openalex_bip.csv` (popularity, influence,
  impulse, citation count and their classes) and `..._bip_extra.csv` (RAM, FWCI,
  3-year FWCI, classes within the topic).
- By hand: nothing.

## 12. Gender of every person (MN5, 10–11 Nov)

1. `dedup_elixir_authors.py`: `elixir_unique_authors.csv` → one row per person
   (`elixir_unique_authors_dedup.csv`, 10 Nov 19:18), then with the
   affiliation countries of the `def_inputs` authors table
   (`elixir_unique_authors_dedup_countries.csv`, 11,470 persons, 11 Nov 01:12).
   Rules in its docstring: non-persons out, rows grouped by name, merged unless
   they hold different ORCIDs.
2. **By hand:** `manual_authors_for_genderize.csv` (10 Nov 16:35): the 51
   authors of step 4, typed in for the gender tool.
3. `infer_gender.py` (prenomen) against a vLLM server, `run_gender.sbatch`:
   - model Qwen3.6-27B-FP8 on 4 GPUs (one server, data parallel 4); temperature
     0.1, top_p 0.8, top_k 20, presence penalty 1.5, max 256 tokens, thinking
     off (`llm.yaml`); 512 requests in parallel;
   - dictionaries WGND, Chinese pinyin, Chinese characters, naampy;
   - run 1, names only → `elixir_unique_authors_dedup_gender.tsv` (11 Nov 00:59);
   - run 2, names and countries → `elixir_unique_authors_dedup_countries_gender.tsv`
     (01:59): 7,091 male, 4,300 female, 79 not retrievable.
4. `link_gender_to_authorships.py` (02:13): gender onto the **22,091
   authorships of `def_inputs`**, matching by OpenAlex ID, then name, ORCID,
   first and last word, same gender → `elixir_all_authors_openalex_gender.tsv`;
   and `review_gender.tsv`: 233 persons to check (116 male in one run and
   female in the other). **By hand: the review; there is no record it was done.**

---

## After the tables: the analyses (12 Nov)

Each analysis copied the tables above into its own folder. Reproduced so far
(steps 14 to 17 of the reproduction log): the authors table with gender, career
indicators, career trajectories and the topic analysis, which make the four
figures of the project slide. Not yet:

- Exploratory analysis (`exploratory_analysis/`, 30 figures).
- The figures of `author_careers/` (`plots_careers.py`, 14 figures).
- Academic age (`calc_acad_age.py`, Drive; one OpenAlex query per author):
  step 17 takes its November output as an input.
- ELIXIR Nodes: the four Drive notebooks (52% of authors linked to a Node, on
  the slide) and `node_gender.py` (`institution_gender/`, 5 figures).

---

## Reproduction log (`elixir_papers_authors/`, 10 Dec)

The scripts follow the November order. There is one step more than the list
above: the full author lists (step 4 below) were part of the lost later
version of `fetch_openalex.py`. Script numbers therefore run 1 to 13.

| Script | November step | Against the November tables |
|---|---|---|
| `01_fine_papers.py` | 1 | **identical**, byte for byte |
| `02_openalex.py` = `fetch_openalex.py`, unchanged | 2 | November download not found; 1,279 of 1,331 rows found today, same OpenAlex work for 1,273 |
| `03_lookups.py` | 3 | 49 of the 52 missed rows found by `/works/doi:`; all 47 November DOI lookups found again; the 41 November PMCID lookups are found today by the batch search of step 2 |
| `04_full_authors.py` | 2 (full lists) | 13 papers cut at 100 authors by the batch search, asked alone: 19,248 → 21,951 authorships |
| `05_hand_papers.py` | 4 | the 6 works and 51 authorships, applied from `curation/` (taken from the November tables by `record_hand_decisions.py`) |
| `06_orcids.py` | 5 | 93 authorships with an ORCID and no ID; 86 filled |
| `07_preprints.py` | 6 | 1,331 of 1,332 rows identical in all 7 columns; row 1701 has a new Europe PMC "Preprint of" link, row 2189's published version is a row whose OpenAlex record changed |
| `08_final_tables.py` | 7 | `keep_for_index` and `duplicate_of_row_id` identical for all 1,332 rows (1,273 kept); `elixir_doi`, `europepmc_id`, `is_preprint`, `published_status`, `published_doi` identical; the other columns differ only where OpenAlex changed (citations, FWCI, funders' names, institutions, topic scores, name spellings) |
| `09_unique_authors.py` | 8 | for the 10,937 author IDs in both, every column matches for ≥ 99% (`is_person` 100%); 254 November IDs and 332 new ones are OpenAlex regrouping its profiles; sorted as November (last name, first name) |
| `10_first_gender.py` | 9 | the 8 gender columns identical for every authorship in both tables; DOI, title and year identical |
| `11_affiliations.py` | 10 | applied to the November history, the formulas give the November value for every author in all columns but the main institution path (65%) and the counts derived from it (≥ 96%) and the merged-profile flag (99.6%); today's OpenAlex affiliations differ (154,286 history rows against 179,298) |
| `12_bip.py` runs `openalex_bip.py`, unchanged | 11 | **identical**, byte for byte (on the earlier 1,326-row works table, as in November) |
| `13_gender.py` runs `dedup_elixir_authors.py` and `link_gender_to_authorships.py`, unchanged | 12 | **identical**, byte for byte: persons with countries (11,470), authorships with gender (22,091), review list (233). The gender runs need a GPU: their November outputs are inputs. `elixir_unique_authors_dedup.csv`, the input of run 1, was made by an earlier version of `dedup_elixir_authors.py` that was overwritten the same night: it cannot be made again |
| `14_authors_gender.py` runs `authors_gender.py`, unchanged | analyses, 12 Nov | **identical**, byte for byte: the authors table with gender every analysis read (22,091 authorships, from the earlier table) |
| `15_career_indicators.py` runs `career_indicators.py`, unchanged | analyses, 12 Nov | **identical**, byte for byte; the publication lists and ORCID check downloaded on MN5 are inputs |
| `16_career_trajectories.py` runs `career_trajectories.py` and `report_pdf.py`, unchanged | analyses, 12 Nov | **identical**: 13 tables, 14 figures pixel for pixel (one of them on the slide), report but its date line |
| `17_topics.py` runs the 6 topic scripts of branch `topics-comparison`, unchanged | analyses, 11-12 Nov | 16 tables and 5 reports **identical**, with the README commands plus three reruns with `--skip-plots` (the November reports were written that way); 28 figures the same picture with matplotlib 3.11.0 (6 to 194 pixels differ, ≤ 0.012%; three of them on the slide); the 16 academic-age figures were drawn on another computer with matplotlib 3.9.2 and differ in size |

### What cannot be reproduced exactly, and why

- **OpenAlex changed since November.** Steps 2 to 11 ask OpenAlex again.
  Citations, FWCI, author profiles (IDs regrouped), names (spellings, Unicode
  forms), institutions and affiliations differ. Two papers have fewer authors in
  OpenAlex today (row 374: 9 instead of 100; row 77: 5 instead of 18).
  November's own download (`openalex_out/`, `works_raw.jsonl`) was not found;
  with it, steps 2 to 11 could be compared value by value.
- **Hand fixes of November (step 5 of the list).** The wrong ORCID/OpenAlex
  attributions fixed by hand are not recorded one by one; without the November
  download they cannot be told apart from OpenAlex's changes.
- **Inferred rules.** The main institution of a year and the merged-profile
  flag (step 11) are rules inferred from the November tables, not exact.
- **GPU runs.** The two gender tool runs (steps 10 and 13) are November outputs
  used as inputs.

---

## Corrections after November

Status: 11 Dec 2026, branch `academic-age-fix`. Steps 1 to 17 reproduce November
and are not changed. The corrections are new steps, 18 to 23, with their
parameters in `config/config.yaml` (`career_years`, `academic_age`, `gender`).

### The problem

The academic-age table of November (`topic_analysis/data/elixir_authors_academic_age.csv`,
made by `calc_acad_age.py`, which took the earliest publication year OpenAlex
gives) has impossible first years: 19 authors before 1900, 65 before 1940, 243
with more than 60 years of academic age (OpenAlex A5068643623: 1676, 350 years;
A5030731998: 1829; A5055611974: 1862; A5112832589: 1881), and 12 with last year
2027. OpenAlex attaches old works of namesakes to living authors. The
affiliation history has the same problem, milder (earliest year 1900).

### The rule (steps 18 and 19)

1. Years before 1940 (`min_year`) and after the current year are dropped.
2. Career start: walking back from the latest year, stop at the first gap
   longer than 10 years (`max_gap`); earlier years are dropped.
3. Years from 2013 on (`protect_from`) are never dropped by rule 2.
4. (step 18) When the academic age is still above 50 (`anchor_above_age`), the
   profile merges namesakes with continuous years (A5068643623: works in every
   decade since 1951). Only the works signed with the institutions, or their
   children, of the author's ELIXIR papers count, and rules 1-3 apply to
   them: `/works?filter=author.id:<A>,authorships.institutions.lineage:<I…>&group_by=publication_year`.
   A5068643623: 1951 → 1980; the ORCID record starts in 1979.

### The steps

| Step | What it does | Result (11 Dec) |
|---|---|---|
| `18_academic_age` | one `GET /works?filter=author.id:<A>&group_by=publication_year` per author (cache `openalex_works_by_year.jsonl`), rules 1-4; November columns plus `first_pub_year_raw`, `dropped_years`, `n_works_dropped`, `anchor`, `first_pub_year_unanchored` | 11,269 authors; 866 with years dropped (18,942 works); 210 anchored, 18 with no institution to anchor; earliest first year 1950, latest last year 2026; 5 ages above 60 (were 243) |
| `19_affiliations_clean` | the same rule on step 11's history; both summaries again with step 11's formulas; `author_affiliation_dropped_years.csv` | 511 authors with years dropped, 746 history rows removed; earliest year 1912 → 1950; whole-career first year changed for 483 authors; **the namesake rule changes 0 cells of the 2013-2026 summary**; 29 authors' window changes only because a 2027 year is dropped (rule 1) |
| `20_topics_age_corrected` | November's age analysis (`attach_author_academic_age.py`, `compare_topic_age_gender_bip.py`, both roles) in two copies of the November folder that differ only in the age table; tables and figures side by side in `comparison/` | the November copy gives November's counts exactly; see below |
| `21_age_orcid_check` | 10 authors (the 4 worst November first years, 6 at random with dropped years) against their public ORCID record | corrected first year within 5 years of ORCID's for 6 of 9 with ORCID works, the raw one for 2 |
| `22_gender` | gender of every person of step 9 with prenomen 2.0 (same prompt as November's 1.x), keyed by today's IDs; model on your own cluster (`backend: hpc`, vLLM; `scripts/mn5/gender.sbatch`) or hosted with your own credits (`backend: api`, only with `send_names_outside: true`) | not run yet (needs the MN5 GPU job) |
| `23_big_table` | one row per authorship with every variable: paper, BIP!, authorship, person, gender (step 22, and November's to compare), corrected academic age and stage, both affiliation summaries; `columns.csv` lists each column's source | tested on November stand-in tables (22,142 rows, 174 columns); runs after step 22 |

`scripts/run_pipeline.py` runs 01-11 and 18-23 in order, with retries; `--start
authors` starts at step 9 for someone who has the tables of step 8.

### Against November

- First year changed for 1,512 authors: **761 by the rule** (17 November first
  years before 1900, 36 in 1900-1939, 708 from 1940 on), 419 because OpenAlex's
  own earliest year is no longer November's (works added or removed since; median
  -1 year), 332 IDs November did not have.
- Researcher stage at the paper (step 20, papers of the November BIP! table):

  | | first author, November → corrected | last author, November → corrected |
  |---|---|---|
  | R1 (0-4 years) | 298 → 307 | 16 → 18 |
  | R2 (5-10) | 408 → 428 | 76 → 81 |
  | R3 (11-20) | 384 → 391 | 442 → 447 |
  | R4 (21+) | 203 → 171 | 740 → 751 |
  | implausible (> 60) | 15 → 0 | 31 → 0 |
  | unknown | 23 → 34 | 26 → 34 |

  First authors: the leading stage (R4) loses 14 women (60 → 46) and 16 men
  (141 → 125). Last authors: women 39% established / 53% leading → 37% / 54%;
  men 33% / 61% → 33% / 60%. The picture of the November figures does not
  change. The papers that become "unknown" (11 first, 8 last) are all authors
  whose November OpenAlex ID no longer exists (254 of 11,191 IDs merged or split
  since November).
- ORCID check (`results/21_age_orcid_check/orcid_check.csv`): A5030731998 1981
  (ORCID 1982), A5068643623 1980 (1979), A5055611974 1992 (1988), A5112832589
  2006 (no works in ORCID). Two random authors keep a first year about 15 years
  before their ORCID works (A5043865112: 1996 vs 2010, A5031861795: 1990 vs
  2005); ORCID lists are often
  incomplete, but these may keep namesake years the gap rule cannot see.

### What the rule cannot fix

- 5 authors are still above 60: A5064003351 (1950), A5069364785 (1951) and
  A5103048260 (1963) have no institution ID on their ELIXIR authorships to
  anchor on; A5051508644 (1961) and A5015988586 (1965) are anchored and still
  too long (one of them looks like two people of the same name, a generation
  apart, at the same institution). 36 more are between 51 and 60.
- Namesake works inside a continuous career, or after 2013, are not detected.
- The analyses join on November's OpenAlex IDs; 254 of them no longer exist.

### How it was run

On a Windows laptop, Python 3.13 (3.12 was not available), with current versions
of the packages of `config/requirements.txt`, not the pinned ones. Steps 1-11
were run again on 10 Dec (the 10 Dec run of the reproduction log was on another
computer): the same counts, but step 11's history has 155,428 rows instead of
154,286 (OpenAlex changed during the day). `curation/hand_authorships.csv` was
rebuilt from the November authors table with the filter of
`record_hand_decisions.py` (the same 51 rows). Step 18 used one OpenAlex key:
11,269 + 210 requests, about 1.1 days of the free daily budget, finished with
prepaid credit.

### Next

- Step 22 on MareNostrum 5 (`scripts/mn5/gender.sbatch`, account and paths to fill), then step 23.
- All the papers of the ELIXIR sheet (2,918 rows: also the 1,587 "RI supported"),
  not only Fine/Probably Fine: step 1 must accept several statuses; about 25,000
  authors; the November hand curation covers only Fine/Probably Fine.
