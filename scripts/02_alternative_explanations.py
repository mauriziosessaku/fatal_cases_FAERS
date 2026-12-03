# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 02. Alternative explanations for death in the 30 most frequent drug class–event combinations (FAERS)
#
# **Companion notebook to:** *Alternative explanations for death in 1.3 million fatal reports to the FDA Adverse Event Reporting System, 2015–2026*
# (Figures 4–6, Supplementary Figure S7, Supplementary Tables S4 and S7, Supplementary Data S1).
# The assessment of every fatal case (Figure 3) is in notebook 03, which reuses the rule set defined here.
#
# For each fatal individual case safety report (ICSR) behind the 30 most frequent ATC class × MedDRA PT combinations
# (the 30 × 30 matrix of Supplementary Figure S3; case series written by notebook 01), this notebook checks whether the report itself documents an explanation for the death **other than the
# drug class → event relationship**, quantifies it per combination, and draws the three icon-array figures (Figures 4–6) and a compact summary (Supplementary Figure S7).
#
# ### How to run
# **Locally:** run notebook 01 first, then `Run all` here from the `notebooks/` folder (default paths point to the
# repository folders). **Google Colab:**
# 1. `Runtime ▸ Run all`. Allow access to Google Drive when asked.
# 2. In **Section 2** set where the inputs are (a Drive folder **or** a `.zip`) and where outputs should be written.
# 3. Runtime ≈ 5 min on a standard CPU runtime; peak RAM < 4 GB. The notebook stops with a clear message if an input
#    is missing or if any test fails.
#
# ### Inputs
# | Input | Accepted formats |
# |---|---|
# | The case series of the 30 combinations (`PAIRS_SOURCE`) | **(recommended)** `Fig5_30x30_top30_pairs_cases.csv`, written by the case-series cell of the main notebook (`Fig5_30x30_top30_pairs.csv` is read from the same folder); **or** `Fig5_30x30_top30_pairs_cases.xlsx` (sheet `Summary` + one sheet per pair); **or** a folder / `.zip` with the 30 per-pair files `01_<class>__<event>.xlsx` … `30_…` (sheets `Pair` and `Cases`) |
# | Raw FAERS fatal reports (`RAW_SOURCE`) | folder `data/faers_fatal` (or a zip) with `reac_fatal.parquet`, `drug_fatal.parquet`, `indi_fatal.parquet` |
#
# ### Where the data come from (full chain)
# This notebook is the last step of the analysis. The fatal reports are extracted from FAERS by a separate pipeline;
# steps 2–4 are in `notebooks/01_descriptive_analysis.ipynb`, which must be run first.
#
# | Step | Where | What it does | Output used next |
# |---|---|---|---|
# | 1 | separate extraction pipeline (outside these notebooks) | FAERS quarterly files 2015 – Q1 2026, reports with outcome = death (`OUTC_COD = DE`; verified: 100% of reports) | `data/faers_fatal/*_fatal.parquet` |
# | 2 | notebook 01, Part 1 | one version per CASEID (latest), age in years, filtering of DRUG / REAC / INDI / OUTC to the deduplicated reports, active-ingredient normalisation | `work/checkpoints/*_dedup.parquet`, `drug_ai.parquet` |
# | 3 | notebook 01, Part 2 | resolution of DRUGNAME without PROD_AI, ATC level-4 mapping per ingredient (suspect drugs, PS/SS), case–class–event pairs, death setting | `atc_mapping_AI_level4.csv`, `pid_atc.parquet`, `ev_paper.parquet` |
# | 4 | notebook 01, Part 5 – case series | class × event heatmap of distinct fatal cases (clinical PTs only); the 30 pairs with most cases; one row per case and pair with demographics, suspect drugs, events, indications | `Fig5_30x30_top30_pairs.csv`, `Fig5_30x30_top30_pairs_cases.csv` |
# | 5 | **this notebook** | re-reads the *complete* FAERS record of each of those cases from the raw parquet (all PTs incl. overdose/abuse terms, drugs in any role, indications per drug), applies the rules, produces Figures 4–6, Supplementary Figure S7 and the tables | Section 13 outputs |
#
# The raw parquet files of step 1 are read again in step 5 because the case files of step 4 keep only clinical PTs
# and suspect drugs, whereas many alternative explanations sit in the excluded PTs and in concomitant drugs.
# Cases are matched by `PRIMARYID`, so exactly the deduplicated reports of the case series are assessed.
#
# ### Outputs (written to `OUT_DIR`)
# | File | Content |
# |---|---|
# | `Fig5b_alternative_causes_pairs01-10/11-20/21-30.jpg/.png/.pdf` | Figures 4–6 (600 dpi JPG and PNG + vector PDF) |
# | `Fig5b_main_dotplot.jpg/.png/.pdf` | Supplementary Figure S7 (compact summary) |
# | `Fig5b_S1_shared_deaths_heatmap.png/.pdf` | Supplementary: deaths counted in more than one pair |
# | `Fig5b_alternative_causes_reproducible.xlsx` | README, rules, drug lexicons, event families, tests, results, sensitivity analyses, supplementary checks, every case with its evidence |
# | `Fig5b_TableS_manuscript.csv` | Manuscript-ready summary table |
# | `Fig5b_alternative_causes_summary.csv`, `Fig5b_alternative_causes_cases_evidence.csv.gz` | Machine-readable results |
# | `Fig5b_validation_form.xlsx`, `Fig5b_validation_key.xlsx` | Blinded validation sample and its answer key |
# | `Fig5b_run_log.json` | Rule-set hash, parameters, software versions, input/output fingerprints |
#
# ### Method in brief
# * **Unit of analysis:** one fatal ICSR within one class–event pair (133,405 case–pair rows; 84,980 distinct deaths).
# * **Data used:** only structured ICSR fields – all MedDRA PTs (including non-clinical ones such as overdose or drug
#   abuse), indications per drug, drugs in any role (PS, SS, C, I), number of suspect ingredients and PTs. No free text.
# * **Rules:** pre-specified regular expressions on MedDRA terms and normalised ingredient names (Section 3), applied
#   according to 8 *event families* (suicide, cardio-respiratory arrest, cancer progression, GI haemorrhage, infection,
#   multi-organ dysfunction, dyspnoea, non-specific symptoms): a family defines which explanations are relevant
#   (e.g. opioid co-exposure matters for suicide, not for cancer progression; haemorrhagic shock is part of a GI bleed,
#   not a competing cause).
#
# | Code | Category | Main criteria |
# |---|---|---|
# | `mega` | Highly complex report | ≥ 20 suspect ingredients, or ≥ 10 suspects **and** ≥ 20 PTs (attribution to one class impossible; clinical rules not applied) |
# | `cat1` | Underlying disease / confounding by indication | malignancy, pulmonary hypertension, IPF/ILD, COPD, transplant/HIV, HLH, cirrhosis, ESRD, peptic ulcer, heart failure, psychiatric disorder (indication), drug of interest prescribed for the event itself |
# | `cat2` | Suicide, overdose or poisoning | overdose / poisoning / toxicity-to-various-agents PTs, suicide PT (when not the index event), drug taken to self-harm (indication) |
# | `cat3` | Alcohol, illicit drug or toxin | ethanol, illicit drugs, non-medicinal toxins (drug field), substance misuse / dependence (PT or indication) |
# | `cat4` | Competing fatal condition | another potentially fatal condition co-reported that is not on the index event's own pathway |
# | `cat5` | Other drug with the same risk | co-suspect or concomitant drug from another ATC-like group with a recognised risk for the event (weakest category – see sensitivity analysis S1) |
# | `none_min` | None found – minimal information | index PT only (plus non-clinical terms) and no informative indication |
# | `none` | None found | – |
#
# Icons are coloured by the first applicable category in the hierarchy `mega > cat1 > cat2 > cat3 > cat4 > cat5`;
# bars report every category present (not mutually exclusive). "With at least one alternative or contributing explanation" = any category.
#
# ### Reproducibility
# Rules are data (versioned and SHA-256 hashed) · pure functions shared by tests and analysis · 102 rule controls and
# 13 synthetic cases must pass before the analysis runs · the triggering evidence is stored for every case ·
# deterministic (fixed seed, alphabetical tie-breaking) · input and output fingerprints in the run log ·
# built-in check against the published results (Section 14) · blinded validation sample with agreement statistics.
#
# ### Notebook map
# 1 Setup · 2 Configuration · 3 Rule set · 4 Engine · 5 Tests · 6 Data · 7 Assessment · 8 Results per pair ·
# 9 Sensitivity analyses · 10 Supplementary checks · 11 Validation sample · 12 Figures · 13 Export ·
# 14 Check against published results · 15 Download

# %% [markdown]
# ## 1. Setup

# %%
import sys, subprocess
try:
    import google.colab  # noqa: F401
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

if IN_COLAB:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'openpyxl', 'pyarrow'], check=False)
    from google.colab import drive
    drive.mount('/content/drive')
else:
    print('Not running in Colab: Google Drive is not mounted; set the input paths in Section 2.')

# %%
import os, re, json, glob, hashlib, platform, datetime, textwrap, zipfile, tempfile, shutil
from functools import lru_cache
from collections import Counter, defaultdict
import numpy as np
import pandas as pd
import pyarrow
import pyarrow.parquet as pq

print(f'Python {platform.python_version()} | pandas {pd.__version__} | numpy {np.__version__} | pyarrow {pyarrow.__version__}')

# %% [markdown]
# ## 2. Configuration
# `PAIRS_SOURCE`: the case-series file written by the main notebook
# (`Fig5_30x30_top30_pairs_cases.csv` or `.xlsx`), or a folder / `.zip` with the 30 per-pair Excel files.
# `RAW_SOURCE`: the folder of raw fatal-report parquet files, or its `.zip` (zips are extracted once to local disk).
# Edit the form and re-run this cell.

# %%
#@markdown **Inputs** (folder or .zip)
PAIRS_SOURCE = 'work/outputs/descriptive/Fig5_30x30_top30_pairs_cases.csv'  #@param {type:"string"}
RAW_SOURCE = 'data/faers_fatal'  #@param {type:"string"}
#@markdown **Output folder**
OUT_DIR = 'work/outputs/alternative_explanations'  #@param {type:"string"}
#@markdown Optional: summary CSV of an earlier run to compare with (leave empty to skip)
REFERENCE_SUMMARY = ''  #@param {type:"string"}
#@markdown **Parameters** (defaults = published analysis)
MEGA_ALONE_SUSPECTS = 20  #@param {type:"integer"}
MEGA_MIN_SUSPECTS = 10  #@param {type:"integer"}
MEGA_MIN_PTS = 20  #@param {type:"integer"}
VALIDATION_N_PER_PAIR = 10  #@param {type:"integer"}
VALIDATION_SEED = 20261118  #@param {type:"integer"}
DOWNLOAD_ZIP_AT_END = True  #@param {type:"boolean"}

# environment variables (if set) override the form - used for non-interactive runs
PAIRS_SOURCE = os.environ.get('FIG5B_PAIRS_SOURCE', PAIRS_SOURCE)
RAW_SOURCE = os.environ.get('FIG5B_RAW_SOURCE', RAW_SOURCE)
OUT_DIR = os.environ.get('FIG5B_OUT_DIR', OUT_DIR)
REFERENCE_SUMMARY = os.environ.get('FIG5B_REFERENCE_SUMMARY', REFERENCE_SUMMARY)
# relative paths are resolved from the repository root (the parent folder when run from notebooks/)
REPO_DIR = os.environ.get('REPO_DIR', os.path.dirname(os.getcwd()) if os.path.basename(os.getcwd()) == 'notebooks'
                          else os.getcwd())
PAIRS_SOURCE, RAW_SOURCE, OUT_DIR = [p if (not p or os.path.isabs(p)) else os.path.join(REPO_DIR, p)
                                     for p in (PAIRS_SOURCE, RAW_SOURCE, OUT_DIR)]
EXTRACT_DIR = os.environ.get('FIG5B_EXTRACT_DIR',
                             '/content/fig5b_inputs' if IN_COLAB else os.path.join(tempfile.gettempdir(), 'fig5b_inputs'))

RULESET_VERSION = '1.0'
PARAMS = {'mega_alone_suspects': MEGA_ALONE_SUSPECTS, 'mega_min_suspects': MEGA_MIN_SUSPECTS,
          'mega_min_pts': MEGA_MIN_PTS, 'validation_n_per_pair': VALIDATION_N_PER_PAIR,
          'validation_seed': VALIDATION_SEED}
DEFAULT_PARAMS = {'mega_alone_suspects': 20, 'mega_min_suspects': 10, 'mega_min_pts': 20,
                  'validation_n_per_pair': 10, 'validation_seed': 20261118}


def resolve_source(src, name, pattern):
    """Files matching `pattern` inside a folder or a .zip (extracted once to EXTRACT_DIR/name)."""
    if not src or not os.path.exists(src):
        raise FileNotFoundError(f'{name}: "{src}" does not exist - set it in the form above (folder or .zip).')
    if src.lower().endswith('.zip'):
        dest = os.path.join(EXTRACT_DIR, name)
        if not glob.glob(os.path.join(dest, '**', pattern), recursive=True):
            os.makedirs(dest, exist_ok=True)
            with zipfile.ZipFile(src) as z:
                z.extractall(dest)
        src = dest
    hits = sorted(glob.glob(os.path.join(src, '**', pattern), recursive=True))
    if not hits:
        raise FileNotFoundError(f'{name}: no file matching {pattern} in {src}')
    return hits


def resolve_pairs_source(src):
    """Detect the format of the case series: long CSV, multi-sheet workbook, or 30 per-pair files."""
    if not src or not os.path.exists(src):
        raise FileNotFoundError(f'PAIRS_SOURCE: "{src}" does not exist - point it to Fig5_30x30_top30_pairs_cases.csv '
                                '(written by the main notebook) or to the per-pair files.')
    low = src.lower()
    if low.endswith('.csv'):
        summary_csv = os.path.join(os.path.dirname(src), 'Fig5_30x30_top30_pairs.csv')
        return 'long_csv', [src] + ([summary_csv] if os.path.exists(summary_csv) else [])
    if low.endswith('.xlsx'):
        return 'workbook', [src]
    files = [f for f in resolve_source(src, 'pairs', '*.xlsx') if re.match(r'^\d{2}_.+__.+\.xlsx$', os.path.basename(f))]
    return 'per_pair_files', files


PAIRS_MODE, PAIR_FILES = resolve_pairs_source(PAIRS_SOURCE)
raw_hits = resolve_source(RAW_SOURCE, 'raw', '*_fatal.parquet')
RAW_FILES = {}
for t in ('reac', 'drug', 'indi'):
    m = [f for f in raw_hits if os.path.basename(f) == f'{t}_fatal.parquet']
    if not m:
        raise FileNotFoundError(f'{t}_fatal.parquet not found under {RAW_SOURCE}')
    RAW_FILES[t] = m[0]
os.makedirs(OUT_DIR, exist_ok=True)
RUN_STARTED = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
print(f'Run started {RUN_STARTED}')
print(f'Case series: {PAIRS_MODE} ({", ".join(os.path.basename(f) for f in PAIR_FILES[:2])}'
      f'{" …" if len(PAIR_FILES) > 2 else ""}, {len(PAIR_FILES)} file(s))')
print(f'Raw parquet: {", ".join(os.path.basename(v) for v in RAW_FILES.values())}')
print('Outputs ->', OUT_DIR)

# %% [markdown]
# ## 3. Rule set
# Each rule: `id`, `category`, `field` (`PT`, `INDI`, `PT|INDI`, `DRUG`, `INDI_OF_CLASS_DRUG`), `include` and `exclude`
# regular expressions (matched on upper-case MedDRA terms or normalised ingredient names), `label` and `rationale`.

# %%
def rule(id_, category, field, include, exclude=None, label=None, rationale=''):
    return {'id': id_, 'category': category, 'field': field, 'include': include, 'exclude': exclude,
            'label': label or id_, 'rationale': rationale}

