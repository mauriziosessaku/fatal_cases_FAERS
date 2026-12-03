# Manual validation of the alternative-explanation rules

`validation_form.xlsx` holds 300 fatal ICSRs (10 per combination, stratified random sample, seed 20261118), each with
its complete structured record: all PTs, indications, and drugs with their role. The algorithm's classification is
**not** included.

1. One reviewer with pharmacovigilance expertise fills the form:
   * `R_alternative (Y/N/U)`: does the report document an explanation for the death other than the drug class →
     event relationship? (Y = yes, N = no, U = cannot judge)
   * `R_categories`: optional, comma-separated: 1 underlying disease or indication, 2 suicide/overdose/poisoning,
     3 alcohol/illicit drug/toxin, 4 competing fatal condition, 5 other drug with the same risk, 6 highly complex
     report
   * `R_comment`: free text
2. Run `compute_agreement(form_r1=<filled form>, key_path=<Fig5b_validation_key.xlsx>)` in
   `notebooks/02_alternative_explanations.ipynb` (Section 11). It reports the agreement between the rules and the
   reviewer (Cohen's κ) and the rules' sensitivity, specificity, PPV and NPV against the reviewer, with Wilson 95% CIs.
   Cases marked U are excluded from these statistics. A second reviewer's form can be added with `form_r2` to obtain
   inter-rater κ as well.

**Blinding.** The answer key is not stored in this repository. Running notebook 02 writes it to the output folder
(`work/outputs/alternative_explanations/Fig5b_validation_key.xlsx`, ignored by git), so the reviewer should not run the
notebook or open that file before finishing.

## Result

The form was completed by one blinded reviewer. The reviewer agreed with the rules on all 300 reports (285 with an
explanation, 15 without): agreement 100%, Cohen's κ = 1.00; sensitivity 100% (95% CI 98.7–100), specificity 100%
(95% CI 79.6–100), positive predictive value 100% (95% CI 98.7–100). Notebook 03 writes these statistics to
`validation_summary.json`.
