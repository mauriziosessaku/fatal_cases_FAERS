# Fatal outcomes in FAERS, 2015–2026

Analysis code for the study **"Alternative explanations for death in 1.3 million fatal reports to the FDA Adverse Event Reporting System, 2015–2026"** by Maria Antonietta Barbieri, Francesco Paolo Speca, Angela Boccia,
Vera Battini and Maurizio Sessa (Drug Safety Group, Department of Drug Design and Pharmacology, University of
Copenhagen).

The study assesses every Individual Case Safety Report (ICSR) with death recorded as an outcome in the FDA Adverse
Event Reporting System (FAERS) from Q1 2015 to Q1 2026 (1,332,500 cases after deduplication) and measures how often the
report itself documents an explanation for the death other than the suspected drug. Each death is allocated to one of
seven categories: underlying disease; suicide, overdose or poisoning; alcohol, illicit drug or toxin; competing fatal
condition; other drugs with the same risk only; highly complex report; or none documented.

| Result (all 1,332,500 fatal cases) | n | % |
|---|---:|---:|
| At least one explanation other than another drug | 796,709 | 59.8 |
| Underlying disease (mostly cancer) | 561,924 | 42.2 |
| Suicide, overdose or poisoning | 132,039 | 9.9 |
| Competing fatal condition | 71,148 | 5.3 |
| Alcohol, illicit drug or toxin | 31,598 | 2.4 |
| Other drugs with the same risk only | 20,729 | 1.6 |
| Highly complex report | 8,008 | 0.6 |
| None documented: no clinical event reported (mostly only the PT *Death*) | 341,904 | 25.7 |
| None documented: event that is a recognised risk of a reported drug | 33,792 | 2.5 |
| None documented: other clinical event | 131,358 | 9.9 |

<p align="center"><img src="docs/img/figure3_case_level.jpg" width="760" alt="Figure 3: alternative explanations for death in all 1,332,500 fatal reports"></p>

For the 30 most frequent ATC class × event combinations (84,980 distinct deaths), notebook 02 gives the explanations in
more detail (Figures 4–6, e.g. [combinations 1–10](docs/img/figure4.jpg); compact summary in
[Supplementary Figure S7](docs/img/figureS7.jpg)). The rules were validated on 300 reports against a blinded reviewer: of the
278 reports the reviewer could judge, the rules agreed in 269 (96.8%; PPV 100%), see `validation/README.md`.

> **What this analysis is not:** it is not a disproportionality analysis or a causality assessment. A documented
> alternative explanation means that another cause is recorded in the report, not that the drug did not contribute;
> the absence of one does not mean that the drug caused the death. Public FAERS files contain no case narratives, so
> only structured fields are used.

## Repository structure

```
├── notebooks/
│   ├── 01_descriptive_analysis.ipynb       deduplication, ATC mapping, Table 1, Figures 1–2, Suppl. Figures S1–S6, S8–S10
│   ├── 02_alternative_explanations.ipynb   rule engine, 30 class–event combinations: Figures 4–6, Suppl. Figure S7,
│   │                                       Suppl. Tables S4 and S7, Data S1
│   └── 03_case_level_alternative_explanations.ipynb   every fatal case: Figure 3, Suppl. Tables S5–S6, validation statistics
├── scripts/                                notebooks 02 and 03 as plain Python scripts (jupytext percent format)
├── data/
│   ├── README.md                           expected input files and how they were extracted
│   ├── atc/atc_mapping_AI_choice.csv       ATC level-4 classes of the 300 most frequent suspected ingredients (RxClass)
│   └── lookups/drugname_to_ai.csv          brand / free-text drug names resolved to an active ingredient (RxNorm)
├── config/atc_class_labels.csv             descriptive labels of ATC classes whose name does not fit their drugs
├── results/
│   ├── README.md                           which file is which figure or table of the paper
│   ├── descriptive/                        published outputs of notebook 01 (figures as 600-dpi JPG, tables as CSV)
│   ├── alternative_explanations/           published outputs of notebook 02
│   ├── case_level/                         published outputs of notebook 03
│   └── validation/                         validation of the rules against the reviewer (notebook 03, Section 11)
├── docs/
│   ├── methods_alternative_explanations.md rule engine, categories, sensitivity analyses, validation
│   ├── rules/                              rule set, drug lexicons, event families and unit tests as CSV
│   └── changelog.md
└── validation/                             blinded form for the manual validation of 300 cases
```

## Workflow

| Step | Where | Input → output |
|---|---|---|
| 0 | external extraction (not in this repository) | FAERS quarterly ASCII files Q1 2015 – Q1 2026 → reports with outcome = death, `data/faers_fatal/*_fatal.parquet` (see `data/README.md`) |
| 1 | `01_descriptive_analysis.ipynb`, Parts 1–2 | deduplication by CASEID, active-ingredient normalisation, ATC level-4 classes → checkpoints in `work/checkpoints/` |
| 2 | `01_descriptive_analysis.ipynb`, Parts 3–7 | Table 1, figures, heatmaps, case series of the 30 combinations → `work/outputs/descriptive/` |
| 3 | `02_alternative_explanations.ipynb` | case series + complete FAERS records → alternative explanations in the 30 combinations, Figures 4–6, Suppl. Figure S7 → `work/outputs/alternative_explanations/` |
| 4 | `03_case_level_alternative_explanations.ipynb` | checkpoints of step 1 + rule set of notebook 02 → category of every fatal case, Figure 3, Suppl. Tables S5–S6 → `work/outputs/case_level/` |

