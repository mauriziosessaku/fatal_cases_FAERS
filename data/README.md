# Input data

## 1. Fatal-report files (not included)

Notebook 01 starts from five parquet files with every FAERS report whose outcome includes death (`OUTC_COD = 'DE'`).
They were extracted from the FAERS quarterly ASCII files Q1 2015 – Q1 2026 by a separate pipeline. All versions of each
case are kept at this stage; deduplication by CASEID is done in notebook 01. Put the files in `data/faers_fatal/`
(ignored by git), or set `FAERS_FATAL_DIR` / `FIG5B_RAW_SOURCE` to their folder or to a `.zip`.

| File | Columns (all read as text) | Rows in the published extraction |
|---|---|---:|
| `demo_fatal.parquet` | PRIMARYID, CASEID, EVENT_DT, FDA_DT, AGE, AGE_COD, AGE_GRP, SEX, OCCP_COD, REPORTER_COUNTRY | 1,488,662 |
| `drug_fatal.parquet` | PRIMARYID, CASEID, DRUG_SEQ, ROLE_COD, DRUGNAME, PROD_AI, DECHAL, DOSE_AMT, DOSE_UNIT | 9,068,965 |
| `reac_fatal.parquet` | PRIMARYID, CASEID, PT | 4,631,635 |
| `outc_fatal.parquet` | PRIMARYID, CASEID, OUTC_COD | 2,568,195 |
| `indi_fatal.parquet` | PRIMARYID, CASEID, INDI_DRUG_SEQ, INDI_PT | 5,988,238 |

The columns are those of the FAERS DEMO, DRUG, REAC, OUTC and INDI tables
([FAERS Quarterly Data Extract Files](https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html)). The demo file
covers 1,332,500 distinct CASEIDs. After deduplication, notebook 01 must report 1,332,500 cases. If it does not, the
extraction differs from the published one. The SHA-256 of the `reac`, `drug` and `indi` files used are in
`results/alternative_explanations/tables/Fig5b_run_log.json`.

To build the files from the FDA quarterly ASCII zips:
1. Read each quarter's DEMO, DRUG, REAC, OUTC and INDI files (`$`-delimited; column names are upper case from 2014 on).
2. Keep the PRIMARYIDs with `OUTC_COD == 'DE'` in OUTC.
3. Keep the rows of all five tables for these PRIMARYIDs, with the columns listed above.
4. Concatenate the quarters and write one parquet file per table.

## 2. Published lookups (included)

| File | Content |
|---|---|
| `atc/atc_mapping_AI_choice.csv` | For the 300 most frequent suspected active ingredients: chosen ATC level-4 code (`ATC_CODE`) and ATC name (`ATC_CLASS`), number of level-4 classes returned by RxClass (`N_LEVEL4`), all of them (`ALL_LEVEL4`), and whether the "no combination class for single ingredients" rule changed the choice (`CHANGED_BY_COMBINATION_RULE`). |
| `lookups/drugname_to_ai.csv` | The 300 most frequent suspected-drug names without `PROD_AI`, resolved to an active ingredient with RxNorm (`AI` is empty when no ingredient was found). |

Both files are copied to the checkpoint folder by the setup cell of notebook 01, so the analysis reproduces the paper
without internet access. The descriptive labels shown for 25 ATC classes are in `../config/atc_class_labels.csv`.
