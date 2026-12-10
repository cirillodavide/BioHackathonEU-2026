"""
Download OpenAlex metadata for the ELIXIR "Fine/Probably Fine" publications.

Input : elixir_fine_probably_fine.csv  (row_id, doi_clean, pmid, pmcid, ... from the ELIXIR Impact sheet)
Output: openalex_out/
    works.csv          one row per publication (metadata, topics, citations, FWCI, percentiles)
    authorships.csv    one row per publication x author (position, ORCID, institutions, countries)
    authors.csv        one row per unique author (h-index, i10, works and citation counts)
    unmatched.csv      rows not found in OpenAlex
    works_raw.jsonl    raw OpenAlex records, for anything not flattened here

Usage:
    pip install requests pandas
    python fetch_openalex.py                      # basic
    python fetch_openalex.py --api-key KEY        # OpenAlex API key (recommended)
    python fetch_openalex.py --mailto you@org     # polite pool, if you have no key
    python fetch_openalex.py --no-author-stats    # skip the per-author h-index step
"""
import argparse, json, os, sys, time
import pandas as pd
import requests

API = "https://api.openalex.org"
BATCH = 50  # OpenAlex allows up to 50 values in an OR filter


def get(session, url, params, tries=6):
    for i in range(tries):
        try:
            r = session.get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** i)
                continue
            print(f"  HTTP {r.status_code}: {r.text[:200]}", file=sys.stderr)
            return None
        except requests.RequestException as e:
            print(f"  network error: {e}; retrying", file=sys.stderr)
            time.sleep(2 ** i)
    return None