New runs write to `work/` (ignored by git), so the published outputs in `results/` are never overwritten.

## Getting started

```bash
git clone https://github.com/mauriziosessaku/fatal_cases_FAERS.git
cd fatal_cases_FAERS
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# place demo_fatal, drug_fatal, reac_fatal, outc_fatal and indi_fatal .parquet files in data/faers_fatal/
cd notebooks
jupyter lab        # run 01_descriptive_analysis.ipynb, then 02_alternative_explanations.ipynb and 03_case_level_alternative_explanations.ipynb
```

* **Paths.** Defaults are relative to the repository. They can be changed in the first code cell of each notebook or
  through environment variables: `FAERS_FATAL_DIR`, `CKPT_DIR`, `OUT_DIR` (notebook 01) and `FIG5B_PAIRS_SOURCE`,
  `FIG5B_RAW_SOURCE`, `FIG5B_OUT_DIR` (notebook 02), `CKPT_DIR`, `OUT_DIR`, `VALIDATION_FORM`, `VALIDATION_KEY` (notebook 03).
* **Google Colab.** Both notebooks run on Colab. Upload the repository (or clone it) and the input files to Google
  Drive and set the paths in the first cell; the notebooks mount Drive automatically.
* **Memory.** Notebook 01 needs about 12 GB of RAM for Parts 1–2 (run once; every heavy step writes a parquet
  checkpoint). After that, start each session from Part 3. Notebook 02 needs less than 4 GB and runs in about 5 minutes;
  notebook 03 needs about 5 GB and runs in under a minute.
* **Internet.** Not needed by default. The ATC classes and drug-name lookups used in the paper are in `data/`; set
  `CFG.ATC_FROM_API = True` in notebook 01 to query RxNav/RxClass again (results may change as RxNorm is updated).

## Main methodological choices

* **Fatal case:** FAERS report with outcome code `DE` (death). One version per CASEID is kept: the latest FDA receipt
  date, then the highest PRIMARYID. No further (cross-CASEID) deduplication is applied.
* **Suspected drugs:** primary and secondary suspects (`PS`, `SS`). Active ingredients come from `PROD_AI`, with salts
  collapsed; when `PROD_AI` is empty, the 300 most frequent names are resolved with RxNorm.
* **ATC classes:** level 4 (chemical subgroup) from RxClass for the 300 most frequent suspected ingredients. "In
  combination" classes are dropped for single ingredients, and the first remaining code in alphabetical order is
  taken. Twenty-five classes whose ATC name does not describe the drugs assigned to them are shown with a descriptive
  label and their code, e.g. *Systemic corticosteroids (A01AC)* (`config/atc_class_labels.csv`, Supplementary
  Table S2).
* **Exposure circumstances:** seven categories defined by co-reported MedDRA PTs. Each case gets the first applicable
  category in a fixed order (Supplementary Table S3).
* **Alternative explanations:** six categories found by pre-specified rules on structured fields only: underlying
  disease or indication; suicide, overdose or poisoning; alcohol, illicit drug or toxin; competing fatal condition;
  another drug with the same risk; and highly complex report. For all fatal cases (notebook 03) each death is allocated
  to one category by a fixed hierarchy, and a competing condition is not counted when a reported drug carries the same
  recognised risk (Suppl. Table S5); six sensitivity analyses. For the 30 combinations (notebook 02) the rules refer to
  the class and the event; five sensitivity analyses. See `docs/methods_alternative_explanations.md`.
* **Figures:** compressed JPG at 600 dpi.

## Reproducibility

* Notebook 02 runs 102 rule tests, 10 drug-lexicon tests and 13 synthetic cases before the analysis. It stops if any
  of them fails.
* Running notebook 01 and then notebook 02 from this repository reproduces all 120 published values of the
  alternative-explanation analysis (tolerance 0.01 percentage points). The 300-case validation sample is also
  identical (seed 20261118).
* Notebook 03 executes the rule definitions of `scripts/02_alternative_explanations.py` and checks their SHA-256
  fingerprint, so both analyses use one rule set; its outputs equal the published files in `results/case_level/`.
* `results/alternative_explanations/tables/Fig5b_run_log.json` records the rule-set hash, parameters, software versions
  and SHA-256 fingerprints of the inputs and outputs of the run that produced `results/alternative_explanations/`.
* The published analysis used Python 3.13 on Google Colab with pandas 2.2.3, NumPy 2.4.6, SciPy 1.16.3, Matplotlib
  3.10.0, Seaborn 0.13.2 and PyArrow 23.0.1.

## Data

FAERS data are public and published by the U.S. Food and Drug Administration
([FAERS Quarterly Data Extract Files](https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html)). The extracted
fatal-report files (~180 MB) are not stored in this repository; see `data/README.md` for their structure. Results are
case counts and percentages derived from these public data.

## Citation

If you use this code, please cite the paper (reference to be added on publication) and this repository
(`CITATION.cff`).

## License

Code: MIT License (`LICENSE`). FAERS data are provided by the FDA; FDA does not endorse this analysis.

## Contact

Maurizio Sessa, Department of Drug Design and Pharmacology, University of Copenhagen, Jagtvej 160, 2100 Copenhagen,
Denmark.
