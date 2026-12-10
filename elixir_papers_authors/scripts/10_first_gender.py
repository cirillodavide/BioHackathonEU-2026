"""Add the first gender run to the authors table.

Step 10 of the November work (path B; "Gender" in the data guide). Before the
gender of every person was inferred on MareNostrum 5 (step 13), the gender tool
of Drive (gender_inference-main) had been run on the authors of 102 OpenAlex
works. Its output, p29_openalex_authors_fix_gender.tsv, was merged into the
authors table: 6,218 authorships of 146 rows got a gender. Running the tool needs
a GPU; this step takes its November output as an input and merges it as
November did.

Reads
  results/08_final_tables/elixir_all_authors_openalex.csv   the authors table
  inputs/p29_openalex_authors_fix_gender.tsv                the output of the tool (November)

Writes (in results/10_first_gender/; the counts go to logs/10_first_gender.json)
  elixir_all_authors_openalex.csv   the authors table with the 8 gender columns, before keep_for_index

Rules
  - An authorship gets the answer of the tool for the same OpenAlex work and
    author position (author_order); the first answer when the file repeats one.
  - Columns: gender, gender_llm_confidence (llm_confidence), gender_reasoning_code
    (reasoning_code), gender_dict_bypass (dict_bypass), gender_wgnd (wgnd_gender),
    gender_wgnd_freq (wgnd_freq), gender_first_name_used (first_name), and
    gender_source = "gender_inference run 1 (fix file)" where there is an answer.

Usage (from elixir_papers_authors/)
  python scripts/10_first_gender.py
"""
from common import INPUTS, read_table, step_folder, write_log, write_table

STEP = "10_first_gender"
# column of the tool's file -> column of the authors table
NEW_NAMES = {"gender": "gender", "llm_confidence": "gender_llm_confidence", "reasoning_code": "gender_reasoning_code",
             "dict_bypass": "gender_dict_bypass", "wgnd_gender": "gender_wgnd", "wgnd_freq": "gender_wgnd_freq",
             "first_name": "gender_first_name_used"}


def main():
    authors = read_table(step_folder("08_final_tables") / "elixir_all_authors_openalex.csv")
    tool = read_table(INPUTS / "p29_openalex_authors_fix_gender.tsv")

    # 1. The tool's answers, with the OpenAlex work written as in the authors table (a URL)
    work_urls = []
    for work_id in tool["openalex_work_id"]:
        work_urls.append("https://openalex.org/" + work_id.split("/")[-1])
    tool["openalex_work_id"] = work_urls
    tool = tool.drop_duplicates(["openalex_work_id", "author_order"])  # the first answer when repeated
    tool = tool[["openalex_work_id", "author_order"] + list(NEW_NAMES)].rename(columns=NEW_NAMES)

    # 2. Each authorship gets the answer for its work and position
    merged = authors.merge(tool, on=["openalex_work_id", "author_order"], how="left").fillna("")
    sources = []
    for gender in merged["gender"]:
        if gender != "":
            sources.append("gender_inference run 1 (fix file)")
        else:
            sources.append("")
    merged["gender_source"] = sources

    # 3. The November column order: the authors table, the gender columns, keep_for_index last
    order = []
    for column in authors.columns:
        if column != "keep_for_index":
            order.append(column)
    order = order + list(NEW_NAMES.values()) + ["gender_source", "keep_for_index"]
    merged = merged[order]

    with_gender = merged[merged["gender"] != ""]
    write_table(merged, step_folder(STEP) / "elixir_all_authors_openalex.csv")
    write_log(STEP, {
        "authorships": len(merged),
        "with_gender": len(with_gender),
        "rows_with_gender": with_gender["row_id"].nunique(),
    })


if __name__ == "__main__":
    main()
