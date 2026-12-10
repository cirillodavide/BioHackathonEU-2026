"""What the scripts of elixir_papers_authors/ share: folders, reading and writing tables, logs, web requests.

Folders (relative to elixir_papers_authors/):
  inputs/           data copied from outside, listed in inputs/MANIFEST.csv with
                    their sha256
  config/           config.yaml: parameters of the steps
  curation/         hand decisions, one CSV per kind
  cache/            answers of the web APIs, so nothing is asked twice
  results/<step>/   the tables one step writes, with their November names (not in
                    git); <step> is the name of its script without .py (01_fine_papers)
  logs/<step>.json  what the last run of a step did: rows in and out, key counts
  tests/            the check that each step gives the November tables
                    (tests/november/<step>/: the November tables, not in git)
"""
import csv
import datetime
import hashlib
import importlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import pandas as pd
import requests
import yaml

# The folder elixir_papers_authors/ (this file is in elixir_papers_authors/scripts/)
PIECE = pathlib.Path(__file__).resolve().parent.parent
INPUTS = PIECE / "inputs"
CONFIG = PIECE / "config"
CURATION = PIECE / "curation"
CACHE = PIECE / "cache"
RESULTS = PIECE / "results"
LOGS = PIECE / "logs"
NOVEMBER = PIECE / "tests" / "november"
MANIFEST = INPUTS / "MANIFEST.csv"
MANIFEST_COLUMNS = ["file", "origin", "date", "sha256", "notes"]


# --- Folders and settings --------------------------------------------------------

def step_folder(step):
    """results/<step>/: the tables a step writes (the next steps read them here)."""
    return RESULTS / step


def config():
    """The settings of config/config.yaml, as a dictionary."""
    with open(CONFIG / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


# --- Checking that an input is the right copy --------------------------------------

def sha256(path):
    """The sha256 fingerprint of a file: two files with the same one are the same file."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def read_manifest():
    """The rows of inputs/MANIFEST.csv, by file name: {file: row}."""
    if not MANIFEST.exists():
        return {}
    rows = {}
    with open(MANIFEST, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["file"]] = row
    return rows


def is_input(path):
    """True when the file is inside inputs/."""
    return INPUTS in pathlib.Path(path).resolve().parents


def check_input(path):
    """Stop the script when a file of inputs/ is not in the manifest, or is another copy."""
    name = pathlib.Path(path).resolve().relative_to(INPUTS).as_posix()
    manifest = read_manifest()
    if name not in manifest:
        raise SystemExit(f"inputs/{name} is not in inputs/MANIFEST.csv (run scripts/update_manifest.py)")
    if sha256(path) != manifest[name]["sha256"]:
        raise SystemExit(f"inputs/{name} is not the copy listed in inputs/MANIFEST.csv")


# --- Reading and writing tables ---------------------------------------------------

def read_table(path, columns=None):
    """A CSV, TSV or Excel file as a table of text: no type guessing, empty cells are ''.

    columns: the column names, for a file without a header row."""
    path = pathlib.Path(path)
    if is_input(path):
        check_input(path)
    if path.suffix == ".xlsx":
        return pd.read_excel(path, dtype=str).fillna("")
    if path.suffix in (".tsv", ".gz"):
        separator = "\t"
    else:
        separator = ","
    if columns:
        return pd.read_csv(path, sep=separator, dtype=str, keep_default_na=False, encoding="utf-8-sig",
                           header=None, names=columns)
    return pd.read_csv(path, sep=separator, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def write_table(table, path):
    """Write a table as CSV (or TSV when the name ends in .tsv), creating its folder."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix in (".tsv", ".gz"):
        separator = "\t"
    else:
        separator = ","
    table.to_csv(path, sep=separator, index=False)
    return path


def write_log(step, counts):
    """Print the counts of a run and keep them in logs/<step>.json."""
    for name in counts:
        print(f"  {name}: {counts[name]}")
    record = {"step": step, "date": datetime.datetime.now().isoformat(timespec="seconds")}
    record.update(counts)
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / f"{step}.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")


# --- Web requests, with a cache ----------------------------------------------------
# Every answer is kept in cache/<name>.jsonl, one line per question: {"key": ..., "answer": ...}.
# Running a step again uses the saved answers, so it gives the same result and asks nothing.

_caches = {}  # {cache file name: {key: answer}}, loaded once


def load_cache(name):
    """The saved answers of cache/<name>.jsonl, as {key: answer}."""
    if name not in _caches:
        answers = {}
        path = CACHE / f"{name}.jsonl"
        if path.exists():
            with open(path, encoding="utf-8") as f:
                for line in f:
                    record = json.loads(line)
                    answers[record["key"]] = record["answer"]
        _caches[name] = answers
    return _caches[name]


def save_answer(name, key, answer):
    """Keep one answer in memory and at the end of cache/<name>.jsonl."""
    load_cache(name)[key] = answer
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / f"{name}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"key": key, "answer": answer}) + "\n")


def get_json(cache_name, key, url, params=None, headers=None):
    """The JSON answer of a web API, from the cache or asked now (None when there is no such record).

    It tries up to 6 times when the server is busy (waiting 1, 2, 4... seconds)
    and pauses a little after each question, to be polite with the API."""
    answers = load_cache(cache_name)
    if key in answers:
        return answers[key]
    answer = None
    for attempt in range(6):
        response = requests.get(url, params=params, headers=headers, timeout=120)
        if response.status_code == 200:
            answer = response.json()
            break
        if response.status_code == 404:
            break
        time.sleep(2 ** attempt)
    time.sleep(0.12)
    save_answer(cache_name, key, answer)
    return answer


# --- The November script of step 2 ---------------------------------------------------

def load_november_fetch_openalex():
    """The November script fetch_openalex.py (scripts/02_openalex.py), to use its functions.

    Its name starts with a number, so `import 02_openalex` is not valid Python;
    importlib.import_module does the same import from the name as text."""
    return importlib.import_module("02_openalex")


# --- Running the November analyses as they were ---------------------------------------

def copy_into(source, destination):
    """Copy a file, or a whole folder, to destination (creating the folders it needs)."""
    destination = pathlib.Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if pathlib.Path(source).is_dir():
        shutil.copytree(source, destination, dirs_exist_ok=True)
    else:
        shutil.copy2(source, destination)


def run_script(arguments, folder, extra_environment=None, python=None):
    """Run a November script as a separate program, from folder, and stop if it fails.

    arguments: the script and its options, e.g. ["scripts/count_topics.py", "--top", "5"].
    python: the Python to run it with (default: the one running this step)."""
    if python is None:
        python = sys.executable
    python = os.path.abspath(python)  # a relative path would be read from inside folder
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"  # do not leave __pycache__ next to the November code
    if extra_environment:
        environment.update(extra_environment)
    print("  running:", " ".join(arguments))
    subprocess.run([str(python)] + arguments, cwd=folder, check=True, env=environment)
