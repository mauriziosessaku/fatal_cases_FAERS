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

**Blinding.** During the review the answer key was not stored in this repository (notebook 02 writes it to
`work/outputs/alternative_explanations/Fig5b_validation_key.xlsx`). The review is now complete, and the key is included
as `validation_key.xlsx`.

## Completed validation

| File | Content |
|---|---|
| `validation_form_completed.xlsx` | the form as completed by the reviewer (300 reports; columns `R_alternative (Y/N/U)`, `R_categories`, `R_comment`). It is the version sent to the reviewer, before two ATC classes were relabelled: *Corticosteroids for local oral treatment* is now *Systemic corticosteroids (A01AC)* and *Other agents for local oral treatment* is *Aspirin (A01AD)*; the reports are the same. |
| `validation_key.xlsx` | output of the rules for the same 300 reports (written by notebook 02, seed 20261118) |

Notebook 03 (Section 11) compares the two and writes the results to `../results/validation/`.

| Reviewer \ rules | Explanation | No explanation | Total |
|---|---:|---:|---:|
| Y (explanation documented) | 269 | 9 | 278 |
| N (no explanation) | 0 | 0 | 0 |
| U (cannot judge) | 16 | 6 | 22 |
| Total | 285 | 15 | 300 |

The rules were compared with one blinded reviewer on the 300 reports. The reviewer judged 278 reports assessable (all with an explanation for the death) and 22 not assessable; on the 278, the rules agreed in 269 (96.8%, 95% CI 94.0–98.3): sensitivity 96.8% and positive predictive value 100% (95% CI 98.6–100). The reviewer judged no report to be without an explanation, so specificity cannot be estimated and Cohen's κ is not informative (0 by construction).

At the level of categories (reports judged Y, categories not mutually exclusive), agreement was highest for underlying
disease (κ = 0.72) and lowest for competing fatal conditions (κ = 0.03), which the reviewer recorded in 88 reports and
the rules in 21 (`../results/validation/validation_category_agreement.csv`). The 9 reports with an explanation missed
by the rules and the 22 reports the reviewer could not judge are listed in `../results/validation/validation_discordant.csv`.
