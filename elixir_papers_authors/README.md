# elixir_papers_authors

Project 29 of BioHackathon Europe 2026 (*A gender-informed bibliometric index of
ELIXIR publications*). In November 2026 the on-site team built, from the ELIXIR
Impact sheet, the tables of ELIXIR papers and their authors, and then the
analyses behind the project slide. Part of that work was done by scripts that
were not kept, and part by hand.

This folder reproduces that November work exactly, as numbered scripts, so that
nothing depends on a person: each step writes the same files as in November and
is checked against them. Nothing is improved here. Where November used one
version of the tables in one place and another version elsewhere, that is
reproduced too, and documented.

## Documents

| File | What it is |
|---|---|
| [steps.md](steps.md) | Every November step: what it did, the queries it made, what was done by hand, and how it was reproduced. |
| [lineage.html](lineage.html) | Which files each process read and wrote, across the three versions of the tables (1,326, 1,331 and 1,332 papers), and what reached the slide. Open it in a browser. |
| [redo_map.html](redo_map.html) | Which steps must be redone on one set of tables, which were inferred and need confirming, and what is still by hand or not reproduced. Open it in a browser. |
| [all_results/README.md](all_results/README.md) | Index of all the results: which step made each one, and whether it is the same as in November. |

## Folder structure

```
elixir_papers_authors/
├── README.md
├── steps.md
├── lineage.html
├── redo_map.html
├── scripts/
│   ├── 01_fine_papers.py           step 1   Fine/Probably Fine rows of the sheet
│   ├── 02_openalex.py              step 2   papers and authors from OpenAlex (November script)
│   ├── 03_lookups.py               step 3   papers step 2 missed, one at a time
│   ├── 04_full_authors.py          step 4   full author lists
│   ├── 05_hand_papers.py           step 5   the papers completed by hand
│   ├── 06_orcids.py                step 6   OpenAlex IDs from ORCIDs
│   ├── 07_preprints.py             step 7   preprints and their published versions
│   ├── 08_final_tables.py          step 8   duplicates; works and authors tables
│   ├── 09_unique_authors.py        step 9   one row per author
│   ├── 10_first_gender.py          step 10  first gender run
│   ├── 11_affiliations.py          step 11  affiliations and mobility
│   ├── 12_bip.py                   step 12  BIP! indicators (November script)
│   ├── 13_gender.py                step 13  gender of each person (November scripts)
│   ├── 14_authors_gender.py        step 14  gender on every authorship (November script)
│   ├── 15_career_indicators.py     step 15  career indicators (November script)
│   ├── 16_career_trajectories.py   step 16  career trajectories: slide figure 1 (November scripts)
│   ├── 17_topics.py                step 17  topic analysis: slide figures 2-4 (November scripts)
│   ├── common.py                   tool     code the steps share
│   ├── update_manifest.py          tool     records the files of inputs/ in inputs/MANIFEST.csv
│   ├── record_hand_decisions.py    tool     takes November's hand decisions into curation/
│   └── collect_results.py          tool     gathers every result into all_results/
├── tests/
│   ├── same_as_november.py         compares each step's output with the November file
│   └── november/<step>/            the November files                     (not in git)
├── config/
│   ├── config.yaml                 parameters of the steps
│   ├── requirements.txt            Python packages: steps 1-16, tools, tests
│   └── requirements_topics.txt     Python packages: step 17
├── curation/
│   ├── hand_papers.csv             the 6 works completed by hand in November
│   └── hand_authorships.csv        their 51 authors                       (not in git)
├── inputs/
│   ├── MANIFEST.csv                origin, date and sha256 of every input
│   └── ...                         the input files                        (not in git)
├── logs/
│   └── <step>.json                 counts of the last run of each step
├── results/<step>/                 the output of each step                (not in git)
├── all_results/
│   ├── README.md                   index of the results
│   └── tables/, career_trajectories/, topics/, slide/                    (not in git)
├── cache/                          answers of OpenAlex, Europe PMC, ORCID  (not in git)
└── .venv-topics/                   Python environment of step 17           (not in git)
```

## Requirements

- Python 3.12 and the packages of `config/requirements.txt`.
- Step 17: its own environment with `config/requirements_topics.txt`
  (matplotlib 3.11.0, as in November, so that the figures come out the same).
- The input files. They are not in git; `inputs/MANIFEST.csv` says where each
  one comes from (Drive, MN5, the team repo), and every step checks its sha256
  before reading it.
- Internet access for steps 2 to 11 (OpenAlex, Europe PMC, ORCID). The answers
  are kept in `cache/`, so a second run asks nothing again. The first run of
  step 7 takes about an hour (Europe PMC is slow).

## How to run

From this folder:

```
pip install -r config/requirements.txt

# steps 1 to 16, in order
python scripts/01_fine_papers.py
python scripts/02_openalex.py --input results/01_fine_papers/elixir_fine_probably_fine.csv --out results/02_openalex
python scripts/03_lookups.py
python scripts/04_full_authors.py
python scripts/05_hand_papers.py
python scripts/06_orcids.py
python scripts/07_preprints.py
python scripts/08_final_tables.py
python scripts/09_unique_authors.py
python scripts/10_first_gender.py
python scripts/11_affiliations.py
python scripts/12_bip.py
python scripts/13_gender.py
python scripts/14_authors_gender.py
python scripts/15_career_indicators.py
python scripts/16_career_trajectories.py

# step 17, in its own environment (made once)
python3 -m venv --copies .venv-topics && rm -f .venv-topics/lib64
.venv-topics/bin/pip install -r config/requirements_topics.txt
python scripts/17_topics.py --python .venv-topics/bin/python

# compare with November, and gather the results
python tests/same_as_november.py            # all steps; or: python tests/same_as_november.py <step>
python scripts/collect_results.py
```

Step 2 is the November `fetch_openalex.py`; it also takes `--api-key KEY` or
`--mailto you@org` for OpenAlex.

## Pipeline steps

### Steps 1 to 11: build the tables from the sheet

For most of these steps the November script was not found; the rules were read
from the November tables (see `steps.md`). Steps 8 to 11 differ from November
where OpenAlex has changed since (citations, author profiles, affiliations).

| # | Script | What it does | Writes, in `results/<step>/` | Same as November? |
|---|---|---|---|---|
| 1 | `01_fine_papers.py` | Keeps the Fine/Probably Fine rows of the ELIXIR sheet and adds clean DOI, PMID, PMCID and preprint IDs. | `elixir_fine_probably_fine.csv` (1,331 rows) | identical |
| 2 | `02_openalex.py` | The November `fetch_openalex.py`, unchanged: finds each paper in OpenAlex in batches (DOI, PMID, PMCID) and downloads its metadata and authors. | `works.csv`, `authorships.csv`, `authors.csv`, `unmatched.csv`, `works_raw.jsonl` | November copy not kept; same OpenAlex work for 1,273 rows |
| 3 | `03_lookups.py` | Looks up one at a time, by DOI and then by PMCID, the papers the batch search of step 2 missed. | `works.csv`, `authorships.csv`, `unmatched.csv`, `works_raw.jsonl` | all 47 November DOI lookups found again |
| 4 | `04_full_authors.py` | Joins steps 2 and 3 and downloads again, one at a time, the papers whose author list OpenAlex cut at 100. | `works.csv`, `authorships.csv`, `works_raw.jsonl` | 19,248 → 21,951 authorships |
| 5 | `05_hand_papers.py` | Adds the 5 sheet rows a person completed by hand in November (6 works, 51 authorships), from `curation/`. | `works.csv`, `authorships.csv`, `works_raw.jsonl` | as recorded in November |
| 6 | `06_orcids.py` | Fills the OpenAlex author ID of authors that only had an ORCID, and records where each ORCID came from. | `authorships.csv` | 86 IDs filled; November's hand fixes were not recorded |
| 7 | `07_preprints.py` | Marks the preprints and finds their published version through Europe PMC and OpenAlex. | `works.csv` | 1,331 of 1,332 rows identical |
| 8 | `08_final_tables.py` | Flags duplicate papers (`keep_for_index`) and writes the works table (69 columns) and the authors table. | `elixir_works_metadata_openalex.csv`, `elixir_all_authors_openalex.csv` | duplicates identical for all 1,332 rows |
| 9 | `09_unique_authors.py` | One row per distinct author: splits names, recovers first names that are only an initial (ORCID, OpenAlex), marks groups and consortia. | `elixir_unique_authors.csv` | over 99% of the values |
| 10 | `10_first_gender.py` | Merges into the authors table the first gender run (the Drive gender tool, run in November on 102 papers). | `elixir_all_authors_openalex.csv` (29 columns) | the 8 gender columns identical |
| 11 | `11_affiliations.py` | Downloads each author's affiliation history from OpenAlex and measures mobility since 2013 and over the whole career. | the 3 `elixir_author_affiliation_*.csv` tables | same formulas; values differ where OpenAlex changed |

### Steps 12 to 17: the November analyses behind the slide

These steps run the November scripts unchanged, on copies of the very files
they read in November (in `inputs/`). Each copies the scripts and their data
into `results/<step>/`, laid out as the November folder, and runs them there.

