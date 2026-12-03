# Alternative explanations for death: method

This document summarises `notebooks/02_alternative_explanations.ipynb` (the 30 most frequent class–event
combinations) and `notebooks/03_case_level_alternative_explanations.ipynb` (every fatal case). The rule set is given in
full in `docs/rules/` and in Supplementary Tables S4 and S5 of the paper.

## Population

The 30 most frequent ATC class × clinical event combinations, ranked by number of distinct fatal cases among
co-reported clinical events. The case series is written by notebook 01. The unit of analysis is one fatal ICSR within
one combination: 133,405 case–combination rows, or 84,980 distinct deaths, because a death can belong to several
combinations.

For each case the **complete** structured FAERS record is read again from the raw files: all MedDRA PTs (including
overdose, abuse and other non-clinical terms), indications for each drug, and drugs in any role (PS, SS, C, I). Public
FAERS files have no case narratives.

## Categories

Rules are regular expressions on upper-case MedDRA terms and normalised ingredient names. They are applied according
to eight **event families** (suicide, cardio-respiratory arrest, cancer progression, GI haemorrhage, infection,
multi-organ dysfunction, dyspnoea, non-specific symptoms). The family decides which explanations are relevant: for
example, opioid co-exposure matters for suicide but not for cancer progression, and haemorrhagic shock is part of a GI
bleed rather than a competing cause.

| Code | Category | Main criteria |
|---|---|---|
| `mega` | Highly complex report | ≥20 suspected ingredients, or ≥10 suspected ingredients **and** ≥20 PTs (≈99.5th and 99th percentiles; 0.6% of all cases). Attribution to one class is not attempted. |
| `cat1` | Underlying disease or indication | malignancy, pulmonary hypertension, IPF/ILD, COPD, transplant/HIV, HLH, cirrhosis, end-stage renal disease, peptic ulcer, heart failure, psychiatric disorder (as indication), drug prescribed for the event itself |
| `cat2` | Suicide, overdose or poisoning | overdose, poisoning or toxicity-to-various-agents PTs; suicide PT when it is not the index event; drug taken for self-harm |
| `cat3` | Alcohol, illicit drug or toxin | ethanol, illicit drugs, non-medicinal toxins; substance misuse or dependence |
| `cat4` | Competing fatal condition | another potentially fatal condition that is not on the index event's own pathway |
| `cat5` | Other drug with the same risk | co-suspected or concomitant drug from another pharmacological group with a recognised risk for the event (weakest category) |
| `none_min` | None found, minimal information | index PT only (plus non-clinical terms) and no informative indication |
| `none` | None found | – |

Categories are not mutually exclusive. "At least one alternative or contributing explanation" means any category.
Figures colour each case by the first applicable category in the order `mega > cat1 > cat2 > cat3 > cat4 > cat5`.

## Sensitivity analyses

| Code | Change |
|---|---|
| S1 | Without `cat5` (other drug with the same risk) |
| S2 | `cat5` restricted to co-suspected drugs (concomitant drugs ignored) |
| S3 | Stricter complexity thresholds: ≥30 suspects, or ≥15 suspects and ≥30 PTs |
| S4 | Complexity rule switched off |
| S5 | Minimal-information reports excluded from the denominator |

## Quality control

* Rules are stored as data and hashed (SHA-256). Tests and analysis use the same functions.
* Before the analysis runs, 102 rule controls, 10 drug-lexicon controls and 13 synthetic cases with known expected
  classification must pass.
* The triggering evidence (which PT, indication or drug fired which rule) is stored for every case.
* The analysis is deterministic (fixed seed, alphabetical tie-breaking). Input and output fingerprints are written to
  the run log.
* The notebook can compare its results with a reference summary (`FIG5B_REFERENCE_SUMMARY`).

## Manual validation

A stratified random sample of 300 cases (10 per combination, seed 20261118) is exported without the algorithm's
output (`validation/validation_form.xlsx`). One reviewer with pharmacovigilance expertise assesses each case.
`compute_agreement()` in the notebook reports the agreement between the rules and the reviewer (Cohen's κ) and the
rules' sensitivity, specificity, PPV and NPV against the reviewer, with Wilson 95% CIs. See `validation/README.md`.

## Case level: every fatal case (notebook 03)

Notebook 03 runs the rule definitions of notebook 02 (same code, same SHA-256 fingerprint) on the complete structured
record of all 1,332,500 fatal cases and allocates each death to **one** category:

`mega > cat1 > cat2 > cat3 > cat4 > cat5 > none`

The main measure is the share of deaths with at least one explanation other than another drug (`cat1`–`cat4`).
Because there is no index drug or event at case level, the rules are adapted (`docs/rules/case_level_rules.csv`,
Supplementary Table S5):

* **Competing conditions** are not counted when a drug reported in any role carries a recognised risk of the
  condition: infections (C01, C02) with the immunosuppressive lexicon; haemorrhage (C09, haemorrhagic stroke, subdural
  haematoma) with the bleeding lexicon; ischaemic heart disease, heart failure, ischaemic stroke and pulmonary embolism
  with a cardiovascular-risk list. COVID-19 and injuries always count; C08, C10 and C12 are not used.
* **Other drugs with the same risk** (`cat5`): drugs of ≥2 different pharmacological groups of the lexicon matching the
  reported events (CNS: suicide, self-harm, arrest, respiratory depression; bleeding: any haemorrhage; immunosuppressive:
  infections, COVID-19, multi-organ dysfunction), at least one suspected.
* **Underlying disease** (`cat1`): U01–U12; U13 (psychiatric indication) only with a suicide or self-harm PT; U14–U16
  not used.
* **No explanation documented** is split into reports with no clinical event (all PTs non-clinical or modes of death,
  e.g. *Death*), reports whose event is a recognised risk of a reported drug, and other clinical events.

| Sensitivity analysis | Change |
|---|---|
| Competing conditions | counted regardless of the drugs' risk |
| Complexity | stricter thresholds (≥30, or ≥15 suspects and ≥30 PTs); rule switched off |
| Minimal information | reports with no clinical PT and no informative indication excluded from the denominator |
| Underlying disease | counted only when reported as a PT |
| Malignancy as reaction | malignancy reported only as a reaction term not counted (e.g. litigation reports on ranitidine) |

Result of the validation (300 reports, one blinded reviewer): the reviewer judged 278 reports assessable (all with an explanation for the death) and 22 not assessable; on the 278, the rules agreed in 269 (96.8%, 95% CI 94.0–98.3): sensitivity 96.8% and positive predictive value 100% (95% CI 98.6–100). The reviewer judged no report to be without an explanation, so specificity cannot be estimated and Cohen's κ is not informative (0 by construction). Details in `validation/README.md`.
