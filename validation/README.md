# Manual validation of the alternative-explanation rules

`validation_form.xlsx` holds 300 fatal ICSRs (10 per combination, stratified random sample, seed 20261118), each with
its complete structured record: all PTs, indications, and drugs with their role. The algorithm's classification is
**not** included.

1. Each of two reviewers fills a separate copy:
   * `R_alternative (Y/N/U)`: does the report document an explanation for the death other than the drug class →
     event relationship? (Y = yes, N = no, U = cannot judge)
   * `R_categories`: optional, comma-separated: 1 underlying disease or indication, 2 suicide/overdose/poisoning,
     3 alcohol/illicit drug/toxin, 4 competing fatal condition, 5 other drug with the same risk, 6 highly complex
     report
   * `R_comment`: free text
2. Disagreements are adjudicated. Record the final judgement in a new column, e.g. `R_final`.
3. Run `compute_agreement()` in `notebooks/02_alternative_explanations.ipynb` (Section 11) with the filled forms and
   `Fig5b_validation_key.xlsx`.

**Blinding.** The answer key is not stored in this repository. Running notebook 02 writes it to the output folder
(`work/outputs/alternative_explanations/Fig5b_validation_key.xlsx`, ignored by git), so reviewers should not run the
notebook or open that file before they finish.