def batched(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def fetch_by_filter(session, base, key, values):
    """Return {value: work} for an OR filter such as doi:a|b|c."""
    found = {}
    values = sorted(set(v for v in values if v))
    for k, chunk in enumerate(batched(values, BATCH), 1):
        params = dict(base, filter=f"{key}:" + "|".join(chunk), **{"per-page": 200})
        data = get(session, f"{API}/works", params)
        for w in (data or {}).get("results", []):
            ids = w.get("ids", {})
            if key == "doi":
                v = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            elif key == "pmid":
                v = (ids.get("pmid") or "").rsplit("/", 1)[-1]
            else:
                v = (ids.get("pmcid") or "").rsplit("/", 1)[-1].upper()
                v = v if v.startswith("PMC") else "PMC" + v
            if v:
                found[v] = w
        print(f"  {key}: batch {k}, {len(found)} found so far")
        time.sleep(0.12)
    return found


def flatten_work(w):
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    pt = w.get("primary_topic") or {}
    cnp = w.get("citation_normalized_percentile") or {}
    cbp = w.get("cited_by_percentile_year") or {}
    oa = w.get("open_access") or {}
    topics = w.get("topics") or []
    return {
        "openalex_id": w.get("id"),
        "oa_doi": w.get("doi"),
        "oa_title": w.get("title"),
        "publication_year": w.get("publication_year"),
        "publication_date": w.get("publication_date"),
        "type": w.get("type"),
        "language": w.get("language"),
        "source_name": src.get("display_name"),
        "source_type": src.get("type"),
        "is_oa": oa.get("is_oa"),
        "oa_status": oa.get("oa_status"),
        "is_retracted": w.get("is_retracted"),
        "authors_count": len(w.get("authorships") or []),
        "cited_by_count": w.get("cited_by_count"),
        "fwci": w.get("fwci"),
        "citation_percentile": cnp.get("value"),
        "top_1_percent": cnp.get("is_in_top_1_percent"),
        "top_10_percent": cnp.get("is_in_top_10_percent"),
        "cited_by_percentile_min": cbp.get("min"),
        "cited_by_percentile_max": cbp.get("max"),
        "referenced_works_count": w.get("referenced_works_count"),
        "counts_by_year": json.dumps(w.get("counts_by_year") or []),
        "primary_topic": pt.get("display_name"),
        "primary_topic_score": pt.get("score"),
        "subfield": (pt.get("subfield") or {}).get("display_name"),
        "field": (pt.get("field") or {}).get("display_name"),
        "domain": (pt.get("domain") or {}).get("display_name"),
        "all_topics": "; ".join(t.get("display_name", "") for t in topics),
        "all_subfields": "; ".join(sorted({(t.get("subfield") or {}).get("display_name", "") for t in topics})),
        "keywords": "; ".join(k.get("display_name", "") for k in (w.get("keywords") or [])),
        "sdgs": "; ".join(s.get("display_name", "") for s in (w.get("sustainable_development_goals") or [])),
        "grants": "; ".join(f"{g.get('funder_display_name','')}:{g.get('award_id') or ''}" for g in (w.get("grants") or [])),
    }


def flatten_authorships(row_id, w):
    out = []
    auths = w.get("authorships") or []
    for i, a in enumerate(auths, 1):
        au = a.get("author") or {}
        insts = a.get("institutions") or []
        out.append({
            "row_id": row_id,
            "openalex_work_id": w.get("id"),
            "author_order": i,
            "n_authors": len(auths),
            "author_position": a.get("author_position"),
            "is_corresponding": a.get("is_corresponding"),
            "author_id": au.get("id"),
            "author_name": au.get("display_name"),
            "raw_author_name": a.get("raw_author_name"),
            "orcid": au.get("orcid"),
            "institutions": "; ".join(x.get("display_name", "") for x in insts),
            "institution_ids": "; ".join(x.get("id", "") for x in insts),
            "institution_countries": "; ".join(x.get("country_code") or "" for x in insts),
            "countries": "; ".join(a.get("countries") or []),
            "raw_affiliations": " | ".join(a.get("raw_affiliation_strings") or []),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="elixir_fine_probably_fine.csv")
    ap.add_argument("--out", default="openalex_out")
    ap.add_argument("--api-key")
    ap.add_argument("--mailto")
    ap.add_argument("--no-author-stats", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    df = pd.read_csv(args.input, dtype=str).fillna("")
    base = {}
    if args.api_key:
        base["api_key"] = args.api_key
    if args.mailto:
        base["mailto"] = args.mailto
    s = requests.Session()
    s.headers["User-Agent"] = "elixir-biohackathon-p29/1.0"

    print(f"{len(df)} publications to match")
    by_doi = fetch_by_filter(s, base, "doi", df["doi_clean"].tolist())
    by_pmid = fetch_by_filter(s, base, "pmid", df.loc[df["doi_clean"].map(lambda d: d not in by_doi), "pmid"].tolist())
    left = df[df["doi_clean"].map(lambda d: d not in by_doi) & df["pmid"].map(lambda p: p not in by_pmid)]
    by_pmcid = fetch_by_filter(s, base, "pmcid", left["pmcid"].str.upper().tolist())

    works, auths, unmatched = [], [], []
    with open(os.path.join(args.out, "works_raw.jsonl"), "w", encoding="utf-8") as raw:
        for _, r in df.iterrows():
            w, how = None, ""
            if r["doi_clean"] in by_doi:
                w, how = by_doi[r["doi_clean"]], "doi"
            elif r["pmid"] and r["pmid"] in by_pmid:
                w, how = by_pmid[r["pmid"]], "pmid"
            elif r["pmcid"] and r["pmcid"].upper() in by_pmcid:
                w, how = by_pmcid[r["pmcid"].upper()], "pmcid"
            if w is None:
                unmatched.append(r.to_dict())
                continue
            raw.write(json.dumps({"row_id": r["row_id"], "match": how, "work": w}) + "\n")
            works.append({"row_id": r["row_id"], "match_method": how, "elixir_doi": r["DOI"],
                          "elixir_pmid_or_id": r["EuroPMC ID (pmid)"], **flatten_work(w)})
            auths.extend(flatten_authorships(r["row_id"], w))

    pd.DataFrame(works).to_csv(os.path.join(args.out, "works.csv"), index=False)
    pd.DataFrame(auths).to_csv(os.path.join(args.out, "authorships.csv"), index=False)
    pd.DataFrame(unmatched).to_csv(os.path.join(args.out, "unmatched.csv"), index=False)
    print(f"matched {len(works)} / {len(df)}; {len(auths)} authorships; {len(unmatched)} unmatched")

    if args.no_author_stats or not auths:
        return
    ids = sorted({a["author_id"].rsplit("/", 1)[-1] for a in auths if a["author_id"]})
    print(f"fetching stats for {len(ids)} authors")
    rows = []
    for k, chunk in enumerate(batched(ids, BATCH), 1):
        data = get(s, f"{API}/authors", dict(base, filter="openalex:" + "|".join(chunk), **{"per-page": 200}))
        for a in (data or {}).get("results", []):
            st = a.get("summary_stats") or {}
            lki = a.get("last_known_institutions") or []
            rows.append({
                "author_id": a.get("id"),
                "author_name": a.get("display_name"),
                "orcid": a.get("orcid"),
                "works_count": a.get("works_count"),
                "cited_by_count": a.get("cited_by_count"),
                "h_index": st.get("h_index"),
                "i10_index": st.get("i10_index"),
                "two_yr_mean_citedness": st.get("2yr_mean_citedness"),
                "last_known_institutions": "; ".join(x.get("display_name", "") for x in lki),
                "last_known_countries": "; ".join(x.get("country_code") or "" for x in lki),
            })
        if k % 20 == 0:
            print(f"  authors: batch {k}, {len(rows)} done")
        time.sleep(0.12)
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "authors.csv"), index=False)
    print(f"authors.csv: {len(rows)} authors")


if __name__ == "__main__":
    main()