RULES = [
    # ---------------- helper rules (no category) ----------------
    rule('X01_UNINFORMATIVE_INDICATION', 'helper', 'INDI',
         r'UNKNOWN INDICATION|^UNKNOWN|OFF LABEL|PRODUCT USE|ILL-DEFINED|^NAN$|^NONE$',
         label='Uninformative indication', rationale='Indication values that carry no clinical information'),
    rule('X02_NONCLINICAL_PT', 'helper', 'PT',
         r'^(DEATH|SUDDEN DEATH|SUDDEN CARDIAC DEATH|BRAIN DEATH|CARDIAC ARREST|CARDIO-RESPIRATORY ARREST|'
         r'RESPIRATORY ARREST|UNRESPONSIVE TO STIMULI|LOSS OF CONSCIOUSNESS|NO ADVERSE EVENT|UNEVALUABLE EVENT|'
         r'ADVERSE EVENT|ADVERSE DRUG REACTION|ADVERSE REACTION|ILL-DEFINED DISORDER|HOSPITALISATION|'
         r'GENERAL PHYSICAL HEALTH DETERIORATION|CONDITION AGGRAVATED|DRUG INEFFECTIVE|DRUG INTERACTION)$'
         r'|PRODUCT|OFF LABEL|EXPOSURE|DOSE|ADMINISTRATION|MEDICATION ERROR|THERAPY|TREATMENT|LABEL',
         label='Non-clinical / mode-of-death PT', rationale='Used only to define "minimal information"'),

    # ---------------- cat1: underlying disease / confounding by indication ----------------
    rule('U01_MALIGNANCY', 'cat1', 'PT|INDI',
         r'MALIGNAN|CANCER|CARCINOMA|LYMPHOMA|LEUKAEMIA|MYELOMA|MELANOMA|SARCOMA|METASTA|GLIOBLASTOMA|GLIOMA|'
         r'MESOTHELIOMA|NEUROBLASTOMA|MEDULLOBLASTOMA|HEPATOBLASTOMA|MYELODYSPLASTIC|MYELOPROLIFERATIVE|'
         r'MYELOFIBROSIS|WALDENSTROM|MACROGLOBULINAEMIA|NEOPLASM PROGRESSION|TUMOUR LYSIS|LYMPHOPROLIFERATIVE|'
         r'HODGKIN|PLASMACYTOMA|MYCOSIS FUNGOIDES|SEZARY|CHEMOTHERAPY|NEUROENDOCRINE TUMOUR|'
         r'GASTROINTESTINAL STROMAL TUMOUR|GERM CELL|SEMINOMA|THYMOMA',
         r'BENIGN|IN SITU|BASAL CELL|SQUAMOUS CELL CARCINOMA OF SKIN|SKIN CANCER|NEUROLEPTIC MALIGNANT|'
         r'MALIGNANT HYPERTENSION|MALIGNANT HYPERTHERMIA|SCREENING|FAMILY HISTORY|FEAR OF',
         'Malignancy', 'Active cancer can by itself explain death'),
    rule('U02_HAEM_MALIGNANCY', 'cat1', 'PT|INDI',
         r'LYMPHOMA|LEUKAEMIA|MYELOMA|MYELODYSPLASTIC|MYELOPROLIFERATIVE|MYELOFIBROSIS|WALDENSTROM|'
         r'MACROGLOBULINAEMIA|LYMPHOPROLIFERATIVE|HODGKIN|PLASMACYTOMA|MYCOSIS FUNGOIDES|SEZARY',
         None, 'Haematological malignancy', 'Sub-classifies U01 matches (haematological vs solid/unspecified)'),
    rule('U03_TRANSPLANT_HIV', 'cat1', 'PT|INDI',
         r'TRANSPLANT|GRAFT VERSUS HOST|CONDITIONING REGIMEN|ENGRAFTMENT|\bHIV\b|ACQUIRED IMMUNODEFICIENCY|'
         r'IMMUNODEFICIENCY COMMON VARIABLE|PRIMARY IMMUNODEFICIENCY|SECONDARY IMMUNODEFICIENCY',
         r'VASCULAR GRAFT|CORNEAL|HAIR TRANSPLANT|HIV TEST NEGATIVE|PRE-EXPOSURE',
         'Transplant / HIV', 'Immunocompromise independent of the drug class'),
    rule('U04_HLH', 'cat1', 'PT|INDI', r'HAEMOPHAGOCYTIC|HISTIOCYTOSIS HAEMATOPHAGIC', None, 'HLH',
         'Haemophagocytic lymphohistiocytosis is itself frequently fatal'),
    rule('U05_PULMONARY_HYPERTENSION', 'cat1', 'PT|INDI',
         r'PULMONARY ARTERIAL HYPERTENSION|PULMONARY HYPERTENSION|PORTOPULMONARY HYPERTENSION|EISENMENGER',
         None, 'Pulmonary (arterial) hypertension', 'Dyspnoea and death are the natural course of PAH'),
    rule('U06_ILD_INDICATION', 'cat1', 'INDI',
         r'PULMONARY FIBROSIS|INTERSTITIAL LUNG DISEASE|IDIOPATHIC INTERSTITIAL PNEUMONIA|CYSTIC FIBROSIS',
         None, 'IPF / interstitial lung disease', 'Pre-existing ILD (indication); PT ILD not used (can be drug-induced)'),
    rule('U07_ILD_PT', 'cat1', 'PT',
         r'^IDIOPATHIC PULMONARY FIBROSIS$|^CYSTIC FIBROSIS$|^COMBINED PULMONARY FIBROSIS AND EMPHYSEMA$',
         None, 'IPF / interstitial lung disease', 'Idiopathic / congenital lung fibrosis as PT'),
    rule('U08_COPD', 'cat1', 'PT|INDI', r'CHRONIC OBSTRUCTIVE PULMONARY DISEASE|^EMPHYSEMA$', None, 'COPD',
         'Chronic respiratory disease'),
    rule('U09_LIVER_CIRRHOSIS', 'cat1', 'PT|INDI',
         r'CIRRHOSIS|VARICES|PORTAL HYPERTENSION|ALCOHOLIC LIVER|END STAGE LIVER|HEPATITIS ALCOHOLIC',
         None, 'Liver cirrhosis / varices', 'End-stage liver disease'),
    rule('U10_ESRD', 'cat1', 'PT|INDI', r'END STAGE RENAL DISEASE|DIALYSIS|CHRONIC KIDNEY DISEASE STAGE 5',
         None, 'End-stage renal disease', 'End-stage renal disease'),
    rule('U11_PEPTIC_ULCER_INDICATION', 'cat1', 'INDI', r'(GASTRIC|DUODENAL|PEPTIC|GASTRODUODENAL) ULCER',
         r'PROPHYLAXIS|PREVENTION', 'Peptic ulcer disease', 'Pre-existing ulcer disease (bleeding source)'),
    rule('U12_HEART_FAILURE_INDICATION', 'cat1', 'INDI', r'CARDIAC FAILURE|HEART FAILURE', None,
         'Heart failure (indication)', 'Pre-existing heart failure (indication only: PT can be drug-induced)'),
    rule('U13_PSYCHIATRIC_INDICATION', 'cat1', 'INDI',
         r'DEPRESS|BIPOLAR|SCHIZO|PSYCHOTIC|PSYCHOSIS|ANXIETY|PANIC|PERSONALITY DISORDER|POST-TRAUMATIC STRESS|'
         r'OBSESSIVE|ADJUSTMENT DISORDER|MOOD (DISORDER|SWINGS|DYSREGULATION)|MENTAL DISORDER|AFFECTIVE DISORDER|'
         r'MANIA|ATTENTION DEFICIT|AUTISM|EATING DISORDER|ANOREXIA NERVOSA|BULIMIA|SUICIDAL IDEATION|'
         r'SUICIDAL BEHAVIOUR|ANTIDEPRESSANT THERAPY|ANTIPSYCHOTIC THERAPY|PSYCHOTHERAPY|DELUSION',
         r'RESPIRATORY DEPRESSION|BONE MARROW|MYOCARDIAL|LEVEL OF CONSCIOUSNESS|ST SEGMENT|NERVOUS SYSTEM DEPRESSION|'
         r'IMMUNE|SKULL|PROPHYLAXIS',
         'Psychiatric disorder (indication)',
         'Pre-existing psychiatric disorder (indication only: psychiatric PTs can be the ADR under study)'),
    rule('U14_EVENT_IS_INDICATION_INFECTION', 'cat1', 'INDI_OF_CLASS_DRUG',
         r'PNEUMONIA|SEPSIS|SEPTIC|INFECTION|COVID|SARS-COV|ACUTE RESPIRATORY DISTRESS|BACTERAEMIA|MENINGITIS|'
         r'TUBERCULOSIS|ASPERGILL|PNEUMOCYSTIS', r'PROPHYLAXIS|PREVENTION|VACCINATION|PREMEDICATION',
         'Drug given for the event / critical illness',
         'The drug of interest was prescribed for the infection itself (reverse causality / protopathic bias)'),
    rule('U15_EVENT_IS_INDICATION_MODS', 'cat1', 'INDI_OF_CLASS_DRUG',
         r'PNEUMONIA|SEPSIS|SEPTIC|INFECTION|COVID|SARS-COV|ACUTE RESPIRATORY DISTRESS|BACTERAEMIA|SHOCK|'
         r'MULTIPLE ORGAN|RESPIRATORY FAILURE|CEREBRAL OEDEMA', r'PROPHYLAXIS|PREVENTION|VACCINATION|PREMEDICATION',
         'Drug given for the event / critical illness',
         'The drug of interest was prescribed for the critical illness itself'),
    rule('U16_EVENT_IS_INDICATION_DYSPNOEA', 'cat1', 'INDI_OF_CLASS_DRUG', r'DYSPNOEA|RESPIRATORY FAILURE|HYPOXIA',
         r'PROPHYLAXIS|PREVENTION|VACCINATION|PREMEDICATION', 'Drug given for the event / critical illness',
         'The drug of interest was prescribed for the symptom itself'),

    # ---------------- cat2: suicide, overdose or poisoning ----------------
    rule('S01_POISONING_PT', 'cat2', 'PT',
         r'OVERDOSE|POISONING|TOXICITY TO VARIOUS AGENTS|EXPOSURE TO TOXIC AGENT|INTENTIONAL SELF-INJURY|'
         r'SELF-INJURIOUS BEHAVIOUR|DRUG LEVEL (INCREASED|ABOVE THERAPEUTIC)', r'PRESCRIBED OVERDOSE|FOOD POISONING',
         'Toxicity to various agents / overdose', 'Death in a poisoning / (multi-drug) overdose context'),
    rule('S02_SUICIDE_PT', 'cat2', 'PT', r'^(COMPLETED SUICIDE|SUICIDE ATTEMPT|SUSPECTED SUICIDE|SUICIDAL BEHAVIOUR)$',
         None, 'Suicide / suicide attempt', 'Suicide reported (counts only when it is not the index event)'),
    rule('S03_SELF_HARM_INDICATION', 'cat2', 'INDI', r'SUICID|SELF-INJURY|SELF-HARM|INTENTIONAL OVERDOSE|POISONING DELIBERATE',
         r'PROPHYLAXIS|PREVENTION', 'Drug taken as the means (indication)',
         'Indication field states the drug was taken to self-harm: the drug is the means, not the cause'),

    # ---------------- cat3: alcohol, illicit drugs, toxins, substance misuse ----------------
    rule('A01_ALCOHOL', 'cat3', 'DRUG',
         r'^(ALCOHOL|ETHANOL|ETHYL ALCOHOL|ALCOHOLIC BEVERAGE|WINE|BEER|LIQUOR|VODKA|WHISKY|WHISKEY)$',
         None, 'Alcohol', 'Ethanol reported as a drug (exact match: excludes isopropyl/benzyl alcohol)'),
    rule('A02_ILLICIT', 'cat3', 'DRUG',
         r'\b(COCAINE|BENZOYLECGONINE|HEROIN|DIAMORPHINE|DIACETYLMORPHINE|METHAMPHETAMINE|METAMFETAMINE|'
         r'METHYLENEDIOXYMETHAMPHETAMINE|MIDOMAFETAMINE|MDMA|CANNABIS|MARIJUANA|MARIHUANA|TETRAHYDROCANNABINOL|'
         r'TETRAHYDROCANNABINOLIC|PHENCYCLIDINE|LYSERGIDE|PSILOCYBINE?|MITRAGYNINE|KRATOM|XYLAZINE|CARFENTANIL|'
         r'ACETYLFENTANYL|FURANYLFENTANYL|PARAFLUOROFENTANYL|FLUOROISOBUTYRFENTANYL|METHOXYACETYLFENTANYL|'
         r'ISOTONITAZENE|METONITAZENE|PROTONITAZENE|CATHINONE|MEPHEDRONE|CANNABINOID, SYNTHETIC|LEVAMISOLE|'
         r'ILLICIT DRUGS?|STREET DRUG)\b', None, 'Illicit drug', 'Illicit substance or adulterant'),
    rule('A03_TOXIN', 'cat3', 'DRUG',
         r'\b(ETHYLENE GLYCOL|METHANOL|METHYL ALCOHOL|CARBON MONOXIDE|CYANIDE|HYDROGEN SULFIDE|PARAQUAT|'
         r'GLYPHOSATE|ORGANOPHOSPHATE|PESTICIDE|INSECTICIDE|HERBICIDE|RODENTICIDE|BRODIFACOUM|STRYCHNINE|'
         r'ANTIFREEZE|SODIUM NITRITE|HYPOCHLORITE|HELIUM)\b', r'POLYETHYLENE|PROPYLENE|ARSENIC TRIOXIDE',
         'Non-medicinal toxin', 'Non-medicinal poison'),
    rule('A04_SUBSTANCE_MISUSE_PT', 'cat3', 'PT',
         r'DRUG ABUSE|SUBSTANCE ABUSE|DRUG DEPENDENCE|SUBSTANCE DEPENDENCE|^DEPENDENCE$|DRUG USE DISORDER|'
         r'SUBSTANCE USE DISORDER|OPIOID USE DISORDER|ALCOHOL|DRUG DIVERSION|INTENTIONAL PRODUCT MISUSE|'
         r'DRUG ABUSER|ADDICT',
         r'NON-ALCOHOLIC|ALCOHOL INTOLERANCE|DOPAMINE AGONIST|TOBACCO|NICOTINE|ELECTROLYTE|PRODUCT SUBSTITUTION|'
         r'ALCOHOL TEST NEGATIVE', 'Substance misuse/dependence', 'Substance misuse or dependence reported as PT'),
    rule('A05_SUBSTANCE_MISUSE_INDICATION', 'cat3', 'INDI',
         r'DRUG ABUSE|SUBSTANCE ABUSE|DRUG DEPENDENCE|SUBSTANCE DEPENDENCE|^DEPENDENCE$|USE DISORDER|ADDICT|'
         r'DETOXIFICATION|ALCOHOLISM|ALCOHOL WITHDRAWAL|ALCOHOL REHABILITATION|ALCOHOLIC|'
         r'DRUG WITHDRAWAL MAINTENANCE|SUBSTITUTION THERAPY|RECREATIONAL',
         r'NON-ALCOHOLIC|ALCOHOL INTOLERANCE|DOPAMINE AGONIST|TOBACCO|NICOTINE|ELECTROLYTE|PRODUCT SUBSTITUTION|'
         r'ALCOHOL TEST NEGATIVE', 'Substance misuse/dependence', 'Substance use disorder as indication'),

    # ---------------- cat4: competing fatal condition (PT) ----------------
    rule('C01_SEPSIS', 'cat4', 'PT',
         r'SEPSIS|SEPTIC|BACTERAEMIA|FUNGAEMIA|CANDIDAEMIA|ENDOCARDITIS|MENINGITIS|PERITONITIS|'
         r'NECROTISING FASCIITIS|ASPERGILL|MUCORMYCOSIS|PNEUMOCYSTIS|TUBERCULOSIS|'
         r'PROGRESSIVE MULTIFOCAL LEUKOENCEPHALOPATHY|CLOSTRIDIUM DIFFICILE|^INFECTION$|^INFLUENZA$',
         None, 'Sepsis/serious infection'),
    rule('C02_PNEUMONIA', 'cat4', 'PT', r'PNEUMONIA|^LOWER RESPIRATORY TRACT INFECTION$', None, 'Pneumonia'),
    rule('C03_COVID19', 'cat4', 'PT', r'COVID|SARS-COV', None, 'COVID-19'),
    rule('C04_ISCHAEMIC_HEART', 'cat4', 'PT',
         r'MYOCARDIAL INFARCTION|ACUTE CORONARY SYNDROME|CORONARY ARTERY (DISEASE|OCCLUSION|STENOSIS)|'
         r'ARTERIOSCLEROSIS CORONARY|ISCHAEMIC CARDIOMYOPATHY|CARDIOGENIC SHOCK|AORTIC DISSECTION|AORTIC ANEURYSM RUPTURE',
         None, 'Ischaemic heart disease'),
    rule('C05_HEART_FAILURE', 'cat4', 'PT', r'CARDIAC FAILURE|HEART FAILURE|^CARDIOMYOPATHY$|CONGESTIVE CARDIOMYOPATHY',
         None, 'Heart failure/cardiomyopathy'),
    rule('C06_STROKE', 'cat4', 'PT',
         r'CEREBROVASCULAR ACCIDENT|ISCHAEMIC STROKE|CEREBRAL INFARCTION|EMBOLIC STROKE|THROMBOTIC STROKE|'
         r'HAEMORRHAGIC STROKE|CEREBRAL HAEMORRHAGE|SUBARACHNOID HAEMORRHAGE|INTRACRANIAL HAEMORRHAGE', None, 'Stroke'),
    rule('C07_PULMONARY_EMBOLISM', 'cat4', 'PT', r'PULMONARY EMBOLISM', None, 'Pulmonary embolism'),
    rule('C08_RESPIRATORY_FAILURE', 'cat4', 'PT', r'RESPIRATORY FAILURE|ACUTE RESPIRATORY DISTRESS SYNDROME', None,
         'Respiratory failure'),
    rule('C09_MAJOR_HAEMORRHAGE', 'cat4', 'PT',
         r'^(GASTROINTESTINAL HAEMORRHAGE|UPPER GASTROINTESTINAL HAEMORRHAGE|LOWER GASTROINTESTINAL HAEMORRHAGE|'
         r'HAEMORRHAGE|INTERNAL HAEMORRHAGE|SHOCK HAEMORRHAGIC|HAEMORRHAGIC SHOCK|RETROPERITONEAL HAEMORRHAGE|'
         r'INTRA-ABDOMINAL HAEMORRHAGE|PULMONARY HAEMORRHAGE|HAEMOTHORAX|HAEMATEMESIS|MELAENA|'
         r'GASTRIC ULCER HAEMORRHAGE|DUODENAL ULCER HAEMORRHAGE|VARICEAL HAEMORRHAGE|'
         r'OESOPHAGEAL VARICES HAEMORRHAGE|TUMOUR HAEMORRHAGE)$', None, 'Major haemorrhage'),
    rule('C10_ORGAN_FAILURE', 'cat4', 'PT',
         r'HEPATIC FAILURE|ACUTE ON CHRONIC LIVER FAILURE|HEPATORENAL|MULTIPLE ORGAN DYSFUNCTION|'
         r'DISSEMINATED INTRAVASCULAR COAGULATION', None, 'Organ failure'),
    rule('C11_INJURY_EXTERNAL', 'cat4', 'PT',
         r'ROAD TRAFFIC ACCIDENT|GUN SHOT WOUND|GUNSHOT|HOMICIDE|DROWNING|ASPHYXIA|HANGING|STRANGULATION|'
         r'THERMAL BURN|HEAD INJURY|CRANIOCEREBRAL INJURY|TRAUMATIC BRAIN INJURY|SKULL FRACTURE|'
         r'SUBDURAL HAEMATOMA|MULTIPLE INJURIES|STAB WOUND|ELECTROCUTION|HYPOTHERMIA|HEAT STROKE',
         None, 'Injury/external cause'),
    rule('C12_OTHER_ACUTE', 'cat4', 'PT',
         r'ANAPHYLACTIC (SHOCK|REACTION)|GASTROINTESTINAL PERFORATION|INTESTINAL PERFORATION|'
         r'LARGE INTESTINE PERFORATION|SMALL INTESTINAL PERFORATION|ULCER PERFORATION|GASTRIC PERFORATION|'
         r'PANCREATITIS (ACUTE|NECROTISING|HAEMORRHAGIC)|DIABETIC KETOACIDOSIS|STATUS EPILEPTICUS|'
         r'INTESTINAL ISCHAEMIA|MESENTERIC (ARTERY|VEIN) (THROMBOSIS|OCCLUSION)', None, 'Other acute fatal event'),
]
RULE = {r['id']: r for r in RULES}
assert len(RULE) == len(RULES), 'duplicate rule id'

