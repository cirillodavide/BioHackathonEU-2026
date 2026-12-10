# elixir_papers_authors: the tables of ELIXIR papers and their authors, rebuilt as in November

In November the on-site team built, from the ELIXIR Impact sheet, the tables
every analysis used (path B in `specs/reorganization/`). Some of it was done by
scripts that were not found, some by hand. This folder rebuilds those tables
with scripts only, in the November order, and checks each against the November
table of the same name. Nothing is improved here; that comes after (decision
R10). Where November made a mistake (e.g. steps 12 and 13 read an earlier
version of the tables), it is reproduced, and said so.

- **All the November steps, their queries and what was done by hand:** [steps.md](steps.md)
- **Which data each process read and wrote (the three versions of the tables), and what reached the slide:** [lineage.html](lineage.html)
- **Which steps to redo, which were inferred, and what is still by hand or not reproduced:** [redo_map.html](redo_map.html)

Run the commands from this folder (`elixir_papers_authors/`).

## Steps

| # | Script | What it does | Writes, in `results/<step>/` (November names) | Against November |
|---|---|---|---|---|
| 1 | `01_fine_papers.py` | Keeps the Fine/Probably Fine rows of the ELIXIR sheet and adds clean DOI, PMID, PMCID and preprint IDs. | `elixir_fine_probably_fine.csv`: the 1,331 Fine/Probably Fine rows with clean identifiers | **identical** |
| 2 | `02_openalex.py` | The November `fetch_openalex.py`, unchanged: finds each paper in OpenAlex in batches (DOI, PMID, PMCID) and downloads its metadata and authors. | `works.csv`, `authorships.csv`, `authors.csv`, `unmatched.csv`, `works_raw.jsonl` | November copy not found; same OpenAlex work for 1,273 rows |
| 3 | `03_lookups.py` | Looks up one at a time, by DOI and then by PMCID, the papers the batch search of step 2 missed. | the rows step 2 missed, found one at a time | all 47 November DOI lookups found again |
| 4 | `04_full_authors.py` | Joins steps 2 and 3 and downloads again, one at a time, the papers whose author list OpenAlex cut at 100. | steps 2 and 3 with the full author list of the 13 papers OpenAlex cut at 100 | 19,248 → 21,951 authorships |
| 5 | `05_hand_papers.py` | Adds the 5 sheet rows a person completed by hand in November (6 works, 51 authorships), from `curation/`. | the 6 papers and 51 authorships completed by hand, applied from `curation/` | as recorded in November |
| 6 | `06_orcids.py` | Fills the OpenAlex author ID of authors that only had an ORCID, and records where each ORCID came from. | all authorships, OpenAlex IDs filled from ORCIDs, `orcid_source` | 86 IDs filled |
| 7 | `07_preprints.py` | Marks the preprints and finds their published version through Europe PMC and OpenAlex. | works with `is_preprint` and `published_*` | 1,331 of 1,332 rows identical |
| 8 | `08_final_tables.py` | Flags duplicate papers (`keep_for_index`) and writes the final works table (69 columns) and authors table. | `elixir_works_metadata_openalex.csv` (69 columns), the authors table | duplicates and `keep_for_index` identical for all 1,332 rows; metadata differs where OpenAlex changed |
| 9 | `09_unique_authors.py` | One row per distinct author: splits names, recovers first names that are only an initial (ORCID, OpenAlex), marks groups and consortia. | `elixir_unique_authors.csv` | ≥ 99% of the values of the authors in both |
| 10 | `10_first_gender.py` | Merges into the authors table the first gender run (the Drive gender tool, run in November on 102 works). | `elixir_all_authors_openalex.csv` (29 columns) | the 8 gender columns identical |
| 11 | `11_affiliations.py` | Downloads each author's affiliation history from OpenAlex and measures mobility since 2013 and over the whole career. | the 3 affiliation tables | formulas checked on the November history; values differ where OpenAlex changed |
| 12 | `12_bip.py` | Runs the November `openalex_bip.py`, unchanged, to attach the BIP! impact indicators to each paper. | `elixir_works_metadata_openalex_bip.csv`, `..._bip_extra.csv` | **identical**, byte for byte |
| 13 | `13_gender.py` | Runs the November MN5 gender scripts, unchanged: one row per person, the gender of every authorship and a review list. | persons with countries, authorships with gender, review list | **identical**, byte for byte |
| 14 | `14_authors_gender.py` | Runs the November `authors_gender.py`: gives every authorship the gender of its person; the table all analyses read. | `elixir_all_authors_openalex_gender.csv`: the authors table every analysis read | **identical**, byte for byte |
| 15 | `15_career_indicators.py` | Runs the November `career_indicators.py`: academic age, gaps and first/last-author shares per author. | `career_indicators_first_last_corresponding.tsv` | **identical**, byte for byte |
| 16 | `16_career_trajectories.py` | Runs the November `career_trajectories.py` and `report_pdf.py`: career tables, figures and a PDF report. | `results/`: 13 tables, 14 figures, report (.md, .pdf) | **identical**: tables byte for byte, figures pixel for pixel, report but its date line |
| 17 | `17_topics.py --python .venv-topics/bin/python` | Runs the 6 November topic scripts: ELIXIR against OpenAlex by topic, gender and academic age. | `results/`: 16 tables, 44 figures, 5 reports | 16 tables and 5 reports **identical**; 28 figures the same picture (≤ 0.012% of pixels differ); the 16 age figures differ in size (drawn on another computer in November) |