| # | Script | What it does | Writes, in `results/<step>/` | Same as November? |
|---|---|---|---|---|
| 12 | `12_bip.py` | Runs `openalex_bip.py` on the 1,326 works table: the BIP! impact indicators of each paper. | `elixir_works_metadata_openalex_bip.csv`, `..._bip_extra.csv` | identical, byte for byte |
| 13 | `13_gender.py` | Runs the MN5 gender scripts: one row per person (the input of gender run 2), the gender of every authorship, and a review list. | `elixir_unique_authors_dedup_countries.csv`, `elixir_all_authors_openalex_gender.tsv`, `review_gender.tsv` | identical, byte for byte |
| 14 | `14_authors_gender.py` | Runs `authors_gender.py`: puts the gender of each person on the 22,091 authorships of the 1,326 version. | `elixir_all_authors_openalex_gender.csv` | identical, byte for byte |
| 15 | `15_career_indicators.py` | Runs `career_indicators.py`: academic age, gaps and first/last-author shares of 1,792 persons. | `career_indicators_first_last_corresponding.tsv` | identical, byte for byte |
| 16 | `16_career_trajectories.py` | Runs `career_trajectories.py` and `report_pdf.py`: career tables, 14 figures and a PDF report. | `results/`: 13 tables, 14 figures, report | identical; figures pixel for pixel |
| 17 | `17_topics.py` | Runs the 6 topic scripts: ELIXIR against OpenAlex by topic, gender and academic age. | `results/`: 16 tables, 44 figures, 5 reports | tables and reports identical; 28 figures the same picture; 16 age figures drawn on another computer in November |

The four figures of the project slide (`BHEU26_P29_slide.pptx`):

| Slide | File |
|---|---|
| Women become senior authors later | `results/16_career_trajectories/results/career_trajectories_figures/reaching_last_authorship_first_authors.png` |
| ELIXIR papers are highly cited | `results/17_topics/results/figures/topic_comparison_figures/forest_pct_cc_top10.png` |
| Few women lead ELIXIR papers | `results/17_topics/results/figures/topic_last_author_gender_figures/share_by_topic.png` |
| ...but papers led by women are cited just as much | `results/17_topics/results/figures/topic_gender_figures/bars_pct_cc_top10.png` |

`scripts/collect_results.py` also copies them to `all_results/slide/`.

## Tools

Scripts that are not November steps.

| Script | What it does | When to run it |
|---|---|---|
| `scripts/common.py` | Shared code: folders, reading and writing tables, logs, cached web requests, running the November scripts. | imported by the steps |
| `scripts/update_manifest.py` | Records every file of `inputs/` with its sha256 in `inputs/MANIFEST.csv`. | after adding a file to `inputs/` |
| `scripts/record_hand_decisions.py` | Takes November's hand decisions out of the November tables into `curation/`. | once (already done) |
| `scripts/collect_results.py` | Copies every result into `all_results/`, ordered by kind, with an index. | after the steps |
| `tests/same_as_november.py` | Compares each step's output with the November file of the same name: tables as text, figures by pixels, reports without their date line. | after a step |

## Inputs

All listed, with origin and sha256, in `inputs/MANIFEST.csv`. Each keeps the
name of its source file.

| File or folder in `inputs/` | What | Why it is an input |
|---|---|---|
| `Publications_Oct2026.xlsx` | ELIXIR Impact sheet, the one used in November | the starting point |
| `p29_openalex_authors_fix_gender.tsv` | first gender run (Drive tool) | needs a GPU (step 10) |
| `def_inputs/elixir_works_metadata_openalex.csv`, `def_inputs/elixir_all_authors_openalex.csv` | the works and authors tables of the 1,326 version | November steps 12, 13 and 14 read them, not the 1,332 tables of step 8 |
| `group_repo/` | `openalex_bip.py` and the scripts it imports, the sheet as CSV, path A results, filtered BIP! DB v23, OpenAlex cache | what step 12 read in November, in the layout the script expects |
| `gender_folder/` | the two MN5 gender scripts, the unique authors table, the two gender runs | what step 13 read; the gender runs need a GPU |
| `authors_gender/` | `authors_gender.py` | what step 14 runs |
| `author_careers/` | the author_careers scripts; the publication lists and ORCID check downloaded on MN5 | what step 15 runs and reads; the downloads take days of OpenAlex budget |
| `career_trajectories/` | `career_trajectories.py`, `report_pdf.py`, README | what step 16 runs |
| `topic_analysis/` | the 6 topic scripts, README, their 4 tables, the saved BIP! answers and OpenAlex samples | what step 17 runs and reads (branch `topics-comparison`) |
| `authors_elixir_nodes/data/graph.sqlite` | the ELIXIR knowledge graph given to the team (Drive, 12 Nov): people, organisations, ELIXIR Nodes and their links | read in November by the Nodes notebook `02_link_authors_by_graph.ipynb`; not used by any step yet |

## Not in git

`inputs/` (except `MANIFEST.csv`), `results/`, `cache/`, `tests/november/`,
`curation/hand_authorships.csv` and the result folders of `all_results/` hold
names, ORCIDs or other data of people, and this repository is public. They are
listed in `.gitignore`. `.venv-topics/` is not in git either: it is made with
the commands above.

## Status and next steps

All 17 steps run and are checked against November (table above). Not
reproduced yet: academic age (`calc_acad_age.py`), the ELIXIR Nodes notebooks,
`node_gender.py`, the exploratory analysis and `plots_careers.py`. What has to
be redone, confirmed or done by hand before the run from scratch is in
[redo_map.html](redo_map.html).