# competing-condition terms that belong to the index event's own pathway (not competing)
COMPETING_TERM_EXCLUSIONS = {
    'family:GI_BLEED': r'HAEMORRHAG|SUBDURAL',     # further bleeding = same anticoagulant/antiplatelet effect
    'event:VOMITING': r'ASPIRATION',               # aspiration is a consequence of vomiting
}

# %% [markdown]
# ### 3b. Drug lexicons for category `cat5` (other drug with the same risk)
# Groups mirror ATC level-4 classes so that "another class" is decided at group level: a co-exposure counts only if its
# group differs from the groups of the single-ingredient products that define the pair's class.
# Components of fixed-dose combinations count separately (e.g. hydrocodone in acetaminophen/hydrocodone).

# %%
def grp(display, *stems):
    return {'display': display, 'stems': list(stems)}

DRUG_LEXICONS = {
    'CNS': {   # lethal in overdose and/or CNS-respiratory depressant -> suicide by poisoning, cardio-respiratory arrest
        'OPIOID_N02AA': grp('Opioid', 'MORPHINE', 'OXYCODONE', 'HYDROMORPHONE', 'OXYMORPHONE', 'CODEINE', 'DIHYDROCODEINE',
                            'OPIUM', 'NICOMORPHINE', 'ETHYLMORPHINE'),
        'OPIOID_OTHER': grp('Opioid', 'HYDROCODONE', r'\w*FENTANYL', 'SUFENTANIL', 'REMIFENTANIL', 'ALFENTANIL', 'METHADONE',
                            'BUPRENORPHINE', 'TRAMADOL', 'TAPENTADOL', 'PETHIDINE', 'MEPERIDINE', 'LEVORPHANOL', 'PENTAZOCINE',
                            'NALBUPHINE', 'BUTORPHANOL', 'DIAMORPHINE', 'HEROIN', 'DIACETYLMORPHINE', 'PROPOXYPHENE',
                            'DEXTROPROPOXYPHENE', 'TILIDINE', 'PIRITRAMIDE'),
        'BZD': grp('Benzodiazepine', 'ALPRAZOLAM', 'CLONAZEPAM', 'DIAZEPAM', 'LORAZEPAM', 'TEMAZEPAM', 'OXAZEPAM',
                   'MIDAZOLAM', 'CHLORDIAZEPOXIDE', 'BROMAZEPAM', 'LORMETAZEPAM', 'NORDAZEPAM', 'FLUNITRAZEPAM',
                   'NITRAZEPAM', 'TRIAZOLAM', 'CLOBAZAM', 'CLORAZEPATE', 'ESTAZOLAM', 'FLURAZEPAM', 'PRAZEPAM',
                   'ETIZOLAM', 'FLUBROMAZEPAM', 'BENZODIAZEPINES?', 'CLOTIAZEPAM', 'LOPRAZOLAM', 'QUAZEPAM',
                   'BROTIZOLAM', 'TETRAZEPAM', 'REMIMAZOLAM'),
        'ZDRUG': grp('Z-drug/barbiturate', 'ZOLPIDEM', 'ZOPICLONE', 'ESZOPICLONE', 'ZALEPLON'),
        'BARBIT': grp('Z-drug/barbiturate', r'\w*BARBITAL', 'BUTALBITAL', 'CHLORAL HYDRATE', 'CLOMETHIAZOLE',
                      r'\w*OXYBATE', 'MEPROBAMATE'),
        'SSRI': grp('Antidepressant', 'CITALOPRAM', 'ESCITALOPRAM', 'FLUOXETINE', 'SERTRALINE', 'PAROXETINE', 'FLUVOXAMINE'),
        'AD_N06AX': grp('Antidepressant', 'VENLAFAXINE', 'DESVENLAFAXINE', 'DULOXETINE', 'MILNACIPRAN', 'LEVOMILNACIPRAN',
                        'TRAZODONE', 'NEFAZODONE', 'MIRTAZAPINE', 'MIANSERIN', 'BUPROPION', 'AGOMELATINE', 'REBOXETINE',
                        'VORTIOXETINE', 'VILAZODONE', 'ESKETAMINE'),
        'TCA_MAOI': grp('Antidepressant', 'AMITRIPTYLINE', 'NORTRIPTYLINE', 'IMIPRAMINE', 'DESIPRAMINE', 'CLOMIPRAMINE',
                        'DOXEPIN', 'TRIMIPRAMINE', 'PROTRIPTYLINE', 'DOSULEPIN', 'DOTHIEPIN', 'MAPROTILINE', 'LOFEPRAMINE',
                        'AMOXAPINE', 'PHENELZINE', 'TRANYLCYPROMINE', 'MOCLOBEMIDE'),
        'AP_N05AH': grp('Antipsychotic', 'QUETIAPINE', 'OLANZAPINE', 'CLOZAPINE', 'LOXAPINE', 'ASENAPINE'),
        'AP_OTHER': grp('Antipsychotic', 'RISPERIDONE', 'PALIPERIDONE', 'ARIPIPRAZOLE', 'BREXPIPRAZOLE', 'CARIPRAZINE',
                        'ZIPRASIDONE', 'LURASIDONE', 'ILOPERIDONE', 'HALOPERIDOL', 'CHLORPROMAZINE', 'LEVOMEPROMAZINE',
                        'CYAMEMAZINE', 'PERPHENAZINE', 'FLUPHENAZINE', 'THIORIDAZINE', 'TRIFLUOPERAZINE', 'AMISULPRIDE',
                        'SULPIRIDE', 'ZUCLOPENTHIXOL', 'FLUPENTIXOL', 'PIMOZIDE', 'PROMAZINE', 'PROCHLORPERAZINE',
                        'TIAPRIDE', 'PIPAMPERONE', 'MELPERONE', 'LUMATEPERONE', 'PIMAVANSERIN'),
        'AED': grp('Antiepileptic/gabapentinoid', 'GABAPENTIN', 'PREGABALIN', 'LAMOTRIGINE', r'VALPRO\w*', 'DIVALPROEX',
                   'CARBAMAZEPINE', 'OXCARBAZEPINE', 'ESLICARBAZEPINE', 'TOPIRAMATE', 'LEVETIRACETAM', 'BRIVARACETAM',
                   'LACOSAMIDE', 'PHENYTOIN', 'FOSPHENYTOIN', 'ZONISAMIDE', 'PERAMPANEL', 'PRIMIDONE', 'TIAGABINE',
                   'VIGABATRIN', 'ETHOSUXIMIDE', 'FELBAMATE', 'RUFINAMIDE', 'CENOBAMATE'),
        'LITHIUM': grp('Lithium', 'LITHIUM'),
        'ANTIHIST': grp('Sedating antihistamine', 'DIPHENHYDRAMINE', 'HYDROXYZINE', 'DOXYLAMINE', 'PROMETHAZINE',
                        'CHLORPHENAMINE', 'CHLORPHENIRAMINE', 'CYPROHEPTADINE', 'TRIMEPRAZINE', 'ALIMEMAZINE',
                        'DIMENHYDRINATE', 'MECLIZINE', 'BROMPHENIRAMINE', 'CARBINOXAMINE', 'CLEMASTINE'),
        'MUSCLE_RELAX': grp('Muscle relaxant', 'CYCLOBENZAPRINE', 'CARISOPRODOL', 'BACLOFEN', 'TIZANIDINE', 'METHOCARBAMOL',
                            'METAXALONE', 'CHLORZOXAZONE', 'ORPHENADRINE'),
        'PARACETAMOL': grp('Acetaminophen', 'ACETAMINOPHEN', 'PARACETAMOL'),
        'SALICYLATE': grp('Salicylate', 'ASPIRIN', 'ACETYLSALICYLIC ACID', 'SALICYLIC ACID', 'SODIUM SALICYLATE'),
        'CV_TOXIC': grp('Cardiovascular drug', 'AMLODIPINE', 'VERAPAMIL', 'DILTIAZEM', 'NIFEDIPINE', 'FELODIPINE',
                        'NICARDIPINE', 'METOPROLOL', 'PROPRANOLOL', 'ATENOLOL', 'CARVEDILOL', 'BISOPROLOL', 'NEBIVOLOL',
                        'LABETALOL', 'NADOLOL', 'SOTALOL', 'DIGOXIN', 'FLECAINIDE', 'PROPAFENONE', 'DISOPYRAMIDE', 'CLONIDINE'),
        'ANTIDIAB': grp('Antidiabetic', r'INSULIN\w*', 'GLIPIZIDE', 'GLIMEPIRIDE', 'GLIBENCLAMIDE', 'GLYBURIDE', 'GLICLAZIDE',
                        'METFORMIN'),
        'STIMULANT': grp('Stimulant', r'\w*AMPHETAMINE', 'LISDEXAMFETAMINE', r'\w*METHYLPHENIDATE', 'PHENTERMINE'),
        'OTHER_TOX': grp('Other toxic drug', 'COLCHICINE', 'ISONIAZID', 'DEXTROMETHORPHAN', 'CHLOROQUINE',
                         'HYDROXYCHLOROQUINE', 'THEOPHYLLINE', 'QUININE'),
    },
    'BLEED': {   # increase the risk of (gastrointestinal) bleeding
        'ASPIRIN': grp('Antiplatelet', 'ASPIRIN', 'ACETYLSALICYLIC ACID'),
        'ANTIPLT': grp('Antiplatelet', 'CLOPIDOGREL', 'PRASUGREL', 'TICAGRELOR', 'TICLOPIDINE', 'DIPYRIDAMOLE', 'CILOSTAZOL',
                       'VORAPAXAR', 'ABCIXIMAB', 'EPTIFIBATIDE', 'TIROFIBAN', 'CANGRELOR'),
        'VKA': grp('Anticoagulant', 'WARFARIN', 'ACENOCOUMAROL', 'PHENPROCOUMON', 'FLUINDIONE'),
        'HEPARIN': grp('Anticoagulant', 'HEPARIN', 'ENOXAPARIN', 'DALTEPARIN', 'TINZAPARIN', 'NADROPARIN', 'FONDAPARINUX'),
        'FXA': grp('Anticoagulant', 'RIVAROXABAN', 'APIXABAN', 'EDOXABAN'),
        'DTI': grp('Anticoagulant', 'DABIGATRAN', 'BIVALIRUDIN', 'ARGATROBAN'),
        'NSAID': grp('NSAID', 'IBUPROFEN', 'NAPROXEN', 'DICLOFENAC', 'MELOXICAM', 'CELECOXIB', 'ETORICOXIB', 'KETOROLAC',
                     'INDOMETHACIN', 'INDOMETACIN', 'KETOPROFEN', 'DEXKETOPROFEN', 'PIROXICAM', 'NABUMETONE', 'ETODOLAC',
                     'SULINDAC', 'FLURBIPROFEN', 'ACECLOFENAC', 'LORNOXICAM', 'MEFENAMIC ACID', 'DIFLUNISAL',
                     'OXAPROZIN', 'FENOPROFEN', 'TOLMETIN'),
        'CORTICO': grp('Systemic corticosteroid', 'PREDNISONE', 'PREDNISOLONE', 'METHYLPREDNISOLONE', 'DEXAMETHASONE',
                       'HYDROCORTISONE', 'DEFLAZACORT', 'CORTISONE'),
        'SSRI_SNRI': grp('SSRI/SNRI', 'CITALOPRAM', 'ESCITALOPRAM', 'FLUOXETINE', 'SERTRALINE', 'PAROXETINE', 'FLUVOXAMINE',
                         'VENLAFAXINE', 'DESVENLAFAXINE', 'DULOXETINE'),
        'THROMBOLYTIC': grp('Thrombolytic', 'ALTEPLASE', 'TENECTEPLASE', 'RETEPLASE', 'STREPTOKINASE', 'UROKINASE'),
    },
    'IMMUNO': {  # immunosuppressive or myelosuppressive -> serious infection, sepsis, organ failure
        'CORTICO': grp('Systemic corticosteroid', 'PREDNISONE', 'PREDNISOLONE', 'METHYLPREDNISOLONE', 'DEXAMETHASONE',
                       'HYDROCORTISONE', 'DEFLAZACORT', 'BUDESONIDE', 'BETAMETHASONE', 'TRIAMCINOLONE'),
        'FOLIC_ANALOG': grp('Immunosuppressant/biologic', 'METHOTREXATE', 'PEMETREXED', 'PRALATREXATE', 'RALTITREXED'),
        'L04AX': grp('Immunosuppressant/biologic', 'AZATHIOPRINE', 'LENALIDOMIDE', 'POMALIDOMIDE', 'THALIDOMIDE'),
        'CNI': grp('Immunosuppressant/biologic', 'CICLOSPORIN', 'CYCLOSPORINE', 'TACROLIMUS', 'VOCLOSPORIN'),
        'SELECTIVE_IS': grp('Immunosuppressant/biologic', r'MYCOPHENOL\w*', 'SIROLIMUS', 'EVEROLIMUS', 'LEFLUNOMIDE',
                            'TERIFLUNOMIDE', 'ABATACEPT', 'BELATACEPT', 'NATALIZUMAB', 'VEDOLIZUMAB', 'ALEMTUZUMAB',
                            'ECULIZUMAB', 'RAVULIZUMAB', 'BELIMUMAB', 'FINGOLIMOD', 'SIPONIMOD', 'OZANIMOD', 'PONESIMOD',
                            'CLADRIBINE', 'DIMETHYL FUMARATE', 'ANTITHYMOCYTE', 'THYMOGLOBULIN', 'BASILIXIMAB'),
        'TNF': grp('Immunosuppressant/biologic', 'ADALIMUMAB', 'INFLIXIMAB', 'ETANERCEPT', 'GOLIMUMAB', 'CERTOLIZUMAB'),
        'IL': grp('Immunosuppressant/biologic', 'TOCILIZUMAB', 'SARILUMAB', 'ANAKINRA', 'CANAKINUMAB', 'SECUKINUMAB',
                  'IXEKIZUMAB', 'USTEKINUMAB', 'GUSELKUMAB', 'RISANKIZUMAB', 'TILDRAKIZUMAB', 'BRODALUMAB'),
        'JAK': grp('Immunosuppressant/biologic', 'TOFACITINIB', 'BARICITINIB', 'UPADACITINIB', 'FILGOTINIB',
                   'RUXOLITINIB', 'FEDRATINIB', 'MOMELOTINIB'),
        'CD20': grp('Immunosuppressant/biologic', 'RITUXIMAB', 'OBINUTUZUMAB', 'OCRELIZUMAB', 'OFATUMUMAB', 'UBLITUXIMAB'),
        'MAB_ONCO': grp('Chemotherapy/antineoplastic', 'DARATUMUMAB', 'ISATUXIMAB', 'ELOTUZUMAB', 'BLINATUMOMAB',
                        'INOTUZUMAB', 'GEMTUZUMAB', 'BRENTUXIMAB', 'POLATUZUMAB', 'TECLISTAMAB', 'ELRANATAMAB',
                        'TALQUETAMAB', 'EPCORITAMAB', 'GLOFITAMAB', 'MOSUNETUZUMAB'),
        'BTK_BCL2': grp('Chemotherapy/antineoplastic', 'IBRUTINIB', 'ACALABRUTINIB', 'ZANUBRUTINIB', 'PIRTOBRUTINIB',
                        'VENETOCLAX', 'IDELALISIB', 'DUVELISIB'),
        'PROTEASOME': grp('Chemotherapy/antineoplastic', 'BORTEZOMIB', 'CARFILZOMIB', 'IXAZOMIB'),
        'N_MUSTARD': grp('Chemotherapy/antineoplastic', 'CYCLOPHOSPHAMIDE', 'IFOSFAMIDE', 'BENDAMUSTINE', 'MELPHALAN',
                         'CHLORAMBUCIL', 'MECHLORETHAMINE', 'TROFOSFAMIDE'),
        'ALKYL_OTHER': grp('Chemotherapy/antineoplastic', 'BUSULFAN', 'TREOSULFAN', 'THIOTEPA', 'CARMUSTINE', 'LOMUSTINE',
                           'TEMOZOLOMIDE', 'DACARBAZINE', 'PROCARBAZINE', 'TRABECTEDIN'),
        'PLATINUM': grp('Chemotherapy/antineoplastic', 'CISPLATIN', 'CARBOPLATIN', 'OXALIPLATIN'),
        'ANTHRACYCL': grp('Chemotherapy/antineoplastic', 'DOXORUBICIN', 'DAUNORUBICIN', 'EPIRUBICIN', 'IDARUBICIN',
                          'MITOXANTRONE', 'BLEOMYCIN', 'MITOMYCIN', 'DACTINOMYCIN'),
        'TOPO_VINCA': grp('Chemotherapy/antineoplastic', 'ETOPOSIDE', 'IRINOTECAN', 'TOPOTECAN', 'VINCRISTINE', 'VINBLASTINE',
                          'VINORELBINE', 'PACLITAXEL', 'DOCETAXEL', 'CABAZITAXEL', 'ERIBULIN'),
        'ANTIMETAB': grp('Chemotherapy/antineoplastic', 'GEMCITABINE', 'FLUOROURACIL', 'CAPECITABINE', 'CYTARABINE',
                         'FLUDARABINE', 'CLOFARABINE', 'AZACITIDINE', 'DECITABINE', 'MERCAPTOPURINE', 'NELARABINE',
                         'TRIFLURIDINE', 'HYDROXYUREA', 'HYDROXYCARBAMIDE'),
        'OTHER_CHEMO': grp('Chemotherapy/antineoplastic', 'ASPARAGINASE', 'PEGASPARGASE', 'ARSENIC TRIOXIDE'),
        'CAR_T': grp('Chemotherapy/antineoplastic', 'TISAGENLECLEUCEL', 'AXICABTAGENE', 'LISOCABTAGENE',
                     'IDECABTAGENE', 'CILTACABTAGENE', 'BREXUCABTAGENE'),
    },
}