Steps 14 to 17 are the November analyses behind the project slide
(`BHEU26_P29_slide.pptx`): its four figures are `16_career_trajectories/results/
career_trajectories_figures/reaching_last_authorship_first_authors.png` and,
in `17_topics/results/figures/`, `topic_comparison_figures/forest_pct_cc_top10.png`,
`topic_last_author_gender_figures/share_by_topic.png` and
`topic_gender_figures/bars_pct_cc_top10.png`. Each of these steps copies the
November scripts and their data into `results/<step>/`, laid out as the
November folder, and runs them there with the commands of their README.

After a step: `python tests/same_as_november.py <step>` (or without a step, all
of them). Steps 8 to 11 differ from November because OpenAlex changed since
(citations, author profiles, affiliations); `steps.md` gives, per column, how
much and why.

## Folders

```
scripts/01_fine_papers.py …         the November steps, numbered in order
scripts/common.py                   what the steps share: folders, reading and writing tables, logs,
                                    cached web requests, running the November scripts
scripts/update_manifest.py          records a new file of inputs/ in inputs/MANIFEST.csv
scripts/record_hand_decisions.py    takes November's hand decisions out of its tables into curation/ (run once)
scripts/collect_results.py          gathers every result into all_results/ (run after the steps)
curation/                           hand decisions of November, as data (author lists not in git)
results/<step>/                     the tables of each step, November names (not in git)
all_results/                        all the results in one place, by kind: tables/, career_trajectories/,
                                    topics/, slide/ (the 4 slide figures), README.md (index; only it in git)
logs/<step>.json                    what the last run of each step did: rows in and out
cache/                              API answers (OpenAlex, Europe PMC, ORCID), so nothing is asked twice (not in git)
tests/same_as_november.py           not a November step: checks each step gives the November tables
tests/november/<step>/              the November tables of each step (not in git)
inputs/                             what November started from or could not be redone (not in git)
inputs/MANIFEST.csv                 origin, date, sha256 and role of every input
config/config.yaml                  parameters of the steps
config/requirements_topics.txt      Python packages of step 17 (matplotlib 3.11.0, as in November)
.venv-topics/                       that Python environment, made with copies, no symbolic links (not in git)
```

## Inputs

All listed, with origin and sha256, in `inputs/MANIFEST.csv`.

| File | What | Why it is an input |
|---|---|---|
| `Publications_Oct2026.xlsx` | ELIXIR Impact sheet, the one used in November | the starting point |
| `p29_openalex_authors_fix_gender.tsv` | first gender run (Drive tool) | needs a GPU (step 10) |
| `def_inputs/elixir_works_metadata_openalex.csv`, `def_inputs/elixir_all_authors_openalex.csv` | the works and authors tables of the 1,326 version (see lineage.html) | November steps 12, 13 and 14 read them, not the 1,332 tables of step 8 |
| `group_repo/` | `openalex_bip.py` and the scripts it imports, the sheet as CSV, path A results, filtered BIP! DB v23, OpenAlex cache | what step 12 read in November, in the layout the script expects |
| `gender_folder/` | the two MN5 gender scripts, the unique authors table, the two gender runs | what step 13 read; the runs need a GPU |
| `authors_gender/` | `authors_gender.py` | what step 14 runs |
| `author_careers/` | the author_careers scripts; the publication lists and ORCID check downloaded on MN5 | what step 15 runs and reads; the downloads take days of OpenAlex budget |
| `career_trajectories/` | `career_trajectories.py`, `report_pdf.py`, README | what step 16 runs |
| `topic_analysis/` | the 6 topic scripts, README, their 4 tables, the saved BIP! answers and OpenAlex samples | what step 17 runs and reads (branch `topics-comparison`) |
| `authors_elixir_nodes/data/graph.sqlite` | the ELIXIR knowledge graph given to the team (Drive, 12 Nov): people, organisations, ELIXIR Nodes and their links | read in November by the ELIXIR Nodes notebook `02_link_authors_by_graph.ipynb`; for the Nodes step, not reproduced yet |

## Not in git

`inputs/` (except the manifest), `results/`, `cache/`, `tests/november/` and
`curation/hand_authorships.csv`: they contain names of people.
