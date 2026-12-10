# all_results: every result of the reproduction, in one place

Made by `scripts/collect_results.py` from `results/<step>/` (copies; run it again after the steps).
`same as November` is what `tests/same_as_november.py` says: identical, same picture (figures
drawn on another computer, ≤ 0.05% of pixels differ), differs (see steps.md for why).

| File | Made by step | Same as November |
|---|---|---|
| `tables/elixir_fine_probably_fine.csv` | `01_fine_papers` | identical |
| `tables/elixir_works_metadata_openalex.csv` | `08_final_tables` | differs |
| `tables/elixir_unique_authors.csv` | `09_unique_authors` | differs |
| `tables/elixir_all_authors_openalex.csv` | `10_first_gender` | differs |
| `tables/elixir_author_affiliation_history.csv` | `11_affiliations` | differs |
| `tables/elixir_author_affiliation_summary.csv` | `11_affiliations` | differs |
| `tables/elixir_author_affiliation_summary_fullcareer.csv` | `11_affiliations` | differs |
| `tables/elixir_works_metadata_openalex_bip.csv` | `12_bip` | identical |
| `tables/elixir_works_metadata_openalex_bip_extra.csv` | `12_bip` | identical |
| `tables/elixir_unique_authors_dedup_countries.csv` | `13_gender` | identical |
| `tables/elixir_all_authors_openalex_gender.tsv` | `13_gender` | identical |
| `tables/review_gender.tsv` | `13_gender` | identical |
| `tables/elixir_all_authors_openalex_gender.csv` | `14_authors_gender` | identical |
| `tables/career_indicators_first_last_corresponding.tsv` | `15_career_indicators` | identical |
| `career_trajectories/career_trajectories_figures/career_stages_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/career_stages_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/first_author_share_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/first_author_share_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/gap_lengths_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/gap_lengths_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/gaps_by_career_year_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/gaps_by_career_year_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/gaps_per_person_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/gaps_per_person_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/last_author_share_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/last_author_share_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/reaching_last_authorship_first_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_figures/reaching_last_authorship_last_authors.png` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_report.md` | `16_career_trajectories` | identical |
| `career_trajectories/career_trajectories_report.pdf` | `16_career_trajectories` | no November copy |
| `career_trajectories/gap_lengths_first_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/gap_lengths_last_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/gaps_by_year_first_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/gaps_by_year_last_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/gaps_per_person_first_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/gaps_per_person_last_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/positions_first_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/positions_last_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/reaching_last_first_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/reaching_last_last_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/stages_first_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/stages_last_authors.csv` | `16_career_trajectories` | identical |
| `career_trajectories/summary_by_group_and_gender.csv` | `16_career_trajectories` | identical |
| `topics/elixir_works_with_first_author_gender.csv` | `17_topics` | identical |
| `topics/elixir_works_with_first_author_gender_age.csv` | `17_topics` | identical |
| `topics/elixir_works_with_last_author_gender.csv` | `17_topics` | identical |
| `topics/elixir_works_with_last_author_gender_age.csv` | `17_topics` | identical |
| `topics/figures/age_gender_figures/bars_median_cc.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/bars_median_impulse.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/bars_pct_cc_top10.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/bars_pct_imp_top10.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/bars_pct_inf_top10.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/bars_pct_pop_top10.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/counts_by_stage.png` | `17_topics` | differs |
| `topics/figures/age_gender_figures/share_by_gender.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/bars_median_cc.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/bars_median_impulse.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/bars_pct_cc_top10.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/bars_pct_imp_top10.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/bars_pct_inf_top10.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/bars_pct_pop_top10.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/counts_by_stage.png` | `17_topics` | differs |
| `topics/figures/last_author_age_gender_figures/share_by_gender.png` | `17_topics` | differs |
| `topics/figures/topic_comparison_figures/forest_median_cc.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/forest_median_impulse.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/forest_pct_cc_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/forest_pct_imp_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/forest_pct_inf_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/forest_pct_pop_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/null_hist_median_cc.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/null_hist_median_impulse.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/null_hist_pct_cc_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/null_hist_pct_imp_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/null_hist_pct_inf_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_comparison_figures/null_hist_pct_pop_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/bars_median_cc.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/bars_median_impulse.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/bars_pct_cc_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/bars_pct_imp_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/bars_pct_inf_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/bars_pct_pop_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/counts_by_topic.png` | `17_topics` | same picture |
| `topics/figures/topic_gender_figures/share_by_topic.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/bars_median_cc.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/bars_median_impulse.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/bars_pct_cc_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/bars_pct_imp_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/bars_pct_inf_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/bars_pct_pop_top10.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/counts_by_topic.png` | `17_topics` | same picture |
| `topics/figures/topic_last_author_gender_figures/share_by_topic.png` | `17_topics` | same picture |
| `topics/openalex_age_gender_counts.csv` | `17_topics` | identical |
| `topics/openalex_age_gender_stats.csv` | `17_topics` | identical |
| `topics/openalex_last_author_age_gender_counts.csv` | `17_topics` | identical |
| `topics/openalex_last_author_age_gender_stats.csv` | `17_topics` | identical |
| `topics/openalex_topic_comparison.csv` | `17_topics` | identical |
| `topics/openalex_topic_comparison_replicates.csv` | `17_topics` | identical |
| `topics/openalex_topic_counts.csv` | `17_topics` | identical |
| `topics/openalex_topic_gender_counts.csv` | `17_topics` | identical |
| `topics/openalex_topic_gender_stats.csv` | `17_topics` | identical |
| `topics/openalex_topic_last_author_gender_counts.csv` | `17_topics` | identical |
| `topics/openalex_topic_last_author_gender_stats.csv` | `17_topics` | identical |
| `topics/openalex_topic_stats.csv` | `17_topics` | identical |
| `topics/reports/first_author_age_gender_report.md` | `17_topics` | identical |
| `topics/reports/last_author_age_gender_report.md` | `17_topics` | identical |
| `topics/reports/topic_comparison_report.md` | `17_topics` | identical |
| `topics/reports/topic_first_author_gender_report.md` | `17_topics` | identical |
| `topics/reports/topic_last_author_gender_report.md` | `17_topics` | identical |
| `slide/women_become_senior_authors_later.png` | `16_career_trajectories` | identical |
| `slide/elixir_papers_are_highly_cited.png` | `17_topics` | same picture |
| `slide/few_women_lead_elixir_papers.png` | `17_topics` | same picture |
| `slide/papers_led_by_women_are_cited_as_much.png` | `17_topics` | same picture |