# %% [markdown]
# ### 3c. Event families – which rules are relevant for which event

# %%
ALL_COMPETING = [r['id'] for r in RULES if r['category'] == 'cat4']
EVENT_FAMILY = {
    'COMPLETED SUICIDE': 'SUICIDE', 'CARDIO-RESPIRATORY ARREST': 'ARREST',
    'MALIGNANT NEOPLASM PROGRESSION': 'MNP', 'GASTROINTESTINAL HAEMORRHAGE': 'GI_BLEED',
    'PNEUMONIA': 'INFECTION', 'INFECTION': 'INFECTION', 'SEPSIS': 'INFECTION',
    'MULTIPLE ORGAN DYSFUNCTION SYNDROME': 'MODS', 'DYSPNOEA': 'DYSPNOEA',
    'PAIN': 'SYMPTOM', 'FATIGUE': 'SYMPTOM', 'MALAISE': 'SYMPTOM', 'VOMITING': 'SYMPTOM', 'DIARRHOEA': 'SYMPTOM',
}
# underlying-disease components (in the order they are reported) -> rule ids
CAT1_COMPONENTS = {
    'psych': ['U13_PSYCHIATRIC_INDICATION'], 'malig': ['U01_MALIGNANCY'], 'transplant': ['U03_TRANSPLANT_HIV'],
    'hlh': ['U04_HLH'], 'pah': ['U05_PULMONARY_HYPERTENSION'], 'ild': ['U06_ILD_INDICATION', 'U07_ILD_PT'],
    'copd': ['U08_COPD'], 'liver': ['U09_LIVER_CIRRHOSIS'], 'esrd': ['U10_ESRD'],
    'ulcer': ['U11_PEPTIC_ULCER_INDICATION'], 'hf': ['U12_HEART_FAILURE_INDICATION'],
    'event_indi': None,   # family-specific rule, see 'event_indication_rule'
}
FAMILIES = {
    'SUICIDE':   dict(cat1=['psych'], competing=[], drug_lexicon='CNS', event_indication_rule=None,
                      note='Suicide is the event: other drugs act as means of poisoning; underlying psychiatric disease'),
    'ARREST':    dict(cat1=['malig', 'hf', 'copd', 'liver', 'esrd'],
                      competing=[c for c in ALL_COMPETING if c not in ('C08_RESPIRATORY_FAILURE', 'C10_ORGAN_FAILURE')],
                      drug_lexicon='CNS', event_indication_rule=None,
                      note='Cardio-respiratory arrest is a mode of death: look for its cause'),
    'MNP':       dict(cat1=['malig'], competing=[], drug_lexicon=None, event_indication_rule=None,
                      note='Cancer progression is the underlying disease by definition'),
    'GI_BLEED':  dict(cat1=['malig', 'liver', 'esrd', 'ulcer'],
                      competing=['C01_SEPSIS', 'C02_PNEUMONIA', 'C03_COVID19', 'C05_HEART_FAILURE', 'C06_STROKE',
                                 'C07_PULMONARY_EMBOLISM', 'C11_INJURY_EXTERNAL'],
                      drug_lexicon='BLEED', event_indication_rule=None,
                      note='Other antithrombotics / NSAIDs / steroids / SSRIs; bleeding-pathway terms are not competing'),
    'INFECTION': dict(cat1=['malig', 'transplant', 'hlh', 'copd', 'ild', 'liver', 'esrd', 'event_indi'],
                      competing=['C04_ISCHAEMIC_HEART', 'C05_HEART_FAILURE', 'C06_STROKE', 'C07_PULMONARY_EMBOLISM',
                                 'C09_MAJOR_HAEMORRHAGE', 'C11_INJURY_EXTERNAL', 'C12_OTHER_ACUTE'],
                      drug_lexicon='IMMUNO', event_indication_rule='U14_EVENT_IS_INDICATION_INFECTION',
                      note='Infection-pathway terms (sepsis, respiratory/organ failure) are not competing'),
    'MODS':      dict(cat1=['malig', 'transplant', 'hlh', 'copd', 'ild', 'liver', 'esrd', 'event_indi'],
                      competing=['C04_ISCHAEMIC_HEART', 'C05_HEART_FAILURE', 'C06_STROKE', 'C07_PULMONARY_EMBOLISM',
                                 'C09_MAJOR_HAEMORRHAGE', 'C11_INJURY_EXTERNAL', 'C12_OTHER_ACUTE'],
                      drug_lexicon='IMMUNO', event_indication_rule='U15_EVENT_IS_INDICATION_MODS',
                      note='As infection; drug of interest given for the critical illness = confounding by indication'),
    'DYSPNOEA':  dict(cat1=['pah', 'ild', 'copd', 'malig', 'hf', 'event_indi'],
                      competing=[c for c in ALL_COMPETING if c not in ('C08_RESPIRATORY_FAILURE', 'C05_HEART_FAILURE')],
                      drug_lexicon=None, event_indication_rule='U16_EVENT_IS_INDICATION_DYSPNOEA',
                      note='Respiratory failure and heart failure are on the pathway (or can be drug-induced)'),
    'SYMPTOM':   dict(cat1=['malig', 'ild', 'pah', 'copd', 'liver', 'esrd', 'transplant'], competing=ALL_COMPETING,
                      drug_lexicon=None, event_indication_rule=None,
                      note='Non-specific symptom, not itself a plausible cause of death'),
}
CAT_NAME = {
    'cat1': 'Underlying disease / confounding by indication',
    'cat2': 'Suicide, overdose or multi-drug poisoning',
    'cat3': 'Alcohol, illicit drug or toxic substance',
    'cat4': 'Competing fatal condition in the report',
    'cat5': 'Other drug with the same risk (other class)',
    'mega': 'Highly complex report (>=20 suspects, or >=10 suspects and >=20 PTs)',
    'none_min': 'None identified - minimal information',
    'none': 'None identified',
}
CATS = ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'mega']
PRIMARY_ORDER = ['mega', 'cat1', 'cat2', 'cat3', 'cat4', 'cat5']   # hierarchy for the single (icon) category

# ---- rule-set fingerprint ---------------------------------------------------------------------
RULESET = {'version': RULESET_VERSION, 'params': {k: v for k, v in PARAMS.items() if k.startswith('mega')},
           'rules': RULES, 'drug_lexicons': DRUG_LEXICONS, 'event_family': EVENT_FAMILY, 'families': FAMILIES,
           'cat1_components': CAT1_COMPONENTS, 'competing_exclusions': COMPETING_TERM_EXCLUSIONS,
           'primary_order': PRIMARY_ORDER}
RULESET_SHA256 = hashlib.sha256(json.dumps(RULESET, sort_keys=True).encode()).hexdigest()
print(f'Rule set v{RULESET_VERSION} | {len(RULES)} rules | '
      f'{sum(len(g["stems"]) for L in DRUG_LEXICONS.values() for g in L.values())} drug stems | SHA-256 {RULESET_SHA256[:16]}…')

# %% [markdown]
# ## 4. Engine (pure functions: the same code is used by the tests and by the analysis)

# %%
_RX = {r['id']: (re.compile(r['include']), re.compile(r['exclude']) if r['exclude'] else None) for r in RULES}
_LEX_RX = {lex: {g: re.compile(r'\b(?:' + '|'.join(spec['stems']) + r')\b') for g, spec in groups.items()}
           for lex, groups in DRUG_LEXICONS.items()}
_COMP_EXCL_RX = {k: re.compile(v) for k, v in COMPETING_TERM_EXCLUSIONS.items()}


@lru_cache(maxsize=None)
def match(rule_id, term):
    inc, exc = _RX[rule_id]
    return bool(inc.search(term)) and not (exc is not None and exc.search(term))


def matched(rule_id, terms):
    return sorted(t for t in terms if match(rule_id, t))


# ---- drug name normalisation (identical to the paper notebook: salts collapsed) ------------------
SALT = {'HYDROCHLORIDE', 'HCL', 'HYDROBROMIDE', 'SULFATE', 'SULPHATE', 'SODIUM', 'MESYLATE', 'MALEATE', 'TARTRATE',
        'BITARTRATE', 'ACETATE', 'CITRATE', 'PHOSPHATE', 'SUCCINATE', 'FUMARATE', 'BESYLATE', 'MONOHYDRATE', 'DIHYDRATE',
        'ANHYDROUS', 'HYDRATE', 'DIPROPIONATE', 'PROPIONATE', 'VALERATE', 'FUROATE', 'DISODIUM', 'TROMETHAMINE'}
PROTECT = {'MAGNESIUM', 'FERROUS', 'ZINC', 'COPPER', 'CALCIUM', 'POTASSIUM', 'SODIUM', 'AMMONIUM', 'ALUMINUM',
           'LITHIUM', 'IRON', 'BARIUM', 'SILVER'}


def norm_ingredient(s):
    s = re.sub(r'\([^)]*\)', ' ', str(s).upper().strip())
    s = re.sub(r'\s+', ' ', re.sub(r'[\.,;]+', ' ', s)).strip()
    toks = s.split(' ')
    while len(toks) > 1 and toks[-1] in SALT and not set(toks[:-1]) <= PROTECT:
        toks = toks[:-1]
    s = ' '.join(toks)
    return {'PARACETAMOL': 'ACETAMINOPHEN'}.get(s, s)


def components(prod_ai, drugname):
    """Ingredients of one drug record: PROD_AI split on '\\'; DRUGNAME as fallback."""
    if isinstance(prod_ai, str) and prod_ai.strip() and prod_ai.strip().upper() not in ('NAN', 'NONE', 'UNKNOWN'):
        parts = prod_ai.split('\\')
    elif isinstance(drugname, str) and drugname.strip():
        parts = re.split(r'\\|/|\+| W/ ', drugname)
    else:
        return ()
    return tuple(sorted({norm_ingredient(p) for p in parts if p.strip()} - {''}))


def product_name(comps):
    return ' / '.join(x.title() for x in comps)


@lru_cache(maxsize=None)
def ingredient_hits(ingredient):
    """Lexicon groups and category-3 substance rules matched by one normalised ingredient."""
    lex = tuple((lname, g, m.group(0)) for lname, groups in _LEX_RX.items() for g, rx in groups.items()
                for m in rx.finditer(ingredient))
    subst = tuple(RULE[rid]['label'] for rid in ('A01_ALCOHOL', 'A02_ILLICIT', 'A03_TOXIN') if match(rid, ingredient))
    return lex, subst


def extract_case(pts, indi_rows, drug_rows):
    """Pair-independent features of one ICSR.
    pts       : iterable of MedDRA PTs (upper case)
    indi_rows : iterable of (drug_seq, indication PT)
    drug_rows : iterable of (drug_seq, role_cod, prod_ai, drugname)
    """
    pts = set(pts)
    indi_by_seq = defaultdict(set)
    for seq, t in indi_rows:
        indi_by_seq[seq].add(t)
    ind = {t for s in indi_by_seq.values() for t in s if not match('X01_UNINFORMATIVE_INDICATION', t)}
    f = {'pts': pts, 'ind': ind, 'indi_by_seq': dict(indi_by_seq), 'ev': {}}

    def both(rid):   # evidence from PT and/or informative indications, according to the rule field
        fld = RULE[rid]['field']
        out = []
        if 'PT' in fld.split('|'):
            out += [f'PT: {t}' for t in matched(rid, pts)]
        if 'INDI' in fld.split('|'):
            out += [f'IND: {t}' for t in matched(rid, ind)]
        return out

    for rid in ['U01_MALIGNANCY', 'U03_TRANSPLANT_HIV', 'U04_HLH', 'U05_PULMONARY_HYPERTENSION', 'U06_ILD_INDICATION',
                'U07_ILD_PT', 'U08_COPD', 'U09_LIVER_CIRRHOSIS', 'U10_ESRD', 'U11_PEPTIC_ULCER_INDICATION',
                'U12_HEART_FAILURE_INDICATION', 'U13_PSYCHIATRIC_INDICATION', 'S01_POISONING_PT', 'S02_SUICIDE_PT',
                'S03_SELF_HARM_INDICATION', 'A04_SUBSTANCE_MISUSE_PT', 'A05_SUBSTANCE_MISUSE_INDICATION'] + ALL_COMPETING:
        f['ev'][rid] = both(rid)
    malig_terms = [e.split(': ', 1)[1] for e in f['ev']['U01_MALIGNANCY']]
    f['haem'] = any(match('U02_HAEM_MALIGNANCY', t) for t in malig_terms)
    # drugs
    f['drugs'], susp, f['subst_ev'], f['lex_ev'] = [], set(), [], []
    for seq, role, prod_ai, drugname in drug_rows:
        comps = components(prod_ai, drugname)
        prod = product_name(comps)
        f['drugs'].append((seq, role, prod))
        if role in ('PS', 'SS') and prod:
            susp.add(prod)
        for c in comps:
            lex, subst = ingredient_hits(c)
            for lab in subst:
                f['subst_ev'].append((lab, f'DRUG[{role}]: {c}'))
            for lname, g, name in lex:
                f['lex_ev'].append((lname, g, name, role, c))
    f['n_susp'], f['n_pt'] = len(susp), len(pts)
    return f


def build_pair_context(rank, atc_class, pt_index, in_class_products):
    """Pair-level context: event family and the ATC-like groups that define the drug class."""
    fam = EVENT_FAMILY[pt_index]
    lex = FAMILIES[fam]['drug_lexicon']
    in_groups = set()
    if lex:
        for p in in_class_products:
            comps = [norm_ingredient(x) for x in p.upper().split(' / ')]
            if len(comps) == 1:        # single-ingredient products define the class
                in_groups |= {g for g, rx in _LEX_RX[lex].items() if rx.search(comps[0])}
    return {'rank': rank, 'atc_class': atc_class, 'pt_index': pt_index, 'family': fam,
            'products': set(in_class_products), 'in_groups': in_groups}


def assess_case(f, ctx, params=PARAMS, other_drug_roles=None):
    """Classify one ICSR for one pair. Returns flags, labels, evidence and the primary category.
    other_drug_roles: None = any role (main analysis); e.g. {'PS','SS'} for a sensitivity analysis."""
    fam, cfg, pt_index = ctx['family'], FAMILIES[ctx['family']], ctx['pt_index']
    lab = {k: [] for k in CATS}
    ev = {k: [] for k in CATS}
    names5 = []
    is_mega = (f['n_susp'] >= params['mega_alone_suspects']) or \
              (f['n_susp'] >= params['mega_min_suspects'] and f['n_pt'] >= params['mega_min_pts'])
    if is_mega:
        lab['mega'].append('Highly complex multi-drug report')
        ev['mega'].append(f"{f['n_susp']} suspect ingredients; {f['n_pt']} PTs")
    else:
        # ---- cat1 underlying disease / confounding by indication
        for comp in cfg['cat1']:
            if comp == 'malig':
                e = f['ev']['U01_MALIGNANCY']
                if fam == 'MNP':
                    lab['cat1'].append('Cancer progression (the event itself)'); ev['cat1'].append(f'PT: {pt_index} (index event)')
                elif e:
                    lab['cat1'].append('Haematological malignancy' if f['haem'] else 'Solid/unspecified cancer'); ev['cat1'] += e
            elif comp == 'event_indi':
                rid = cfg['event_indication_rule']
                seqs = [(s, p) for s, role, p in f['drugs'] if role in ('PS', 'SS') and p in ctx['products']]
                e = [f'IND[{p}]: {t}' for s, p in seqs for t in sorted(f['indi_by_seq'].get(s, ())) if match(rid, t)]
                if e:
                    lab['cat1'].append(RULE[rid]['label']); ev['cat1'] += sorted(set(e))
            else:
                e = [x for rid in CAT1_COMPONENTS[comp] for x in f['ev'][rid]]
                if e:
                    lab['cat1'].append(RULE[CAT1_COMPONENTS[comp][0]]['label']); ev['cat1'] += e
        # ---- cat2 suicide / overdose / poisoning
        sui = [e for e in f['ev']['S02_SUICIDE_PT'] if e != f'PT: {pt_index}']
        if fam != 'SUICIDE' and sui:
            lab['cat2'].append(RULE['S02_SUICIDE_PT']['label']); ev['cat2'] += sui
        for rid in ('S01_POISONING_PT', 'S03_SELF_HARM_INDICATION'):
            if f['ev'][rid]:
                lab['cat2'].append(RULE[rid]['label']); ev['cat2'] += f['ev'][rid]
        # ---- cat3 alcohol / illicit / toxin / substance misuse
        for l in sorted({l for l, _ in f['subst_ev']}):
            lab['cat3'].append(l)
        ev['cat3'] += sorted({e for _, e in f['subst_ev']})
        sud = f['ev']['A04_SUBSTANCE_MISUSE_PT'] + f['ev']['A05_SUBSTANCE_MISUSE_INDICATION']
        if sud:
            lab['cat3'].append('Substance misuse/dependence'); ev['cat3'] += sud
        # ---- cat4 competing fatal condition
        excl = _COMP_EXCL_RX.get(f'family:{fam}') or _COMP_EXCL_RX.get(f'event:{pt_index}')
        for rid in cfg['competing']:
            e = [x for x in f['ev'][rid] if x != f'PT: {pt_index}' and not (excl is not None and excl.search(x[4:]))]
            if e:
                lab['cat4'].append(RULE[rid]['label']); ev['cat4'] += e
        # ---- cat5 other drug with the same risk (other ATC-like group than the class)
        lexname = cfg['drug_lexicon']
        if lexname:
            hits = [(g, name, role, c) for ln, g, name, role, c in f['lex_ev']
                    if ln == lexname and g not in ctx['in_groups'] and (other_drug_roles is None or role in other_drug_roles)]
            lab['cat5'] += sorted({DRUG_LEXICONS[lexname][g]['display'] for g, *_ in hits})
            ev['cat5'] += sorted({f"DRUG[{role}]: {c} -> {DRUG_LEXICONS[lexname][g]['display']}" for g, _, role, c in hits})
            names5 = sorted({name for _, name, _, _ in hits})
    flags = {k: bool(lab[k]) for k in CATS}
    primary = next((k for k in PRIMARY_ORDER if flags[k]), None)
    if primary is None:
        clinical = {t for t in f['pts'] if t != pt_index and not match('X02_NONCLINICAL_PT', t)}
        primary = 'none_min' if (not clinical and not f['ind']) else 'none'
    out = {'primary': primary, 'n_suspect_ingredients': f['n_susp'], 'n_PT_all': f['n_pt']}
    for k in CATS:
        out[k] = flags[k]
        out[k + '_detail'] = '; '.join(lab[k])
        out[k + '_evidence'] = '; '.join(ev[k][:12]) + (' …' if len(ev[k]) > 12 else '')
    out['cat5_ingredients'] = '; '.join(names5[:15])
    return out

# %% [markdown]
# ## 5. Tests (run before the analysis – the notebook stops if any test fails)
# **3a. Rule controls** – each rule must match its positive examples and must not match its negative examples.

# %%
RULE_TESTS = {
    'U01_MALIGNANCY': (['MALIGNANT NEOPLASM PROGRESSION', 'PLASMA CELL MYELOMA', 'NON-SMALL CELL LUNG CANCER',
                        'METASTASES TO LIVER', 'CHEMOTHERAPY'],
                       ['NEUROLEPTIC MALIGNANT SYNDROME', 'MALIGNANT HYPERTENSION', 'BASAL CELL CARCINOMA',
                        'BENIGN NEOPLASM OF THYROID GLAND', 'MALIGNANT HYPERTHERMIA']),
    'U02_HAEM_MALIGNANCY': (['DIFFUSE LARGE B-CELL LYMPHOMA', 'PLASMA CELL MYELOMA', 'CHRONIC LYMPHOCYTIC LEUKAEMIA'],
                            ['BREAST CANCER', 'LUNG ADENOCARCINOMA']),
    'U03_TRANSPLANT_HIV': (['STEM CELL TRANSPLANT', 'HIV INFECTION', 'GRAFT VERSUS HOST DISEASE'],
                           ['CORNEAL TRANSPLANT', 'HIV TEST NEGATIVE', 'VASCULAR GRAFT']),
    'U05_PULMONARY_HYPERTENSION': (['PULMONARY ARTERIAL HYPERTENSION', 'PULMONARY HYPERTENSION'], ['HYPERTENSION']),
    'U07_ILD_PT': (['IDIOPATHIC PULMONARY FIBROSIS'], ['INTERSTITIAL LUNG DISEASE', 'PULMONARY FIBROSIS']),
    'U13_PSYCHIATRIC_INDICATION': (['DEPRESSION', 'MAJOR DEPRESSION', 'BIPOLAR DISORDER', 'SCHIZOPHRENIA', 'ANXIETY'],
                                   ['RESPIRATORY DEPRESSION', 'DEPRESSED LEVEL OF CONSCIOUSNESS', 'INSOMNIA',
                                    'BONE MARROW DEPRESSION']),
    'U14_EVENT_IS_INDICATION_INFECTION': (['COVID-19 PNEUMONIA', 'SEPTIC SHOCK', 'PNEUMONIA'],
                                          ['PNEUMONIA PROPHYLAXIS', 'PREMEDICATION', 'INFECTION PROPHYLAXIS']),
    'S01_POISONING_PT': (['TOXICITY TO VARIOUS AGENTS', 'INTENTIONAL OVERDOSE', 'MULTIPLE DRUG OVERDOSE',
                          'POISONING DELIBERATE', 'ANALGESIC DRUG LEVEL INCREASED'],
                         ['PRESCRIBED OVERDOSE', 'FOOD POISONING', 'DRUG LEVEL DECREASED']),
    'S02_SUICIDE_PT': (['COMPLETED SUICIDE', 'SUICIDE ATTEMPT'], ['SUICIDAL IDEATION']),
    'S03_SELF_HARM_INDICATION': (['SUICIDE ATTEMPT', 'COMPLETED SUICIDE', 'INTENTIONAL OVERDOSE'],
                                 ['OVERDOSE', 'POISONING']),
    'A01_ALCOHOL': (['ALCOHOL', 'ETHANOL'], ['ISOPROPYL ALCOHOL', 'BENZYL ALCOHOL', 'POLYVINYL ALCOHOL']),
    'A02_ILLICIT': (['COCAINE', 'METHAMPHETAMINE', 'CANNABIS SATIVA FLOWERING TOP', 'HEROIN'],
                    ['CANNABIDIOL', 'DRONABINOL', 'NITAZOXANIDE', 'AMPHETAMINE']),
    'A03_TOXIN': (['ETHYLENE GLYCOL', 'SODIUM NITRITE', 'CARBON MONOXIDE'],
                  ['ARSENIC TRIOXIDE', 'POLYETHYLENE GLYCOL 3350', 'PROPYLENE GLYCOL']),
    'A04_SUBSTANCE_MISUSE_PT': (['DRUG ABUSE', 'ALCOHOL ABUSE', 'DRUG DEPENDENCE', 'ALCOHOLISM'],
                                ['NON-ALCOHOLIC STEATOHEPATITIS', 'ALCOHOL INTOLERANCE']),
    'C01_SEPSIS': (['SEPSIS', 'SEPTIC SHOCK', 'INFECTION'], ['URINARY TRACT INFECTION', 'HELICOBACTER INFECTION']),
    'C02_PNEUMONIA': (['PNEUMONIA', 'PNEUMONIA ASPIRATION', 'COVID-19 PNEUMONIA'], ['PNEUMONITIS']),
    'C09_MAJOR_HAEMORRHAGE': (['GASTROINTESTINAL HAEMORRHAGE', 'HAEMORRHAGIC SHOCK'],
                              ['CONJUNCTIVAL HAEMORRHAGE', 'INJECTION SITE HAEMORRHAGE']),
    'X02_NONCLINICAL_PT': (['DEATH', 'CARDIAC ARREST', 'OFF LABEL USE', 'PRODUCT USE ISSUE'], ['PNEUMONIA', 'SEPSIS']),
}
rows = []
for rid, (pos, neg) in RULE_TESTS.items():
    for t in pos:
        rows.append({'rule': rid, 'term': t, 'expected': True, 'observed': match(rid, t)})
    for t in neg:
        rows.append({'rule': rid, 'term': t, 'expected': False, 'observed': match(rid, t)})
rule_tests = pd.DataFrame(rows)
rule_tests['pass'] = rule_tests['expected'] == rule_tests['observed']
print(f"Rule controls: {rule_tests['pass'].sum()}/{len(rule_tests)} passed")
assert rule_tests['pass'].all(), rule_tests[~rule_tests['pass']]

# drug lexicon controls (ingredient -> expected group in lexicon)
LEX_TESTS = [('CNS', 'HYDROCODONE', 'OPIOID_OTHER'), ('CNS', 'OXYCODONE', 'OPIOID_N02AA'),
             ('CNS', 'SODIUM OXYBATE', 'BARBIT'), ('CNS', 'DIVALPROEX', 'AED'), ('CNS', 'VALPROIC ACID', 'AED'),
             ('CNS', 'DEXTROAMPHETAMINE', 'STIMULANT'), ('BLEED', 'ASPIRIN', 'ASPIRIN'),
             ('BLEED', 'RIVAROXABAN', 'FXA'), ('IMMUNO', 'MYCOPHENOLATE MOFETIL', 'SELECTIVE_IS'),
             ('IMMUNO', 'RITUXIMAB-ABBS', 'CD20')]
for lex, ing, g in LEX_TESTS:
    got = {gg for ln, gg, _ in ingredient_hits(norm_ingredient(ing))[0] if ln == lex}
    assert g in got, (lex, ing, g, got)
assert components('ACETAMINOPHEN\\HYDROCODONE BITARTRATE', None) == ('ACETAMINOPHEN', 'HYDROCODONE')
print(f'Drug lexicon controls: {len(LEX_TESTS)}/{len(LEX_TESTS)} passed')

# %% [markdown]
# **3b. Synthetic cases with a known expected classification** (exercise the full engine).

# %%
CTX = {
    'bzd_suicide': build_pair_context(1, 'Benzodiazepine derivatives', 'COMPLETED SUICIDE', {'Alprazolam'}),
    'fxa_gi': build_pair_context(8, 'Direct factor Xa inhibitors', 'GASTROINTESTINAL HAEMORRHAGE', {'Rivaroxaban', 'Apixaban'}),
    'cs_pneumonia': build_pair_context(9, 'Corticosteroids for local oral treatment', 'PNEUMONIA', {'Dexamethasone'}),
    'tnf_fatigue': build_pair_context(21, 'TNF-alpha inhibitors', 'FATIGUE', {'Adalimumab'}),
    'pah_dyspnoea': build_pair_context(14, 'Antihypertensives for PAH', 'DYSPNOEA', {'Macitentan'}),
    'bzd_arrest': build_pair_context(16, 'Benzodiazepine derivatives', 'CARDIO-RESPIRATORY ARREST', {'Alprazolam'}),
}
SYNTH = [  # (name, context, PTs, indications [(seq, term)], drugs [(seq, role, prod_ai, drugname)], expected primary, expected labels)
    ('suicide, single drug, no info', 'bzd_suicide', ['COMPLETED SUICIDE'], [], [('1', 'PS', 'ALPRAZOLAM', None)],
     'none_min', {}),
    ('suicide + co-suspect opioid', 'bzd_suicide', ['COMPLETED SUICIDE'], [],
     [('1', 'PS', 'ALPRAZOLAM', None), ('2', 'SS', 'OXYCODONE HYDROCHLORIDE', None)], 'cat5', {'cat5': 'Opioid'}),
    ('suicide + other benzodiazepine (same class) only', 'bzd_suicide', ['COMPLETED SUICIDE'], [],
     [('1', 'PS', 'ALPRAZOLAM', None), ('2', 'SS', 'DIAZEPAM', None)], 'none_min', {}),
    ('suicide + toxicity to various agents', 'bzd_suicide', ['COMPLETED SUICIDE', 'TOXICITY TO VARIOUS AGENTS'], [],
     [('1', 'PS', 'ALPRAZOLAM', None)], 'cat2', {'cat2': 'Toxicity to various agents / overdose'}),
    ('suicide + depression indication + alcohol', 'bzd_suicide', ['COMPLETED SUICIDE'], [('2', 'DEPRESSION')],
     [('1', 'PS', 'ALPRAZOLAM', None), ('2', 'C', 'SERTRALINE', None), ('3', 'SS', 'ALCOHOL', None)], 'cat1',
     {'cat1': 'Psychiatric disorder (indication)', 'cat3': 'Alcohol', 'cat5': 'Antidepressant'}),
    ('GI bleed + concomitant aspirin', 'fxa_gi', ['GASTROINTESTINAL HAEMORRHAGE'], [('1', 'ATRIAL FIBRILLATION')],
     [('1', 'PS', 'RIVAROXABAN', None), ('2', 'C', 'ASPIRIN', None)], 'cat5', {'cat5': 'Antiplatelet'}),
    ('GI bleed + haemorrhagic shock (same pathway, not competing)', 'fxa_gi',
     ['GASTROINTESTINAL HAEMORRHAGE', 'HAEMORRHAGIC SHOCK'], [('1', 'ATRIAL FIBRILLATION')],
     [('1', 'PS', 'RIVAROXABAN', None)], 'none', {}),
    ('dexamethasone given for COVID-19 pneumonia', 'cs_pneumonia', ['PNEUMONIA'], [('1', 'COVID-19 PNEUMONIA')],
     [('1', 'PS', 'DEXAMETHASONE', None)], 'cat1', {'cat1': 'Drug given for the event / critical illness'}),
    ('fatigue + sepsis', 'tnf_fatigue', ['FATIGUE', 'SEPSIS'], [('1', 'RHEUMATOID ARTHRITIS')],
     [('1', 'PS', 'ADALIMUMAB', None)], 'cat4', {'cat4': 'Sepsis/serious infection'}),
    ('25 suspect drugs -> non-attributable', 'tnf_fatigue', ['FATIGUE', 'SEPSIS'], [],
     [(str(i), 'SS', f'DRUG{i:02d}', None) for i in range(25)], 'mega', {'mega': 'Highly complex multi-drug report'}),
    ('PAH indication', 'pah_dyspnoea', ['DYSPNOEA'], [('1', 'PULMONARY ARTERIAL HYPERTENSION')],
     [('1', 'PS', 'MACITENTAN', None)], 'cat1', {'cat1': 'Pulmonary (arterial) hypertension'}),
    ('arrest + completed suicide + fentanyl', 'bzd_arrest', ['CARDIO-RESPIRATORY ARREST', 'COMPLETED SUICIDE'], [],
     [('1', 'PS', 'ALPRAZOLAM', None), ('2', 'SS', 'FENTANYL', None)], 'cat2',
     {'cat2': 'Suicide / suicide attempt', 'cat5': 'Opioid'}),
    ('neuroleptic malignant syndrome is not cancer', 'tnf_fatigue', ['FATIGUE', 'NEUROLEPTIC MALIGNANT SYNDROME'], [],
     [('1', 'PS', 'ADALIMUMAB', None)], 'none', {}),
]
srows = []
for name, c, pts, ind, drugs, exp_primary, exp_labels in SYNTH:
    res = assess_case(extract_case(pts, ind, drugs), CTX[c])
    ok = res['primary'] == exp_primary and all(v in res[k + '_detail'] for k, v in exp_labels.items())
    srows.append({'test': name, 'expected': exp_primary, 'observed': res['primary'], 'pass': ok,
                  'evidence': ' | '.join(f"{k}: {res[k + '_evidence']}" for k in CATS if res[k])})
synthetic_tests = pd.DataFrame(srows)
print(f"Synthetic cases: {synthetic_tests['pass'].sum()}/{len(synthetic_tests)} passed")
assert synthetic_tests['pass'].all(), synthetic_tests[~synthetic_tests['pass']]
synthetic_tests

# %% [markdown]
# ## 6. Data: the 30 case series and their full FAERS records
# The per-pair Excel case files (exported by the main notebook) list only clinical PTs and suspect drugs; the raw parquet files give *all* PTs (overdose,
# drug abuse …), drugs in any role and indications per drug. Input files are fingerprinted (SHA-256).

# %%
def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for b in iter(lambda: fh.read(chunk), b''):
            h.update(b)
    return h.hexdigest()


raw_files = RAW_FILES
INPUT_HASHES = {os.path.basename(p): sha256_file(p) for p in PAIR_FILES + list(raw_files.values())}
REQUIRED = ['rank', 'ATC_CLASS', 'PT_INDEX', 'PRIMARYID', 'CASEID', 'YEAR', 'AGE_YEARS', 'SEX', 'REPORTER_COUNTRY',
            'OCCP_COD', 'suspect_drugs_in_class']


def load_case_series(mode, files):
    """Return (pairs, cases): one row per pair and one row per case x pair, whatever the input format."""
    if mode == 'long_csv':                      # main notebook: Fig5_30x30_top30_pairs_cases.csv (+ _pairs.csv)
        cases = pd.read_csv(files[0], low_memory=False).rename(columns={'PT': 'PT_INDEX'})
        if len(files) > 1:
            pairs = pd.read_csv(files[1])
        else:
            pairs = (cases.groupby(['rank', 'ATC_CLASS', 'PT_INDEX'])['PRIMARYID'].nunique()
                     .reset_index(name='n_reports').rename(columns={'PT_INDEX': 'PT'}))
    elif mode == 'workbook':                    # main notebook: Fig5_30x30_top30_pairs_cases.xlsx
        xl = pd.ExcelFile(files[0])
        pairs = xl.parse('Summary')
        info = pairs.set_index('rank')
        parts = []
        for sh in xl.sheet_names:
            if sh == 'Summary':
                continue
            r = int(sh[:2])
            c = xl.parse(sh)
            c.insert(0, 'rank', r); c.insert(1, 'ATC_CLASS', info.loc[r, 'ATC_CLASS']); c.insert(2, 'PT_INDEX', info.loc[r, 'PT'])
            parts.append(c)
        cases = pd.concat(parts, ignore_index=True)
    else:                                       # 30 per-pair files (sheets Pair and Cases)
        prs, parts = [], []
        for fpath in files:
            p = pd.read_excel(fpath, sheet_name='Pair').iloc[0]
            c = pd.read_excel(fpath, sheet_name='Cases')
            c.insert(0, 'rank', int(p['rank'])); c.insert(1, 'ATC_CLASS', p['ATC_CLASS']); c.insert(2, 'PT_INDEX', p['PT'])
            prs.append(p.to_dict()); parts.append(c)
        pairs, cases = pd.DataFrame(prs), pd.concat(parts, ignore_index=True)
    missing = [c for c in REQUIRED if c not in cases.columns]
    if missing:
        raise KeyError(f'case series is missing columns {missing}')
    cases['PT_INDEX'] = cases['PT_INDEX'].astype(str).str.upper().str.strip()
    pairs['PT'] = pairs['PT'].astype(str).str.upper().str.strip()
    cases['rank'] = cases['rank'].astype(int); pairs['rank'] = pairs['rank'].astype(int)
    cases['PRIMARYID'] = cases['PRIMARYID'].astype('int64')
    pairs = pairs.sort_values('rank').reset_index(drop=True)
    cases = cases.sort_values(['rank', 'PRIMARYID'], kind='stable').reset_index(drop=True)
    return pairs, cases


pairs, cases = load_case_series(PAIRS_MODE, PAIR_FILES)
assert len(pairs) == 30 and cases['rank'].nunique() == 30, 'expected 30 pairs'
unknown = sorted(set(cases['PT_INDEX']) - set(EVENT_FAMILY))
assert not unknown, f'events without an event family (add them to EVENT_FAMILY): {unknown}'
assert (cases.groupby('rank')['PRIMARYID'].nunique().values == pairs['n_reports'].values).all(), \
    'number of cases per pair differs from n_reports of the case-series summary'
IDS = set(cases['PRIMARYID'].astype(str))


def read_filtered(path, cols):
    parts = []
    for b in pq.ParquetFile(path).iter_batches(batch_size=1_000_000, columns=cols):
        df = b.to_pandas()
        df['PRIMARYID'] = df['PRIMARYID'].astype(str).str.strip()
        parts.append(df[df['PRIMARYID'].isin(IDS)])
    out = pd.concat(parts, ignore_index=True)
    out['PRIMARYID'] = out['PRIMARYID'].astype('int64')
    return out


reac = read_filtered(raw_files['reac'], ['PRIMARYID', 'PT'])
reac['PT'] = reac['PT'].astype(str).str.upper().str.strip()
reac = reac.drop_duplicates()
drug = read_filtered(raw_files['drug'], ['PRIMARYID', 'DRUG_SEQ', 'ROLE_COD', 'DRUGNAME', 'PROD_AI'])
indi = read_filtered(raw_files['indi'], ['PRIMARYID', 'INDI_DRUG_SEQ', 'INDI_PT'])
indi['INDI_PT'] = indi['INDI_PT'].astype(str).str.upper().str.strip()
indi = indi.drop_duplicates()
print(f'{len(pairs)} pairs | {len(cases):,} case-pair rows | {len(IDS):,} distinct ICSRs | '
      f'PT rows {len(reac):,} | drug rows {len(drug):,} | indication rows {len(indi):,}')

# %% [markdown]
# ## 7. Assessment of every case

# %%
pts_by = reac.groupby('PRIMARYID')['PT'].agg(list).to_dict()
indi_by = indi.groupby('PRIMARYID')[['INDI_DRUG_SEQ', 'INDI_PT']].apply(lambda d: list(d.itertuples(index=False, name=None))).to_dict()
drug_by = drug.groupby('PRIMARYID')[['DRUG_SEQ', 'ROLE_COD', 'PROD_AI', 'DRUGNAME']].apply(
    lambda d: list(d.itertuples(index=False, name=None))).to_dict()

FEAT = {pid: extract_case(pts_by.get(pid, []), indi_by.get(pid, []), drug_by.get(pid, []))
        for pid in sorted(cases['PRIMARYID'].unique())}


def split_class_drugs(s):
    if not isinstance(s, str):
        return set()
    return {re.sub(r' \((PS|SS)\)$', '', x.strip()) for x in s.split('; ') if x.strip()}


PAIR_CTX = {}
for r, g in cases.groupby('rank'):
    prods = set().union(*g['suspect_drugs_in_class'].map(split_class_drugs))
    PAIR_CTX[r] = build_pair_context(r, g['ATC_CLASS'].iloc[0], g['PT_INDEX'].iloc[0], prods)
pd.DataFrame([{'rank': r, 'event': c['pt_index'], 'family': c['family'], 'drug lexicon': FAMILIES[c['family']]['drug_lexicon'],
               'class groups (excluded from cat5)': ', '.join(sorted(c['in_groups']))} for r, c in PAIR_CTX.items()])

# %%
classes_of_case = cases.groupby('PRIMARYID')['ATC_CLASS'].agg(set).to_dict()
key = cases[['rank', 'PRIMARYID', 'ATC_CLASS']]


def run_assessment(params=PARAMS, other_drug_roles=None):
    out = []
    for r, pid, cls in key.itertuples(index=False, name=None):
        d = assess_case(FEAT[pid], PAIR_CTX[r], params, other_drug_roles)
        d['rank'], d['PRIMARYID'] = r, pid
        d['also_in_other_class_pair'] = len(classes_of_case[pid] - {cls}) > 0
        out.append(d)
    res = pd.DataFrame(out)
    res['any_alternative'] = res['primary'].isin(['cat1', 'cat2', 'cat3', 'cat4', 'cat5'])
    res['not_attributable'] = res['primary'].isin(['mega', 'cat1', 'cat2', 'cat3', 'cat4', 'cat5'])
    return res


res = run_assessment()
case_out = cases[['rank', 'ATC_CLASS', 'PT_INDEX', 'PRIMARYID', 'CASEID', 'YEAR', 'AGE_YEARS', 'SEX',
                  'REPORTER_COUNTRY', 'OCCP_COD']].merge(res, on=['rank', 'PRIMARYID'], how='left')
case_out['family'] = case_out['rank'].map(lambda r: PAIR_CTX[r]['family'])
case_out['primary_label'] = case_out['primary'].map(CAT_NAME)
print(case_out.shape)
case_out[['rank', 'PRIMARYID', 'primary', 'cat1_evidence', 'cat2_evidence', 'cat5_evidence']].head(5)

# %% [markdown]
# ## 8. Summary per pair and specific explanations

# %%
def summarise(case_out):
    rows, spec_rows = [], []
    for r, g in case_out.groupby('rank'):
        p = pairs.set_index('rank').loc[r]
        n = len(g)
        d = {'rank': r, 'ATC_CLASS': p['ATC_CLASS'], 'PT': p['PT'], 'family': PAIR_CTX[r]['family'], 'n_cases': n}
        for k in ['mega', 'cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'none_min', 'none']:
            d[f'primary_{k}_n'] = int((g['primary'] == k).sum())
            d[f'primary_{k}_pct'] = 100 * d[f'primary_{k}_n'] / n
        for k in CATS:
            d[f'any_{k}_pct'] = 100 * g[k].mean()
        d['pct_clinical_alternative'] = 100 * g['any_alternative'].mean()
        d['pct_not_attributable'] = 100 * g['not_attributable'].mean()
        d['pct_also_other_class_pair'] = 100 * g['also_in_other_class_pair'].mean()
        strong = g['mega'] | g['cat1'] | g['cat2'] | g['cat3'] | g['cat4']
        d['pct_not_attributable_without_otherdrug'] = 100 * strong.mean()
        d['pct_only_otherdrug'] = 100 * (g['cat5'] & ~strong).mean()
        d['pct_minimal_info'] = 100 * (g['primary'] == 'none_min').mean()
        sic = cases.loc[cases['rank'] == r, 'suspect_drugs_in_class'].map(split_class_drugs)
        cnt_drugs = Counter(x for st in sic for x in sorted(st))
        d['top_in_class_drugs'] = ', '.join(k for k, _ in sorted(cnt_drugs.items(), key=lambda kv: (-kv[1], kv[0]))[:3])
        cnt = Counter()
        for k in ['cat1', 'cat2', 'cat3', 'cat4', 'cat5']:
            for s in g[k + '_detail']:
                for lab in sorted({x for x in s.split('; ') if x}):
                    cnt[(k, lab)] += 1
        ordered = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))   # deterministic tie-break
        for (k, lab), v in ordered:
            spec_rows.append({'rank': r, 'category': CAT_NAME[k], 'explanation': lab, 'n': v, 'pct': 100 * v / n})
        d['top_explanations'] = ' | '.join(f'{lab} {100 * v / n:.0f}%' for (k, lab), v in ordered[:4])
        ing = Counter(x for s in g['cat5_ingredients'] for x in sorted({y for y in s.split('; ') if y}))
        d['top_other_drugs'] = ', '.join(f'{k.title()} {100 * v / n:.0f}%'
                                         for k, v in sorted(ing.items(), key=lambda kv: (-kv[1], kv[0]))[:5])
        rows.append(d)
    return pd.DataFrame(rows), pd.DataFrame(spec_rows)


summary, specific = summarise(case_out)
pd.set_option('display.width', 220); pd.set_option('display.max_colwidth', 90)
summary[['rank', 'ATC_CLASS', 'PT', 'n_cases', 'pct_not_attributable', 'pct_clinical_alternative', 'primary_mega_pct',
         'pct_not_attributable_without_otherdrug', 'top_explanations']].round(1)

# %% [markdown]
# ### 8b. Manuscript-ready table (Table S)

# %%
# short display names for long ATC class names (used in tables and figures)
CLASS_SHORT = {
    'PD-1/PD-L1 (Programmed cell death protein 1/death ligand 1) inhibitors': 'PD-1/PD-L1 inhibitors',
    'CD20 (Clusters of Differentiation 20) inhibitors': 'CD20 inhibitors',
    'Tumor necrosis factor alpha (TNF-alpha) inhibitors': 'TNF-\u03b1 inhibitors',
    'Antihypertensives for pulmonary arterial hypertension': 'Antihypertensives for PAH',
    'Diazepines, oxazepines, thiazepines and oxepines': 'Diazepines, oxazepines, thiazepines & oxepines',
    # classes whose ATC name does not describe the drugs involved: ingredients with several level-4 codes were
    # assigned to the first code in alphabetical order (see main notebook, Part 2); descriptive labels are used
    'Corticosteroids for local oral treatment': 'Systemic corticosteroids (A01AC)',
    'Other agents for local oral treatment': 'Aspirin (A01AD)',
    'Opioid anesthetics': 'Fentanyl (N01AH)',
    'Opium alkaloids and derivatives': 'Hydrocodone and codeine (R05DA)',
}
RELABEL_RX = re.compile(r'\([A-Z]\d{2}[A-Z]{2}\)$')


def is_relabelled(atc_class):
    return bool(RELABEL_RX.search(CLASS_SHORT.get(atc_class, atc_class)))

RELABEL_NOTE = ('Class names followed by an ATC code are descriptive labels: ingredients with several ATC level-4 codes were assigned to the first code in '
                'alphabetical order, so the ATC name of this group (e.g. A01AC "Corticosteroids for local oral treatment") '
                'does not describe the drugs it contains.')


def main_explanations(r, k=3):
    sp = specific[(specific['rank'] == r) & (specific['pct'] >= 1)].head(k)
    return '; '.join(f"{e} ({p:.0f}%)" for e, p in zip(sp['explanation'], sp['pct']))


table_s = pd.DataFrame({
    'Rank': summary['rank'],
    'ATC class (level 4)': summary['ATC_CLASS'].map(lambda c: CLASS_SHORT.get(c, c)),
    'Event (MedDRA PT)': summary['PT'].str.capitalize(),
    'Fatal ICSRs, n': summary['n_cases'],
    'Main in-class drugs': summary['top_in_class_drugs'],
    'With \u22651 alternative or contributing explanation, %': summary['pct_not_attributable'].round(1),
    'Clinical alternative explanation, %': summary['pct_clinical_alternative'].round(1),
    'Highly complex report, %': summary['primary_mega_pct'].round(1),
    'Without "other drug" category (S1), %': summary['pct_not_attributable_without_otherdrug'].round(1),
    'Minimal information, %': summary['pct_minimal_info'].round(1),
    'Also counted under another class, %': summary['pct_also_other_class_pair'].round(1),
    'Main explanations': [main_explanations(r) for r in summary['rank']],
})
print(f"Distinct deaths: {case_out['PRIMARYID'].nunique():,} | case-pair rows: {len(case_out):,}")
table_s

# %% [markdown]
# ## 9. Sensitivity analyses
# * **S1** – ignore category `cat5` (other drug with the same risk), the weakest category.
# * **S2** – `cat5` restricted to co-*suspect* drugs (PS/SS), concomitant drugs ignored.
# * **S3** – stricter non-attributable rule: ≥ 30 suspects, or ≥ 15 suspects and ≥ 30 PTs.
# * **S4** – non-attributable rule switched off (clinical rules applied to every report).
# * **S5** – denominator restricted to assessable reports (minimal-information reports excluded).

# %%
sens = summary[['rank', 'ATC_CLASS', 'PT', 'n_cases', 'pct_not_attributable']].rename(columns={'pct_not_attributable': 'main'})
sens['S1_without_otherdrug'] = summary['pct_not_attributable_without_otherdrug']
r2 = run_assessment(other_drug_roles={'PS', 'SS'})
sens['S2_otherdrug_suspects_only'] = r2.groupby('rank')['not_attributable'].mean().values * 100
r3 = run_assessment(params={**PARAMS, 'mega_alone_suspects': 30, 'mega_min_suspects': 15, 'mega_min_pts': 30})
sens['S3_stricter_nonattributable'] = r3.groupby('rank')['not_attributable'].mean().values * 100
r4 = run_assessment(params={**PARAMS, 'mega_alone_suspects': 10 ** 9, 'mega_min_suspects': 10 ** 9})
sens['S4_no_nonattributable_rule'] = r4.groupby('rank')['not_attributable'].mean().values * 100
assessable = case_out.assign(a=case_out['primary'] != 'none_min').groupby('rank').agg(na=('not_attributable', 'sum'), a=('a', 'sum'))
sens['S5_assessable_only'] = (100 * assessable['na'] / assessable['a'].clip(lower=1)).values
sens.round(1)

# %% [markdown]
# ## 10. Supplementary checks
# **10a. Independent recomputation.** Five key percentages are recomputed with plain pandas string matching, without
# the engine, and compared with the engine output (with the non-attributable rule switched off, run S4, so that both
# use all reports). Small differences (< 1 percentage point) come from details of name normalisation.

# %%
def pct_of_pair(r, ids):
    pair_ids = set(cases.loc[cases['rank'] == r, 'PRIMARYID'])
    return 100 * len(pair_ids & set(ids)) / len(pair_ids)


def engine_pct(r, col, label):
    g = r4[r4['rank'] == r]
    return 100 * g[col].str.contains(label, regex=False).mean()


drug_txt = drug['PROD_AI'].fillna(drug['DRUGNAME']).astype(str).str.upper()
pah_rx = r'PULMONARY (?:ARTERIAL )?HYPERTENSION|PORTOPULMONARY'
checks = [
    ('25', 'Anticoagulant co-exposure (any role)', drug.loc[drug_txt.str.contains(
        r'RIVAROXABAN|APIXABAN|EDOXABAN|WARFARIN|ACENOCOUMAROL|PHENPROCOUMON|FLUINDIONE|HEPARIN|ENOXAPARIN|DALTEPARIN|'
        r'TINZAPARIN|NADROPARIN|FONDAPARINUX|DABIGATRAN|BIVALIRUDIN|ARGATROBAN'), 'PRIMARYID'], 'cat5_detail', 'Anticoagulant'),
    ('8', 'Antiplatelet co-exposure (any role)', drug.loc[drug_txt.str.contains(
        r'ASPIRIN|ACETYLSALICYLIC|CLOPIDOGREL|TICAGRELOR|PRASUGREL|TICLOPIDINE|DIPYRIDAMOLE|CILOSTAZOL|VORAPAXAR'),
        'PRIMARYID'], 'cat5_detail', 'Antiplatelet'),
    ('14', 'Pulmonary hypertension (PT or indication)',
     pd.concat([reac.loc[reac['PT'].str.contains(pah_rx), 'PRIMARYID'],
                indi.loc[indi['INDI_PT'].str.contains(pah_rx), 'PRIMARYID']]), 'cat1_detail', 'Pulmonary (arterial) hypertension'),
    ('1', 'Overdose / poisoning PT', reac.loc[reac['PT'].str.contains(
        r'OVERDOSE|POISONING|TOXICITY TO VARIOUS AGENTS|EXPOSURE TO TOXIC AGENT|INTENTIONAL SELF-INJURY|SELF-INJURIOUS|'
        r'DRUG LEVEL (?:INCREASED|ABOVE THERAPEUTIC)') & ~reac['PT'].str.contains('PRESCRIBED OVERDOSE|FOOD POISONING'),
        'PRIMARYID'], 'cat2_detail', 'Toxicity to various agents / overdose'),
    ('1', 'Alcohol (drug field, exact)', drug.loc[drug_txt.str.split('\\', regex=False).map(
        lambda L: any(x.strip() in ('ALCOHOL', 'ETHANOL', 'ETHYL ALCOHOL') for x in L)), 'PRIMARYID'], 'cat3_detail', 'Alcohol'),
]
indep = pd.DataFrame([{'pair': int(r), 'check': name, 'independent %': round(pct_of_pair(int(r), ids), 2),
                       'engine %': round(engine_pct(int(r), col, lab), 2)} for r, name, ids, col, lab in checks])
indep['difference (pp)'] = (indep['engine %'] - indep['independent %']).round(2)
assert (indep['difference (pp)'].abs() < 1.0).all(), indep
indep

# %% [markdown]
# **10b. The non-attributable report cluster.** Characteristics of the reports classified as non-attributable and,
# for the Canadian subset, the similarity of their PT lists (Jaccard index on 3,000 random pairs, fixed seed) compared
# with other Canadian reports – a high similarity is consistent with repeated submissions of the same patients.

# %%
mega_cases = case_out[case_out['primary'] == 'mega'].drop_duplicates('PRIMARYID')
ca = mega_cases[mega_cases['REPORTER_COUNTRY'] == 'CA']
other_ca = case_out[(case_out['primary'] != 'mega') & (case_out['REPORTER_COUNTRY'] == 'CA')].drop_duplicates('PRIMARYID')


def median_jaccard(ids, n=3000, seed=PARAMS['validation_seed']):
    ids = sorted(ids)
    if len(ids) < 2:
        return np.nan
    rng_j = np.random.default_rng(seed)
    sets = {p: set(pts_by.get(p, [])) for p in ids}
    a = rng_j.integers(0, len(ids), n); b = rng_j.integers(0, len(ids), n)
    vals = [len(sets[ids[i]] & sets[ids[j]]) / max(len(sets[ids[i]] | sets[ids[j]]), 1) for i, j in zip(a, b) if i != j]
    return float(np.median(vals))


def top_counts(s, k=5):
    vc = s.value_counts(dropna=False).head(k)
    return '; '.join(f'{("missing" if pd.isna(i) else i)}: {v:,}' for i, v in vc.items())


cluster_tbl = pd.DataFrame([
    ('Distinct non-attributable ICSRs', f'{len(mega_cases):,}'),
    ('Reporter country (top 5)', top_counts(mega_cases['REPORTER_COUNTRY'])),
    ('Canada: n', f'{len(ca):,} ({100 * len(ca) / max(len(mega_cases), 1):.0f}%)'),
    ('Canada: report year', '; '.join(f'{int(y)}: {v:,}' for y, v in ca['YEAR'].value_counts().sort_index().items())),
    ('Canada: sex', top_counts(ca['SEX'])),
    ('Canada: age (top 5 values)', top_counts(ca['AGE_YEARS'])),
    ('Canada: median suspect ingredients / PTs', f"{ca['n_suspect_ingredients'].median():.0f} / {ca['n_PT_all'].median():.0f}"),
    ('Canada: median PT-list Jaccard, non-attributable', f'{median_jaccard(ca["PRIMARYID"]):.2f}'),
    ('Canada: median PT-list Jaccard, other reports', f'{median_jaccard(other_ca["PRIMARYID"]):.2f}'),
], columns=['characteristic', 'value'])
cluster_tbl

# %% [markdown]
# **10c. Deaths counted in more than one pair.** The same death can appear in several pairs (e.g. a multi-drug suicide
# counted under benzodiazepines, SSRIs and opioids). Matrix cell (i, j) = % of the deaths of pair *i* also counted in pair *j*.

# %%
import matplotlib.pyplot as plt

memb = pd.crosstab(cases['PRIMARYID'], cases['rank']).clip(upper=1)
co_counts = memb.T.dot(memb)
n_pair = np.diag(co_counts).astype(float)
arr = co_counts.to_numpy(dtype=float) / n_pair[:, None]
np.fill_diagonal(arr, np.nan)                       # a pair with itself is not shown
shared_pct = pd.DataFrame(arr, index=co_counts.index, columns=co_counts.columns)
n_pairs_per_death = memb.sum(axis=1)
shared_tbl = pd.DataFrame({
    'rank': summary['rank'], 'pair': summary['ATC_CLASS'] + ' -> ' + summary['PT'].str.capitalize(),
    'n deaths': summary['n_cases'],
    '% also in another pair (any)': [100 * (n_pairs_per_death.loc[memb.index[memb[r] == 1]] > 1).mean() for r in summary['rank']],
    '% also under another drug class': summary['pct_also_other_class_pair'],
}).round(1)
print(f'{len(memb):,} distinct deaths; {(n_pairs_per_death > 1).sum():,} ({100 * (n_pairs_per_death > 1).mean():.1f}%) '
      f'are counted in more than one pair; case-pair rows = {int(memb.values.sum()):,}')

fig, ax = plt.subplots(figsize=(8.0, 6.6))
im = ax.imshow(100 * shared_pct.values, cmap='Blues', vmin=0, vmax=100)
ax.set_xticks(range(30)); ax.set_yticks(range(30))
ax.set_xticklabels(shared_pct.columns, fontsize=6); ax.set_yticklabels(
    [textwrap.shorten(f"{r}  {CLASS_SHORT.get(c, c)} \u2192 {p.capitalize()}", 58, placeholder='\u2026')
     for r, c, p in zip(summary['rank'], summary['ATC_CLASS'], summary['PT'])], fontsize=5.5)
ax.set_xlabel('also counted in pair (rank)', fontsize=7)
for s in ax.spines.values():
    s.set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.ax.tick_params(labelsize=6)
cb.set_label('% of the deaths of the row pair', fontsize=7)
ax.set_title('Deaths counted in more than one of the top-30 pairs', fontsize=9, loc='left', fontweight='bold')
fig.tight_layout()
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(OUT_DIR, f'Fig5b_S1_shared_deaths_heatmap.{ext}'), dpi=600, facecolor='white',
                bbox_inches='tight')
plt.show() if IN_COLAB else plt.close(fig)
shared_tbl

# %% [markdown]
# **10d. Composition of each ATC class.** Top in-class suspect products per pair. This flags classes whose ATC name does
# not describe the drugs actually involved, a consequence of assigning each ingredient to its first level-4 ATC code
# (e.g. *Corticosteroids for local oral treatment* (A01AC) = systemic dexamethasone, prednisolone, hydrocortisone;
# *Other agents for local oral treatment* (A01AD) = aspirin; *Platelet aggregation inhibitors* with dyspnoea =
# prostacyclin analogues for PAH).

# %%
rows = []
for r, g in cases.groupby('rank'):
    cnt = Counter(x for s in g['suspect_drugs_in_class'].map(split_class_drugs) for x in sorted(s))
    top = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    rows.append({'rank': r, 'ATC class': g['ATC_CLASS'].iloc[0], 'event': g['PT_INDEX'].iloc[0].capitalize(),
                 'top in-class products (% of cases)': '; '.join(f'{k} {100 * v / len(g):.0f}%' for k, v in top)})
inclass_tbl = pd.DataFrame(rows)
inclass_tbl

# %% [markdown]
# ## 11. Blinded validation sample for manual review
# A stratified random sample (`validation_n_per_pair` cases per pair, fixed seed) is exported as
# * `Fig5b_validation_form.xlsx` – what the reviewer sees: the full structured ICSR, **without** the algorithm's output,
#   and empty columns to fill (`R_alternative` = Y / N / U, `R_categories`, `R_comment`).
# * `Fig5b_validation_key.xlsx` – the algorithm's classification and evidence for the same cases (kept closed until review).
#
# `compute_agreement()` then reports, against the reviewer's judgement, the algorithm's sensitivity, specificity, PPV,
# NPV and κ (agreement between rules and reviewer) with Wilson 95% CIs. In the paper one reviewer assesses the
# sample; a second form can be passed (`form_r2`) to add inter-rater κ.

# %%
rng = np.random.default_rng(PARAMS['validation_seed'])
parts = []
for r, g in case_out.sort_values(['rank', 'PRIMARYID']).groupby('rank'):
    idx = np.sort(rng.choice(len(g), size=min(PARAMS['validation_n_per_pair'], len(g)), replace=False))
    parts.append(g.iloc[idx])
val = pd.concat(parts, ignore_index=True)
val.insert(0, 'review_id', [f'V{i + 1:04d}' for i in range(len(val))])


def drug_list(pid):
    return '; '.join(f'{role}: {product_name(components(a, b)) or b}' for s, role, a, b in
                     sorted(drug_by.get(pid, []), key=lambda x: (x[1] != 'PS', x[1] != 'SS', str(x[0]))))


form = val[['review_id', 'rank', 'ATC_CLASS', 'PT_INDEX', 'PRIMARYID', 'CASEID', 'YEAR', 'AGE_YEARS', 'SEX',
            'REPORTER_COUNTRY', 'OCCP_COD']].copy()
form['all_PTs'] = form['PRIMARYID'].map(lambda p: '; '.join(sorted(set(pts_by.get(p, [])))))
form['indications'] = form['PRIMARYID'].map(lambda p: '; '.join(sorted({f'[{s}] {t}' for s, t in indi_by.get(p, [])})))
form['drugs_role'] = form['PRIMARYID'].map(drug_list)
form['R_alternative (Y/N/U)'] = ''
form['R_categories (1-6, comma-separated)'] = ''
form['R_comment'] = ''
val_key = val[['review_id', 'rank', 'PRIMARYID', 'primary', 'primary_label', 'not_attributable'] +
              [c for k in CATS for c in (k, k + '_detail', k + '_evidence')]]
print(f'Validation sample: {len(form)} cases ({PARAMS["validation_n_per_pair"]} per pair, seed {PARAMS["validation_seed"]})')


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan, np.nan)
    p = k / n
    den = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return (p, c - h, c + h)


def cohen_kappa(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def compute_agreement(form_r1, key_path, form_r2=None, reference_col=None):
    """form_r1/form_r2: filled validation forms (xlsx); key_path: Fig5b_validation_key.xlsx.
    Reference = reviewer 1, or the agreement of reviewers 1 and 2 (disagreements listed for adjudication),
    or an adjudicated column in form_r1 (reference_col, Y/N)."""
    k = pd.read_excel(key_path)
    a = pd.read_excel(form_r1)[['review_id', 'R_alternative (Y/N/U)'] + ([reference_col] if reference_col else [])]
    a = a.rename(columns={'R_alternative (Y/N/U)': 'r1'})
    out = {}
    if form_r2 is not None:
        b = pd.read_excel(form_r2)[['review_id', 'R_alternative (Y/N/U)']].rename(columns={'R_alternative (Y/N/U)': 'r2'})
        a = a.merge(b, on='review_id')
        both = a[a['r1'].isin(['Y', 'N']) & a['r2'].isin(['Y', 'N'])]
        out['inter_rater_kappa'] = cohen_kappa(both['r1'] == 'Y', both['r2'] == 'Y')
        out['inter_rater_agreement'] = (both['r1'] == both['r2']).mean()
        out['to_adjudicate'] = a.loc[a['r1'] != a['r2'], 'review_id'].tolist()
    if reference_col:
        a['ref'] = a[reference_col]
    elif form_r2 is not None:
        a['ref'] = np.where(a['r1'] == a['r2'], a['r1'], 'U')
    else:
        a['ref'] = a['r1']
    m = a.merge(k[['review_id', 'not_attributable']], on='review_id')
    m = m[m['ref'].isin(['Y', 'N'])]
    ref, alg = (m['ref'] == 'Y').values, m['not_attributable'].astype(bool).values
    tp, fp = int((alg & ref).sum()), int((alg & ~ref).sum())
    fn, tn = int((~alg & ref).sum()), int((~alg & ~ref).sum())
    for name, (kk, nn) in {'sensitivity': (tp, tp + fn), 'specificity': (tn, tn + fp),
                           'PPV': (tp, tp + fp), 'NPV': (tn, tn + fn), 'accuracy': (tp + tn, len(m))}.items():
        p, lo, hi = wilson(kk, nn)
        out[name] = f'{p:.3f} ({lo:.3f}-{hi:.3f}) [{kk}/{nn}]'
    out['algorithm_vs_reference_kappa'] = cohen_kappa(alg, ref)
    out['n_assessed'] = len(m)
    return out


# self-test of the agreement statistics on a small known example (kappa = 0.5)
assert abs(cohen_kappa([1, 1, 0, 0], [1, 0, 0, 0]) - 0.5) < 1e-9
assert abs(wilson(8, 10)[0] - 0.8) < 1e-9
print('Agreement functions: self-test passed')

# %% [markdown]
# **How to use the validation sample.** (1) Give `Fig5b_validation_form.xlsx` to the reviewer, who fills column
# `R_alternative (Y/N/U)` (and optionally the categories) without opening the key.
# (2) Upload the filled form and run, for example:
# ```python
# compute_agreement(form_r1='/content/drive/.../form_reviewer.xlsx',
#                   key_path=os.path.join(OUT_DIR, 'Fig5b_validation_key.xlsx'))
# ```
# The output gives the algorithm's sensitivity, specificity, PPV, NPV and κ against the reviewer (Wilson 95% CIs).
# Cases marked U (cannot judge) are excluded from these statistics. With a second reviewer, also pass `form_r2`: the
# output then adds inter-rater κ and the disagreements to adjudicate (record the final judgement in a column such as
# `R_final` and pass `reference_col='R_final'`).

# %% [markdown]
# ## 12. Figures (3 icon-array figures, 10 pairs each)

# %%
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
from matplotlib.collections import PatchCollection

plt.rcParams.update({'font.family': 'DejaVu Sans', 'figure.dpi': 150, 'savefig.dpi': 600,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': False})
# categorical palette validated for colour-vision deficiency; greys = no explanation found
COL = {'cat1': '#2a78d6', 'cat2': '#eb6834', 'cat3': '#1baf7a', 'cat4': '#eda100', 'cat5': '#e87ba4',
       'mega': '#6250d6', 'none_min': '#dcdbd6', 'none': '#9a9993'}
SHORT = {'cat1': 'Underlying disease / indication', 'cat2': 'Suicide, overdose or poisoning',
         'cat3': 'Alcohol, illicit drug or toxin', 'cat4': 'Competing fatal condition',
         'cat5': 'Other drug with the same risk', 'mega': 'Highly complex report',
         'none_min': 'None found - minimal information', 'none': 'None found'}
ICON_ORDER = ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'mega', 'none_min', 'none']
TXT, TXT2, MUTED, TRACK = '#0b0b0b', '#52514e', '#8a8984', '#ecebe7'
LABEL_SHORT = {
    'Toxicity to various agents / overdose': 'Multi-drug toxicity/overdose',
    'Drug taken as the means (indication)': 'Drug taken to self-harm',
    'Drug given for the event / critical illness': 'Drug given for the event itself',
    'Cancer progression (the event itself)': 'Underlying cancer (event = progression)',
    'Pulmonary (arterial) hypertension': 'Pulmonary hypertension',
    'Solid/unspecified cancer': 'Cancer', 'Haematological malignancy': 'Haematological cancer',
    'Psychiatric disorder (indication)': 'Psychiatric disorder', 'IPF / interstitial lung disease': 'IPF/ILD',
    'Substance misuse/dependence': 'Substance misuse', 'Suicide / suicide attempt': 'Suicide reported',
}
OTHER_DRUG_LABEL = {'Immunosuppressant/biologic': 'other immunosuppressant', 'Chemotherapy/antineoplastic': 'chemotherapy',
                    'Systemic corticosteroid': 'corticosteroid'}
BAR_LABEL = {'cat1': 'Underlying disease', 'cat2': 'Suicide/overdose', 'cat3': 'Alcohol/illicit/toxin',
             'cat4': 'Competing condition', 'cat5': 'Other drug, same risk', 'mega': 'Highly complex report'}
KEEP_CASE = {'NSAID', 'SSRI/SNRI'}


def largest_remainder(pcts, total=100):
    raw = np.array(pcts, dtype=float)
    base = np.floor(raw).astype(int)
    order = np.argsort(-(raw - base))
    base[order[:total - base.sum()]] += 1
    return base


def person(x, y, s):
    head = Circle((x + 0.5 * s, y + 0.27 * s), 0.16 * s)
    body = FancyBboxPatch((x + 0.22 * s, y + 0.47 * s), 0.56 * s, 0.45 * s, boxstyle=f'round,pad=0,rounding_size={0.2 * s}')
    return [head, body]


def spec_text(cat, lab, pct):
    if cat == 'cat5':
        w = OTHER_DRUG_LABEL.get(lab, lab)
        t = f"{w if w in KEEP_CASE else w[0].lower() + w[1:]} co-exposure"
    else:
        t = LABEL_SHORT.get(lab, lab)
    return f"{t[0].upper() + t[1:]} {pct:.0f}%"


def draw_panel(ax, srow, W, H):
    ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
    r = int(srow['rank'])
    title = f"{CLASS_SHORT.get(srow['ATC_CLASS'], srow['ATC_CLASS'])} \u2192 {srow['PT'].capitalize()}"
    ax.text(0, 0.0, f'{r}', fontsize=8.5, fontweight='bold', color=TXT, va='top')
    tl = textwrap.wrap(title, 50)[:2]
    for i, ln in enumerate(tl):
        ax.text(0.2, i * 0.13, ln, fontsize=7.2, fontweight='bold', color=TXT, va='top')
    sub = f"n = {int(srow['n_cases']):,} fatal ICSRs \u00b7 {srow['top_in_class_drugs'].lower()}"
    ax.text(0.2, 0.01 + 0.13 * len(tl), textwrap.shorten(sub, 80, placeholder='\u2026'), fontsize=5.8, color=TXT2, va='top')
    top, side = 0.45, 1.0
    cell = side / 10
    counts = largest_remainder([srow[f'primary_{k}_pct'] for k in ICON_ORDER])
    seq = [k for k, c in zip(ICON_ORDER, counts) for _ in range(c)]
    patches, colors = [], []
    for i, k in enumerate(seq):
        rr, cc = divmod(i, 10)
        for pch in person(cc * cell, top + rr * cell, cell):
            patches.append(pch); colors.append(COL[k])
    ax.add_collection(PatchCollection(patches, facecolors=colors, edgecolors='none'))
    xr = side + 0.17
    ax.text(xr, top - 0.04, f"{srow['pct_not_attributable']:.0f}%", fontsize=16, fontweight='bold', color=TXT, va='top')
    ax.text(xr, top + 0.19, 'of deaths with \u22651 alternative or\ncontributing explanation', fontsize=5.8,
            color=TXT2, va='top', linespacing=1.05)
    ax.text(xr, top + 0.375, f"excluding other drug {srow['pct_not_attributable_without_otherdrug']:.0f}% \u00b7 "
            f"highly complex report {srow['primary_mega_pct']:.0f}%", fontsize=5.4, color=MUTED, va='top')
    by, bh, gap = top + 0.5, 0.05, 0.031
    bx = xr + 0.98
    bw = W - bx - 0.27
    for j, k in enumerate(['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'mega']):
        yy = by + j * (bh + gap)
        v = srow[f'any_{k}_pct']
        ax.text(xr, yy + bh / 2, BAR_LABEL[k], fontsize=5.4, color=TXT2, va='center')
        ax.add_patch(FancyBboxPatch((bx, yy), bw, bh, boxstyle=f'round,pad=0,rounding_size={bh / 2}', facecolor=TRACK, edgecolor='none'))
        if v >= 0.5:
            ax.add_patch(FancyBboxPatch((bx, yy), max(bw * v / 100, bh), bh, boxstyle=f'round,pad=0,rounding_size={bh / 2}',
                                        facecolor=COL[k], edgecolor='none'))
        ax.text(bx + bw + 0.04, yy + bh / 2, f'{v:.0f}%', fontsize=5.4, color=TXT, va='center')
    spec = specific[(specific['rank'] == r) & (specific['pct'] >= 1)].head(3)
    inv = {v: k for k, v in CAT_NAME.items()}
    txt = '; '.join(spec_text(inv[c], e, p) for c, e, p in zip(spec['category'], spec['explanation'], spec['pct']))
    yb = top + side + 0.05
    wrapped = textwrap.wrap('Main explanations: ' + txt, 80)[:2]
    for i, ln in enumerate(wrapped):
        ax.text(0, yb + i * 0.1, ln, fontsize=5.6, color=TXT, va='top')
    ax.text(0, yb + 0.2, f"{srow['pct_also_other_class_pair']:.0f}% of these deaths are also counted under another drug "
            f"class among the 30 combinations", fontsize=5.4, color=MUTED, va='top', style='italic')


def make_figure(ranks, fname, part):
    ml, mr, mt, mb, gx, gy, pw, ph = 0.3, 0.2, 0.92, 0.62, 0.3, 0.13, 3.35, 1.80
    FW, FH = ml + mr + gx + 2 * pw, mt + mb + 4 * gy + 5 * ph
    fig = plt.figure(figsize=(FW, FH))
    fig.text(ml / FW, 1 - 0.1 / FH, f'Alternative explanations for death: ATC class\u2013event combinations {part}',
             fontsize=9, fontweight='bold', color=TXT, va='top')
    sub = ('Each icon = 1% of the fatal ICSRs of the combination, coloured by the first applicable explanation (hierarchy: '
           'highly complex report > underlying disease > suicide/overdose > alcohol/illicit > competing condition > '
           'other drug). Bars: % of ICSRs with each explanation (not mutually exclusive).')
    fig.text(ml / FW, 1 - 0.3 / FH, '\n'.join(textwrap.wrap(sub, 160)), fontsize=5.9, color=TXT2, va='top')
    lax = fig.add_axes([ml / FW, 1 - 0.86 / FH, (FW - ml - mr) / FW, 0.36 / FH]); lax.axis('off')
    lax.set_xlim(0, 4); lax.set_ylim(2, 0)
    for i, k in enumerate(ICON_ORDER):
        cx, cy = (i % 4) * 1.0, (i // 4) * 1.0
        lax.add_patch(Rectangle((cx, cy + 0.2), 0.045, 0.6, facecolor=COL[k], edgecolor='none'))
        lax.text(cx + 0.075, cy + 0.5, SHORT[k], fontsize=6.3, color=TXT, va='center')
    for i, r in enumerate(ranks):
        c, rr = i % 2, i // 2
        ax = fig.add_axes([(ml + c * (pw + gx)) / FW, 1 - (mt + rr * (ph + gy) + ph) / FH, pw / FW, ph / FH])
        draw_panel(ax, summary[summary['rank'] == r].iloc[0], pw, ph)
    foot = ('Explanations were derived from structured ICSR fields only (MedDRA PTs, indications, drugs in any role) with '
            f'pre-specified rules (rule set v{RULESET_VERSION}, SHA-256 {RULESET_SHA256[:12]}; see '
            'Supplementary Data S1). Highly complex report: \u226520 suspect ingredients, or \u226510 '
            'suspects and \u226520 PTs. Other drug with the same risk: co-suspect or concomitant drug of another ATC-like group '
            'with a recognised risk for the event. Minimal information: index PT only and no informative indication. '
            'FAERS 2015\u2013Q1 2026, one version per CASEID.')
    if any(is_relabelled(c) for c in summary.loc[summary['rank'].isin(ranks), 'ATC_CLASS']):
        foot += ' ' + RELABEL_NOTE
    fig.text(ml / FW, (mb - 0.1) / FH, '\n'.join(textwrap.wrap(foot, 172)), fontsize=5.2, color=MUTED, va='top')
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT_DIR, f'{fname}.{ext}'), facecolor='white')
    fig.savefig(os.path.join(OUT_DIR, f'{fname}.jpg'), facecolor='white', dpi=600,
                pil_kwargs={'quality': 88, 'optimize': True, 'progressive': True})
    plt.close(fig)


for a, b in [(1, 10), (11, 20), (21, 30)]:
    make_figure(list(range(a, b + 1)), f'Fig5b_alternative_causes_pairs{a:02d}-{b:02d}', f'{a}\u2013{b}')
print('Figures saved in', OUT_DIR, '(PNG 600 dpi + vector PDF)')
try:
    from IPython.display import display, Image
    for a, b in [(1, 10), (11, 20), (21, 30)]:
        display(Image(filename=os.path.join(OUT_DIR, f'Fig5b_alternative_causes_pairs{a:02d}-{b:02d}.png'), width=950))
except Exception:
    pass

# %% [markdown]
# ### 12b. Compact summary figure (main text)
# One row per combination: % of fatal ICSRs with at least one alternative or contributing explanation, with all
# categories (filled) and without the category "other drug with the same risk" (open; sensitivity analysis S1).
# † = the index event is disease progression, so the underlying malignancy is found by construction.

# %%
def make_dotplot(fname='Fig5b_main_dotplot'):
    BLUE, ORANGE, LINE = '#2a78d6', '#eb6834', '#c9c8c3'
    d = summary.sort_values('rank')
    n = len(d)
    fig, ax = plt.subplots(figsize=(7.6, 0.25 * n + 1.35))
    ys = np.arange(n)
    for y, (_, rw) in zip(ys, d.iterrows()):
        a, b = rw['pct_not_attributable'], rw['pct_not_attributable_without_otherdrug']
        ax.plot([b, a], [y, y], color=LINE, lw=1.6, zorder=1, solid_capstyle='round')
    ax.scatter(d['pct_not_attributable'], ys, s=34, color=BLUE, zorder=3, label='All categories',
               edgecolors='white', linewidths=1.2)
    ax.scatter(d['pct_not_attributable_without_otherdrug'], ys, s=30, facecolors='white', edgecolors=ORANGE,
               linewidths=1.6, zorder=4, label='Without \u201cother drug with the same risk\u201d (S1)')
    labels = []
    for _, rw in d.iterrows():
        dag = '\u2020' if 'PROGRESSION' in rw['PT'] else ''
        cls = CLASS_SHORT.get(rw['ATC_CLASS'], rw['ATC_CLASS']).replace('Diazepines, oxazepines, thiazepines & oxepines',
                                                                         'Diazepines, oxazepines, thiazepines, oxepines')
        labels.append(f"{int(rw['rank'])}. {cls} \u2192 {rw['PT'].capitalize()}{dag}")
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=6.6, color=TXT)
    for y, nn in zip(ys, d['n_cases']):
        ax.text(104, y, f'{int(nn):,}', fontsize=6.4, color=TXT2, va='center', ha='left')
    ax.text(104, -0.75, 'n', fontsize=6.6, color=TXT2, va='center', ha='left', fontweight='bold')
    ax.set_ylim(n - 0.4, -0.8)
    ax.set_xlim(0, 103)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xticklabels([f'{v}%' for v in range(0, 101, 20)], fontsize=7, color=TXT2)
    ax.set_xlabel('Fatal ICSRs with at least one alternative or contributing explanation', fontsize=7.5, color=TXT)
    ax.xaxis.grid(True, color='#ecebe7', lw=0.6); ax.set_axisbelow(True)
    for sp in ('left', 'top', 'right'):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis='y', length=0)
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=7, handletextpad=0.3,
              columnspacing=1.4)
    note = ('Where only one marker is visible, the two values coincide. '
            '\u2020 Index event = disease progression: the underlying malignancy is identified by construction. '
            + (RELABEL_NOTE if any(is_relabelled(c) for c in d['ATC_CLASS']) else ''))
    fig.text(0.01, 0.005, '\n'.join(textwrap.wrap(note, 150)), fontsize=5.6, color=MUTED, va='bottom')
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT_DIR, f'{fname}.{ext}'), facecolor='white', dpi=600)
    fig.savefig(os.path.join(OUT_DIR, f'{fname}.jpg'), facecolor='white', dpi=600,
                pil_kwargs={'quality': 88, 'optimize': True, 'progressive': True})
    plt.close(fig)


make_dotplot()
print('Compact figure saved:', os.path.join(OUT_DIR, 'Fig5b_main_dotplot.png'))
# %% [markdown]
# ## 13. Export results, audit trail and run log

# %%
rules_tbl = pd.DataFrame(RULES)
def families_using(rid):
    if rid.startswith(('S', 'A', 'X')):
        return 'all'
    if rid == 'U02_HAEM_MALIGNANCY':
        return 'sub-classification of U01'
    return ', '.join(f for f, c in FAMILIES.items() if rid in c['competing'] or rid == c['event_indication_rule']
                     or any(rid in (CAT1_COMPONENTS.get(x) or []) for x in c['cat1']))


rules_tbl['families'] = rules_tbl['id'].map(families_using)
lex_tbl = pd.DataFrame([{'lexicon': lex, 'group': g, 'display': s['display'], 'stems': ', '.join(s['stems'])}
                        for lex, groups in DRUG_LEXICONS.items() for g, s in groups.items()])
fam_tbl = pd.DataFrame([{'family': f, 'events': ', '.join(e for e, ff in EVENT_FAMILY.items() if ff == f),
                         'underlying disease components': ', '.join(c['cat1']),
                         'competing conditions': ', '.join(c['competing']), 'drug lexicon (cat5)': c['drug_lexicon'],
                         'event = indication rule': c['event_indication_rule'], 'note': c['note']}
                        for f, c in FAMILIES.items()])
readme = pd.DataFrame({'item': ['Rule set version', 'Rule set SHA-256', 'Run (UTC)', 'Parameters', 'Hierarchy (icon colour)',
                                'Unit of analysis', 'Evidence columns'],
                       'value': [RULESET_VERSION, RULESET_SHA256, RUN_STARTED, json.dumps(PARAMS),
                                 ' > '.join(PRIMARY_ORDER) + ' > none_min > none',
                                 'one fatal ICSR within one drug class-event pair (a death can appear in several pairs)',
                                 '<category>_evidence = exact PT / indication / drug (role) that triggered the category']})

summary_path = os.path.join(OUT_DIR, 'Fig5b_alternative_causes_summary.csv')
summary.round(4).to_csv(summary_path, index=False)
table_s.to_csv(os.path.join(OUT_DIR, 'Fig5b_TableS_manuscript.csv'), index=False)
case_out.to_csv(os.path.join(OUT_DIR, 'Fig5b_alternative_causes_cases_evidence.csv.gz'), index=False, compression='gzip')
with pd.ExcelWriter(os.path.join(OUT_DIR, 'Fig5b_alternative_causes_reproducible.xlsx'), engine='openpyxl') as xw:
    readme.to_excel(xw, sheet_name='README', index=False)
    rules_tbl.to_excel(xw, sheet_name='Rules', index=False)
    lex_tbl.to_excel(xw, sheet_name='Drug lexicons', index=False)
    fam_tbl.to_excel(xw, sheet_name='Event families', index=False)
    pd.concat([rule_tests.assign(kind='rule control'), synthetic_tests.assign(kind='synthetic case')]).to_excel(
        xw, sheet_name='Tests', index=False)
    summary.round(2).to_excel(xw, sheet_name='Summary', index=False)
    specific.round(2).to_excel(xw, sheet_name='Specific explanations', index=False)
    sens.round(2).to_excel(xw, sheet_name='Sensitivity', index=False)
    table_s.to_excel(xw, sheet_name='Table S (manuscript)', index=False)
    indep.to_excel(xw, sheet_name='Independent check', index=False)
    cluster_tbl.to_excel(xw, sheet_name='Complex-report cluster', index=False)
    shared_tbl.to_excel(xw, sheet_name='Shared deaths', index=False)
    pd.DataFrame(100 * shared_pct).round(1).rename_axis('pair \\ also in pair').to_excel(xw, sheet_name='Shared deaths matrix')
    inclass_tbl.to_excel(xw, sheet_name='In-class drugs', index=False)
    case_out.to_excel(xw, sheet_name='Cases + evidence', index=False)
with pd.ExcelWriter(os.path.join(OUT_DIR, 'Fig5b_validation_form.xlsx'), engine='openpyxl') as xw:
    pd.DataFrame({'Instructions': [
        'For each ICSR decide whether the report documents an explanation for the death other than the drug class -> event pair.',
        'R_alternative: Y = yes, N = no, U = cannot judge.',
        'R_categories: 1 underlying disease/indication, 2 suicide/overdose/poisoning, 3 alcohol/illicit/toxin, '
        '4 competing fatal condition, 5 other drug with the same risk, 6 highly complex report.',
        'Do not open Fig5b_validation_key.xlsx before finishing the review.']}).to_excel(
        xw, sheet_name='Instructions', index=False)
    form.to_excel(xw, sheet_name='Review', index=False)
val_key.to_excel(os.path.join(OUT_DIR, 'Fig5b_validation_key.xlsx'), index=False)

RUN_LOG = {'run_started_utc': RUN_STARTED, 'ruleset_version': RULESET_VERSION, 'ruleset_sha256': RULESET_SHA256,
           'params': PARAMS, 'python': platform.python_version(), 'pandas': pd.__version__, 'numpy': np.__version__,
           'pyarrow': pyarrow.__version__, 'n_pairs': int(len(pairs)), 'n_case_pair_rows': int(len(case_out)),
           'n_distinct_icsrs': int(case_out['PRIMARYID'].nunique()),
           'tests': {'rule_controls': f"{rule_tests['pass'].sum()}/{len(rule_tests)}",
                     'synthetic_cases': f"{synthetic_tests['pass'].sum()}/{len(synthetic_tests)}"},
           'input_sha256': INPUT_HASHES, 'summary_sha256': sha256_file(summary_path),
           'outputs': sorted(os.listdir(OUT_DIR))}
json.dump(RUN_LOG, open(os.path.join(OUT_DIR, 'Fig5b_run_log.json'), 'w'), indent=2)
print('Outputs written to', OUT_DIR)
print('summary SHA-256', RUN_LOG['summary_sha256'][:16], '…')

# %% [markdown]
# ## 14. Check against the published results
# The four headline percentages of every pair are compared with the published values (embedded below).
# With the default parameters they must match to 0.01 percentage points; if you changed parameters, differences are
# expected and are only reported. Optionally, `REFERENCE_SUMMARY` compares every numeric column with an earlier run.

# %%
PUBLISHED = {
    'pct_not_attributable': {1: 97.27, 2: 100.0, 3: 91.78, 4: 96.81, 5: 95.76, 6: 95.45, 7: 95.49, 8: 62.46, 9: 96.98, 10: 98.37, 11: 100.0, 12: 98.0, 13: 96.04, 14: 95.88, 15: 78.91, 16: 99.15, 17: 96.93, 18: 97.66, 19: 97.45, 20: 94.28, 21: 97.24, 22: 97.74, 23: 96.7, 24: 94.97, 25: 99.12, 26: 99.73, 27: 93.27, 28: 92.58, 29: 96.88, 30: 98.34},
    'pct_clinical_alternative': {1: 96.94, 2: 99.8, 3: 91.63, 4: 96.64, 5: 95.4, 6: 95.19, 7: 95.27, 8: 62.46, 9: 67.73, 10: 43.78, 11: 99.97, 12: 76.56, 13: 60.35, 14: 95.79, 15: 32.62, 16: 98.47, 17: 94.97, 18: 52.32, 19: 50.24, 20: 88.53, 21: 8.97, 22: 16.91, 23: 22.78, 24: 12.27, 25: 99.05, 26: 97.99, 27: 15.1, 28: 83.48, 29: 96.84, 30: 9.52},
    'primary_mega_pct': {1: 0.34, 2: 0.2, 3: 0.15, 4: 0.17, 5: 0.35, 6: 0.26, 7: 0.23, 8: 0.0, 9: 29.25, 10: 54.59, 11: 0.03, 12: 21.44, 13: 35.7, 14: 0.09, 15: 46.29, 16: 0.69, 17: 1.96, 18: 45.34, 19: 47.21, 20: 5.75, 21: 88.27, 22: 80.83, 23: 73.92, 24: 82.69, 25: 0.08, 26: 1.74, 27: 78.17, 28: 9.11, 29: 0.04, 30: 88.82},
    'pct_not_attributable_without_otherdrug': {1: 49.81, 2: 100.0, 3: 52.39, 4: 58.89, 5: 55.76, 6: 54.57, 7: 60.18, 8: 15.26, 9: 89.14, 10: 98.37, 11: 100.0, 12: 93.77, 13: 84.09, 14: 95.88, 15: 66.93, 16: 84.75, 17: 96.93, 18: 92.65, 19: 85.93, 20: 81.41, 21: 97.24, 22: 97.74, 23: 96.7, 24: 94.97, 25: 15.89, 26: 90.6, 27: 93.27, 28: 79.4, 29: 96.88, 30: 98.34},
}
cur = summary.set_index('rank')
cmp_rows = [{'rank': r, 'measure': m, 'published': v, 'this run': round(float(cur.loc[r, m]), 2)}
            for m, d in PUBLISHED.items() for r, v in d.items()]
cmp = pd.DataFrame(cmp_rows)
cmp['difference'] = (cmp['this run'] - cmp['published']).round(2)
n_diff = int((cmp['difference'].abs() > 0.01).sum())
if PARAMS == DEFAULT_PARAMS:
    assert n_diff == 0, cmp[cmp['difference'].abs() > 0.01]
    print(f'All {len(cmp)} published values reproduced exactly (tolerance 0.01 percentage points).')
else:
    print(f'Parameters differ from the published analysis: {n_diff} of {len(cmp)} values differ.')
    print(cmp[cmp['difference'].abs() > 0.01].to_string(index=False))

if REFERENCE_SUMMARY and os.path.exists(REFERENCE_SUMMARY):
    ref = pd.read_csv(REFERENCE_SUMMARY).set_index('rank').sort_index()
    num = [c for c in ref.columns if c in cur.columns and pd.api.types.is_numeric_dtype(ref[c])]
    diff = (ref[num].round(2) - cur.sort_index()[num].round(2)).abs().max().max()
    print(f'Compared {len(num)} numeric columns with {os.path.basename(REFERENCE_SUMMARY)}: max difference = {diff:.4f}')

# %% [markdown]
# ## 15. Download all outputs (Colab)

# %%
zip_base = os.path.join(tempfile.gettempdir(), 'Fig5b_alternative_causes_outputs')
zip_path = shutil.make_archive(zip_base, 'zip', OUT_DIR)
print(f'{len(os.listdir(OUT_DIR))} files in {OUT_DIR}; archive {os.path.getsize(zip_path) / 2**20:.1f} MB')
for f in sorted(os.listdir(OUT_DIR)):
    print(f'  {f:<60s} {os.path.getsize(os.path.join(OUT_DIR, f)) / 2**20:7.2f} MB')
if IN_COLAB and DOWNLOAD_ZIP_AT_END:
    from google.colab import files
    files.download(zip_path)
