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
# # 03. Alternative explanations for death in all fatal reports (case level)
#
# **Companion notebook to:** *Alternative explanations for death in 1.3 million fatal reports to the FDA Adverse Event
# Reporting System, 2015–2026* (Section 3.3, Figure 3, Supplementary Tables S5 and S6, validation statistics).
#
# Every one of the 1,332,500 fatal cases is assessed with the rules of notebook 02 (read from
# `scripts/02_alternative_explanations.py`, so both notebooks use one rule set) and allocated to **one** of seven
# categories by the hierarchy
#
# highly complex report > underlying disease > suicide, overdose or poisoning > alcohol, illicit drug or toxin >
# competing fatal condition > other drugs with the same risk > none documented.
#
# The main measure is the share of deaths with at least one explanation other than another drug (categories 1–4).
#
# ### Case-level adaptations (Supplementary Table S5)
# * No index drug or event exists at case level, so a **competing condition** is not counted when a drug reported in any
#   role carries a recognised risk of it (infections → immunosuppressive lexicon; haemorrhage → bleeding lexicon;
#   ischaemic heart disease, heart failure, ischaemic stroke, pulmonary embolism → cardiovascular-risk list below).
#   Respiratory failure, organ failure and other acute events (C08, C10, C12) are not used.
# * **Other drugs with the same risk**: drugs of ≥2 different pharmacological groups of the lexicon that matches the
#   reported events (CNS, bleeding, immunosuppressive), at least one suspected.
# * **Underlying disease**: U01–U12; U13 (psychiatric indication) only with a suicide or self-harm PT; U14–U16 not used.
#
# ### Inputs
# Checkpoints written by notebook 01 (`work/checkpoints/`): `demo_dedup.parquet`, `reac_dedup.parquet`,
# `indi_dedup.parquet`, `drug_ai.parquet`, `pid_atc.parquet`, `case_setting.parquet`.
# Validation: the reviewer's completed form and the answer key (`validation/validation_form_completed.xlsx`,
# `validation/validation_key.xlsx`; the key is also written by notebook 02).
#
# ### Outputs (`work/outputs/case_level/`)
# | File | Paper |
# |---|---|
# | `Figure3_case_level.jpg` (600 dpi) | Figure 3 |
# | `category_summary.csv`, `explanations_by_category.csv`, `other_drug_group_pairs.csv`, `no_alternative_profile.csv` | Section 3.3, Figure 3 |
# | `sensitivity_analyses.csv`, `categories_by_class_top30.csv` | Supplementary Table S6 |
# | `case_level_rules.csv` | Supplementary Table S5 |
# | `case_level_allocation.parquet` | category of every case (PRIMARYID, CASEID) |
# | `key_numbers.json` | numbers quoted in the text |
# | `validation_summary.json`, `validation_crosstab.csv`, `validation_category_agreement.csv`, `validation_discordant.csv` | validation of the rules (Section 3.5) |
#
# Runtime ≈ 3 min; peak RAM ≈ 5 GB.

# %%
import os, sys, re, json, html, hashlib, datetime
from functools import lru_cache
from collections import Counter, defaultdict
import numpy as np
import pandas as pd

REPO_DIR = os.environ.get('REPO_DIR', os.path.dirname(os.getcwd()) if os.path.basename(os.getcwd()) in ('notebooks', 'scripts')
                          else os.getcwd())
CKPT_DIR = os.environ.get('CKPT_DIR', os.path.join(REPO_DIR, 'work', 'checkpoints'))
OUT_DIR = os.environ.get('OUT_DIR', os.path.join(REPO_DIR, 'work', 'outputs', 'case_level'))
RULES_SCRIPT = os.path.join(REPO_DIR, 'scripts', '02_alternative_explanations.py')
VALIDATION_KEY = os.environ.get('VALIDATION_KEY', os.path.join(REPO_DIR, 'validation', 'validation_key.xlsx'))
VALIDATION_FORM = os.environ.get('VALIDATION_FORM', os.path.join(REPO_DIR, 'validation', 'validation_form_completed.xlsx'))
os.makedirs(OUT_DIR, exist_ok=True)
print('checkpoints:', CKPT_DIR, '| outputs:', OUT_DIR)

# %% [markdown]
# ## 1. Rule set (identical to notebook 02)
# The rule definitions, drug lexicons and helper functions are executed from the notebook-02 script, from
# `def rule(` up to the unit tests; the SHA-256 fingerprint must match the published rule set.

# %%
src = open(RULES_SCRIPT, encoding='utf-8').read().splitlines()
start = next(i for i, l in enumerate(src) if l.startswith('def rule('))
stop = next(i for i, l in enumerate(src) if l.startswith('RULE_TESTS = {'))
stop = max(i for i in range(start, stop) if src[i].startswith('# %% [markdown]'))
RULESET_VERSION = '1.0'
PARAMS = {'mega_alone_suspects': 20, 'mega_min_suspects': 10, 'mega_min_pts': 20,
          'validation_n_per_pair': 10, 'validation_seed': 20261118}
exec('\n'.join(src[start:stop]), globals())
assert RULESET_SHA256.startswith('7a709f75'), 'rule set differs from the published one'

# %% [markdown]
# ## 2. Data

# %%
demo = pd.read_parquet(os.path.join(CKPT_DIR, 'demo_dedup.parquet'))
reac = pd.read_parquet(os.path.join(CKPT_DIR, 'reac_dedup.parquet'))
indi = pd.read_parquet(os.path.join(CKPT_DIR, 'indi_dedup.parquet'))
drug = pd.read_parquet(os.path.join(CKPT_DIR, 'drug_ai.parquet'))
PIDS = pd.Index(demo['PRIMARYID'].astype(str)); N = len(PIDS)
for d in (reac, indi, drug):
    d['pid'] = PIDS.get_indexer(d['PRIMARYID'].astype(str))
    assert (d['pid'] >= 0).all()
print(f'{N:,} fatal cases')

# %% [markdown]
# ## 3. Flags per PT and per indication (bit masks), combined per case

# %%
PT_FEATS = {'U01': 'U01_MALIGNANCY', 'U03': 'U03_TRANSPLANT_HIV', 'U04': 'U04_HLH', 'U05': 'U05_PULMONARY_HYPERTENSION',
            'U07': 'U07_ILD_PT', 'U08': 'U08_COPD', 'U09': 'U09_LIVER_CIRRHOSIS', 'U10': 'U10_ESRD',
            'S01': 'S01_POISONING_PT', 'S02': 'S02_SUICIDE_PT', 'A04': 'A04_SUBSTANCE_MISUSE_PT',
            'C01': 'C01_SEPSIS', 'C02': 'C02_PNEUMONIA', 'C03': 'C03_COVID19', 'C04': 'C04_ISCHAEMIC_HEART',
            'C05': 'C05_HEART_FAILURE', 'C06': 'C06_STROKE', 'C07': 'C07_PULMONARY_EMBOLISM',
            'C09': 'C09_MAJOR_HAEMORRHAGE', 'C11': 'C11_INJURY_EXTERNAL', 'X02': 'X02_NONCLINICAL_PT'}
SELFHARM_RX = (r'^(COMPLETED SUICIDE|SUICIDE ATTEMPT|SUSPECTED SUICIDE|SUICIDAL BEHAVIOUR|INTENTIONAL SELF-INJURY|'
               r'SELF-INJURIOUS BEHAVIOUR|INTENTIONAL OVERDOSE)$')
EXTRA_RX = {
    'U02': re.compile(RULE['U02_HAEM_MALIGNANCY']['include']),
    'C06H': re.compile(r'HAEMORRHAGIC STROKE|CEREBRAL HAEMORRHAGE|SUBARACHNOID HAEMORRHAGE|INTRACRANIAL HAEMORRHAGE'),
    'SUBDURAL': re.compile(r'SUBDURAL HAEMATOMA'),
    'FAM_CNS': re.compile(r'^(COMPLETED SUICIDE|SUICIDE ATTEMPT|SUSPECTED SUICIDE|SUICIDAL BEHAVIOUR|INTENTIONAL SELF-INJURY|'
                          r'SELF-INJURIOUS BEHAVIOUR|INTENTIONAL OVERDOSE|CARDIAC ARREST|CARDIO-RESPIRATORY ARREST|'
                          r'RESPIRATORY ARREST|RESPIRATORY DEPRESSION)$'),
    'FAM_BLEED': re.compile(r'HAEMORRHAG|MELAENA|HAEMATEMESIS|HAEMATOCHEZIA|HAEMOPTYSIS|HAEMATOMA|HAEMOTHORAX'),
    'FAM_IMMUNO': re.compile(r'SEPSIS|SEPTIC|INFECTION|PNEUMONIA|BACTERAEMIA|FUNGAEMIA|CANDIDAEMIA|ENDOCARDITIS|MENINGITIS|'
                             r'PERITONITIS|NECROTISING FASCIITIS|ASPERGILL|MUCORMYCOSIS|PNEUMOCYSTIS|TUBERCULOSIS|'
                             r'PROGRESSIVE MULTIFOCAL LEUKOENCEPHALOPATHY|^INFLUENZA$|COVID|MULTIPLE ORGAN DYSFUNCTION'),
    'SELFHARM': re.compile(SELFHARM_RX),
}
PB = {k: i for i, k in enumerate(list(PT_FEATS) + list(EXTRA_RX))}

def pt_mask(t):
    m = 0
    for k, rid in PT_FEATS.items():
        if match(rid, t): m |= 1 << PB[k]
    for k, rx in EXTRA_RX.items():
        if (k != 'U02' and rx.search(t)) or (k == 'U02' and match('U01_MALIGNANCY', t) and rx.search(t)):
            m |= 1 << PB[k]
    return m

INDI_FEATS = {'U01': 'U01_MALIGNANCY', 'U03': 'U03_TRANSPLANT_HIV', 'U04': 'U04_HLH', 'U05': 'U05_PULMONARY_HYPERTENSION',
              'U06': 'U06_ILD_INDICATION', 'U08': 'U08_COPD', 'U09': 'U09_LIVER_CIRRHOSIS', 'U10': 'U10_ESRD',
              'U11': 'U11_PEPTIC_ULCER_INDICATION', 'U12': 'U12_HEART_FAILURE_INDICATION',
              'U13': 'U13_PSYCHIATRIC_INDICATION', 'S03': 'S03_SELF_HARM_INDICATION',
              'A05': 'A05_SUBSTANCE_MISUSE_INDICATION'}
IB = {k: i for i, k in enumerate(list(INDI_FEATS) + ['U02', 'INFORMATIVE'])}

def indi_mask(t):
    if match('X01_UNINFORMATIVE_INDICATION', t): return 0
    m = 1 << IB['INFORMATIVE']
    for k, rid in INDI_FEATS.items():
        if match(rid, t): m |= 1 << IB[k]
    if match('U01_MALIGNANCY', t) and match('U02_HAEM_MALIGNANCY', t): m |= 1 << IB['U02']
    return m

reac['PTS'] = reac['PT'].astype(str).str.upper().str.strip()
terms = pd.Series(reac['PTS'].unique())
reac['m'] = reac['PTS'].map(pd.Series([pt_mask(t) for t in terms], index=terms)).astype('int64')
indi['T'] = indi['INDI_PT'].astype(str).str.upper().str.strip()      # indications are mixed case in FAERS
terms = pd.Series(indi['T'].unique())
indi['m'] = indi['T'].map(pd.Series([indi_mask(t) for t in terms], index=terms)).astype('int64')

def case_or(pid, m):
    out = np.zeros(N, dtype='int64'); np.bitwise_or.at(out, np.asarray(pid), np.asarray(m, dtype='int64')); return out
PTM = case_or(reac['pid'], reac['m']); INM = case_or(indi['pid'], indi['m'])
n_pt = np.bincount(reac['pid'], minlength=N)
noclin = np.bincount(reac['pid'][(reac['m'] & (1 << PB['X02'])) == 0], minlength=N) == 0
def ptb(k): return (PTM >> PB[k]) & 1 == 1
def inb(k): return (INM >> IB[k]) & 1 == 1
def pt_exact(term):
    out = np.zeros(N, bool); out[reac['pid'][reac['PTS'] == term].to_numpy()] = True; return out
print(f'cases without any clinical PT: {noclin.sum():,}')

# %% [markdown]
# ## 4. Drug features: substances, risk lexicons, cardiovascular-risk list, number of suspected products

# %%
CVRISK_STEMS = ['IBUPROFEN', 'NAPROXEN', 'DICLOFENAC', 'MELOXICAM', 'CELECOXIB', 'ETORICOXIB', 'ROFECOXIB', 'KETOROLAC',
                'INDOMETHACIN', 'INDOMETACIN', 'PIROXICAM', 'NABUMETONE', 'ETODOLAC', 'KETOPROFEN',
                'TOFACITINIB', 'BARICITINIB', 'UPADACITINIB', 'FILGOTINIB', 'RUXOLITINIB',
                'LENALIDOMIDE', 'THALIDOMIDE', 'POMALIDOMIDE',
                r'\w*ESTRADIOL', r'ESTROGENS?\b[\w ,]*', r'CONJUGATED ESTROGENS', 'ESTRIOL', 'DROSPIRENONE', 'LEVONORGESTREL',
                'NORETHINDRONE', 'NORETHISTERONE', 'NORGESTIMATE', 'DESOGESTREL', 'ETONOGESTREL', 'MEDROXYPROGESTERONE',
                'RALOXIFENE', 'BAZEDOXIFENE', 'TAMOXIFEN', 'TESTOSTERONE', 'EPOETIN', 'DARBEPOETIN', 'TRANEXAMIC ACID',
                'BEVACIZUMAB', 'RAMUCIRUMAB', 'AFLIBERCEPT', 'PONATINIB', 'NILOTINIB', 'SUNITINIB', 'SORAFENIB',
                'LENVATINIB', 'PAZOPANIB', 'AXITINIB', 'CABOZANTINIB', 'REGORAFENIB', 'VANDETANIB', 'DASATINIB', 'IMATINIB',
                'DOXORUBICIN', 'DAUNORUBICIN', 'EPIRUBICIN', 'IDARUBICIN', 'MITOXANTRONE', 'TRASTUZUMAB', 'PERTUZUMAB',
                'FLUOROURACIL', 'CAPECITABINE', 'CARFILZOMIB', 'PIOGLITAZONE', 'ROSIGLITAZONE', 'DRONEDARONE', 'CILOSTAZOL',
                'ITRACONAZOLE', 'CIPROFLOXACIN', 'LEVOFLOXACIN', 'MOXIFLOXACIN', 'OFLOXACIN', 'TOCILIZUMAB', 'SUMATRIPTAN',
                'ERGOTAMINE', 'ROMOSOZUMAB', 'EMICIZUMAB', 'FACTOR VIIA', 'PROTHROMBIN COMPLEX',
                'CLOZAPINE', 'OLANZAPINE', 'QUETIAPINE', 'RISPERIDONE', 'HALOPERIDOL']
CVRISK_RX = re.compile(r'\b(?:' + '|'.join(CVRISK_STEMS) + r')\b')
LEXN = ['CNS', 'BLEED', 'IMMUNO']
DISP = {lx: sorted({g['display'] for g in DRUG_LEXICONS[lx].values()}) for lx in LEXN}   # pharmacological groups
DB = {lx: {d: i for i, d in enumerate(DISP[lx])} for lx in LEXN}
SUBST = ['A01_ALCOHOL', 'A02_ILLICIT', 'A03_TOXIN']

pairs = drug[['AI', 'DRUG_KEY']].drop_duplicates().reset_index(drop=True)
def drug_feats(ai, dk):
    comps = components(None if pd.isna(ai) else ai, None if pd.isna(dk) else dk)
    sub = 0; lexm = {lx: 0 for lx in LEXN}; cv = 0
    for c in comps:
        for j, rid in enumerate(SUBST):
            if match(rid, c): sub |= 1 << j
        for lname, g, name in ingredient_hits(c)[0]:
            lexm[lname] |= 1 << DB[lname][DRUG_LEXICONS[lname][g]['display']]
        if CVRISK_RX.search(c): cv = 1
    return product_name(comps), sub, lexm['CNS'], lexm['BLEED'], lexm['IMMUNO'], cv
pairs[['prod', 'sub', 'cns', 'bleed', 'immuno', 'cv']] = pd.DataFrame(
    [drug_feats(a, d) for a, d in zip(pairs['AI'], pairs['DRUG_KEY'])], index=pairs.index)
drug2 = drug.merge(pairs, on=['AI', 'DRUG_KEY'], how='left')
susp = drug2['ROLE_COD'].isin(['PS', 'SS']).to_numpy()
def case_or_col(col, mask=None):
    p, v = drug2['pid'].to_numpy(), drug2[col].to_numpy().astype('int64')
    if mask is not None: p, v = p[mask], v[mask]
    return case_or(p, v)
SUB, CV = case_or_col('sub'), case_or_col('cv')
LEX_ANY = {lx: case_or_col(lx.lower()) for lx in LEXN}
LEX_SUS = {lx: case_or_col(lx.lower(), susp) for lx in LEXN}
sp = drug2.loc[susp & (drug2['prod'] != ''), ['pid', 'prod']].drop_duplicates()
n_susp = np.bincount(sp['pid'], minlength=N)

def popcount(a):
    a = a.copy(); c = np.zeros_like(a)
    while a.any(): c += a & 1; a >>= 1
    return c
def anyof(d): return np.logical_or.reduce(list(d.values()))

# %% [markdown]
# ## 5. Allocation of every death to one category

# %%
stroke_h = ptb('C06H'); stroke_i = ptb('C06') & ~stroke_h
inj_terms = {t for t in reac['PTS'].unique() if match('C11_INJURY_EXTERNAL', t) and not EXTRA_RX['SUBDURAL'].search(t)}
injury = np.zeros(N, bool); injury[reac['pid'][reac['PTS'].isin(inj_terms)].to_numpy()] = True
C4_RAW = {'Sepsis or serious infection': ptb('C01'), 'Pneumonia': ptb('C02'), 'COVID-19': ptb('C03'),
          'Ischaemic heart disease': ptb('C04'), 'Heart failure': ptb('C05'), 'Ischaemic stroke': stroke_i,
          'Pulmonary embolism': ptb('C07'), 'Major haemorrhage': ptb('C09') | stroke_h | ptb('SUBDURAL'),
          'Injury or external cause': injury}
imm_any, bleed_any, cv_any, never = LEX_ANY['IMMUNO'] > 0, LEX_ANY['BLEED'] > 0, CV > 0, np.zeros(N, bool)
C4_BLOCK = {'Sepsis or serious infection': imm_any, 'Pneumonia': imm_any, 'COVID-19': never,
            'Ischaemic heart disease': cv_any, 'Heart failure': cv_any, 'Ischaemic stroke': cv_any,
            'Pulmonary embolism': cv_any, 'Major haemorrhage': bleed_any, 'Injury or external cause': never}
FAM = {'CNS': ptb('FAM_CNS'), 'BLEED': ptb('FAM_BLEED'), 'IMMUNO': ptb('FAM_IMMUNO')}

def classify(mega_alone=20, mega_min=10, mega_pts=20, cat4_block=True, PTM_=None, INM_=None):
    """Returns the primary category of every case, the category flags and the specific explanations."""
    P_ = PTM if PTM_ is None else PTM_; I_ = INM if INM_ is None else INM_
    pb = lambda k: (P_ >> PB[k]) & 1 == 1
    ib = lambda k: (I_ >> IB[k]) & 1 == 1
    mega = ((n_susp >= mega_alone) | ((n_susp >= mega_min) & (n_pt >= mega_pts))) if mega_alone else np.zeros(N, bool)
    malig, haem = pb('U01') | ib('U01'), pb('U02') | ib('U02')
    C1 = {'Haematological malignancy': malig & haem, 'Solid or unspecified cancer': malig & ~haem,
          'Transplant or HIV': pb('U03') | ib('U03'), 'Haemophagocytic lymphohistiocytosis': pb('U04') | ib('U04'),
          'Pulmonary (arterial) hypertension': pb('U05') | ib('U05'), 'Interstitial lung disease': pb('U07') | ib('U06'),
          'COPD': pb('U08') | ib('U08'), 'Liver cirrhosis or varices': pb('U09') | ib('U09'),
          'End-stage renal disease': pb('U10') | ib('U10'), 'Peptic ulcer disease (indication)': ib('U11'),
          'Heart failure (indication)': ib('U12'),
          'Psychiatric disorder (indication) with suicide or self-harm': ib('U13') & ptb('SELFHARM')}
    cs = pt_exact('COMPLETED SUICIDE')
    C2 = {'Completed suicide': cs, 'Suicide attempt or suicidal behaviour': ptb('S02') & ~cs,
          'Overdose, poisoning or toxicity to various agents': ptb('S01'), 'Self-harm stated as indication': ib('S03')}
    C3 = {'Alcohol': (SUB & 1) > 0, 'Illicit drug': (SUB & 2) > 0, 'Non-medicinal toxin': (SUB & 4) > 0,
          'Substance misuse or dependence': ptb('A04') | ib('A05')}
    blk = C4_BLOCK if cat4_block else {k: never for k in C4_RAW}
    C4 = {k: C4_RAW[k] & ~blk[k] for k in C4_RAW}
    C4b = {k: C4_RAW[k] & blk[k] for k in C4_RAW}
    C5 = {lab: FAM[lx] & (popcount(LEX_ANY[lx]) >= 2) & (LEX_SUS[lx] > 0)
          for lx, lab in [('CNS', 'CNS depressant or toxic in overdose'), ('BLEED', 'Bleeding risk'),
                          ('IMMUNO', 'Infection risk')]}
    flag = {'cat1': anyof(C1), 'cat2': anyof(C2), 'cat3': anyof(C3), 'cat4': anyof(C4), 'cat5': anyof(C5)}
    primary = np.full(N, 'none', dtype=object)
    for k in ['cat5', 'cat4', 'cat3', 'cat2', 'cat1']: primary[flag[k]] = k
    primary[mega] = 'mega'
    return dict(primary=primary, flag=flag, mega=mega, C={'cat1': C1, 'cat2': C2, 'cat3': C3, 'cat4': C4, 'cat5': C5}, C4b=C4b)

R = classify(); primary = R['primary']
ORDER = ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'mega', 'none']
CATL = {'cat1': 'Underlying disease', 'cat2': 'Suicide, overdose or poisoning', 'cat3': 'Alcohol, illicit drug or toxin',
        'cat4': 'Competing fatal condition', 'cat5': 'Other drugs with the same risk only', 'mega': 'Highly complex report',
        'none': 'None documented'}
alt = np.isin(primary, ['cat1', 'cat2', 'cat3', 'cat4'])
SUM = pd.DataFrame({'category': [CATL[k] for k in ORDER], 'code': ORDER,
                    'n': [int((primary == k).sum()) for k in ORDER],
                    'pct': [round((primary == k).mean() * 100, 2) for k in ORDER],
                    'pct_any_flag': [round(R['flag'][k].mean() * 100, 2) if k in R['flag'] else
                                     round(R['mega'].mean() * 100, 2) if k == 'mega' else round((primary == k).mean() * 100, 2)
                                     for k in ORDER]})
SUM.to_csv(os.path.join(OUT_DIR, 'category_summary.csv'), index=False)
print(SUM.to_string(index=False))
print(f'\nAt least one explanation other than another drug: {alt.sum():,} ({alt.mean() * 100:.1f}%)')

# %% [markdown]
# ## 6. Specific explanations within each category (Figure 3b–f)

# %%
rows = []
for k in ['cat1', 'cat2', 'cat3', 'cat4', 'cat5']:
    inprim = primary == k
    for lab, v in R['C'][k].items():
        rows.append(dict(category=k, explanation=lab, n_any=int(v.sum()), pct_all=round(v.mean() * 100, 2),
                         n_in_primary=int((v & inprim).sum()), pct_of_primary=round((v & inprim).sum() / inprim.sum() * 100, 1)))
EXPL = pd.DataFrame(rows); EXPL.to_csv(os.path.join(OUT_DIR, 'explanations_by_category.csv'), index=False)
c1 = primary == 'cat1'
pt_c1 = np.logical_or.reduce([ptb(x) for x in ['U01', 'U03', 'U04', 'U05', 'U07', 'U08', 'U09', 'U10']])
print(f'underlying disease documented only as an indication: {(c1 & ~pt_c1).sum() / c1.sum() * 100:.1f}%')
mal_pt_only = c1 & ptb('U01') & ~inb('U01')
rani = np.zeros(N, bool); rani[drug2['pid'][susp & drug2['prod'].str.contains('Ranitidine', na=False)].to_numpy()] = True
occ = demo['OCCP_COD'].astype(str).to_numpy()
print(f'malignancy reported only as a reaction: {mal_pt_only.sum():,}; with ranitidine: {(rani & mal_pt_only).sum():,} '
      f'(lawyer {(occ[rani & mal_pt_only] == "LW").mean() * 100:.1f}%)')
cs = pt_exact('COMPLETED SUICIDE')
print('completed suicide by allocated category:', pd.Series(primary[cs]).value_counts().to_dict())
c5 = primary == 'cat5'
pair_rows = []
from itertools import combinations
for lx, lab in [('CNS', 'CNS depressant or toxic in overdose'), ('BLEED', 'Bleeding risk'), ('IMMUNO', 'Infection risk')]:
    m = LEX_ANY[lx][c5 & R['C']['cat5'][lab]]
    for i, j in combinations(range(len(DISP[lx])), 2):
        n = int((((m >> i) & 1) & ((m >> j) & 1)).sum())
        if n: pair_rows.append(dict(lexicon=lab, pair=f'{DISP[lx][i]} + {DISP[lx][j]}', n=n, pct_of_cat5=round(n / c5.sum() * 100, 1)))
P5 = pd.DataFrame(pair_rows).sort_values('n', ascending=False)
P5.to_csv(os.path.join(OUT_DIR, 'other_drug_group_pairs.csv'), index=False)
mg = primary == 'mega'
ctry = demo['REPORTER_COUNTRY'].astype(str).to_numpy()
print(f'highly complex: median {np.median(n_susp[mg]):.0f} suspected products, {np.median(n_pt[mg]):.0f} PTs;',
      (pd.Series(ctry[mg]).value_counts(normalize=True).head(5) * 100).round(1).to_dict())
P5.head(8)

# %% [markdown]
# ## 7. Deaths without a documented explanation (Figure 3h–i)

# %%
none = primary == 'none'
blocked = anyof(R['C4b'])
na_mask, nb_mask, nc_mask = none & noclin, none & ~noclin & blocked, none & ~noclin & ~blocked
only_death = (n_pt == 1) & pt_exact('DEATH')
LOE = {'DRUG INEFFECTIVE', 'DISEASE PROGRESSION', 'CONDITION AGGRAVATED', 'THERAPEUTIC RESPONSE DECREASED', 'DRUG RESISTANCE',
       'TREATMENT FAILURE', 'THERAPY NON-RESPONDER', 'DRUG INEFFECTIVE FOR UNAPPROVED INDICATION',
       'THERAPEUTIC PRODUCT EFFECT INCOMPLETE', 'DISEASE RECURRENCE', 'THERAPY PARTIAL RESPONDER',
       'THERAPEUTIC PRODUCT EFFECT DECREASED'}
loe = np.zeros(N, bool); loe[reac['pid'][reac['PTS'].isin(LOE)].to_numpy()] = True
setting = pd.read_parquet(os.path.join(CKPT_DIR, 'case_setting.parquet'))['setting']
setting.index = setting.index.astype(str); setting = setting.reindex(PIDS).to_numpy()
age = pd.to_numeric(demo['AGE_YEARS'], errors='coerce').to_numpy(dtype=float)
def profile(mask):
    n = mask.sum(); p = lambda x: round((x & mask).sum() / n * 100, 1)
    return dict(n=int(n), pct_all=round(n / N * 100, 2), only_DEATH=p(only_death), no_clinical_PT=p(noclin),
                lack_of_efficacy_or_progression=p(loe), off_label=p(setting == 'off_label_use'),
                medication_error=p(setting == 'medication_error'), informative_indication=p(inb('INFORMATIVE')),
                consumer=p(occ == 'CN'), physician=p(occ == 'MD'), US=p(ctry == 'US'), age_missing=p(np.isnan(age)),
                age65=p(np.nan_to_num(age, nan=-1) >= 65))
PROF = pd.DataFrame({'None documented (all)': profile(none), 'a: no clinical event reported': profile(na_mask),
                     'b: clinical event recognised for a reported drug': profile(nb_mask),
                     'c: other clinical event': profile(nc_mask), 'All fatal cases': profile(np.ones(N, bool))})
PROF.T.to_csv(os.path.join(OUT_DIR, 'no_alternative_profile.csv'))
def top_products(mask, k=8):
    d = drug2[susp & mask[drug2['pid'].to_numpy()]].drop_duplicates(['pid', 'prod'])['prod'].value_counts().head(k)
    return (d / mask.sum() * 100).round(1)
for lab, m in [('no clinical event', na_mask), ('event recognised for a reported drug', nb_mask), ('other clinical event', nc_mask)]:
    print(lab, m.sum(), top_products(m).to_dict())
print({k: round((nb_mask & v).sum() / nb_mask.sum() * 100, 1) for k, v in R['C4b'].items()})
PROF

# %% [markdown]
# ## 8. Sensitivity analyses and distribution by ATC class (Supplementary Table S6)

# %%
def headline(Rx, denom=None):
    d = np.ones(N, bool) if denom is None else denom
    a = np.isin(Rx['primary'], ['cat1', 'cat2', 'cat3', 'cat4']) & d
    return int(a.sum()), int(d.sum()), round(a.sum() / d.sum() * 100, 1)
minimal = noclin & ~inb('INFORMATIVE')
ind_u_bits = sum(1 << IB[k] for k in ['U01', 'U03', 'U04', 'U05', 'U06', 'U08', 'U09', 'U10', 'U11', 'U12', 'U13', 'U02'])
prog = pt_exact('MALIGNANT NEOPLASM PROGRESSION') | pt_exact('NEOPLASM PROGRESSION')
drop = ptb('U01') & ~inb('U01') & ~prog
PTM_nomal = np.where(drop, PTM & ~((1 << PB['U01']) | (1 << PB['U02'])), PTM)
SENS = pd.DataFrame({
    'Main analysis': headline(R),
    'Competing conditions counted even when a reported drug carries the same risk': headline(classify(cat4_block=False)),
    'Stricter complexity thresholds (>=30, or >=15 suspects and >=30 PTs)': headline(classify(30, 15, 30)),
    'Complexity rule switched off': headline(classify(mega_alone=0)),
    'Reports with minimal information excluded from the denominator': headline(R, ~minimal),
    'Underlying disease counted only when reported as a PT (indications ignored)': headline(classify(INM_=INM & ~ind_u_bits)),
    'Malignancy reported only as a reaction term not counted': headline(classify(PTM_=PTM_nomal)),
}, index=['n_with_alternative', 'denominator', 'pct']).T
SENS.to_csv(os.path.join(OUT_DIR, 'sensitivity_analyses.csv'))
pidatc = pd.read_parquet(os.path.join(CKPT_DIR, 'pid_atc.parquet'))
pidatc['pid'] = PIDS.get_indexer(pidatc['PRIMARYID'].astype(str))
pa = pidatc.drop_duplicates(['pid', 'ATC_CLASS']).assign(cat=lambda d: primary[d['pid'].to_numpy()])
top30 = pa['ATC_CLASS'].astype(str).value_counts().head(30).index
ct = pd.crosstab(pa['ATC_CLASS'].astype(str), pa['cat']).reindex(index=top30, columns=ORDER, fill_value=0)
BYCLASS = (ct.div(ct.sum(axis=1), axis=0) * 100).round(1)
BYCLASS.insert(0, 'n_cases', ct.sum(axis=1))
BYCLASS['alt_cat1_4'] = BYCLASS[['cat1', 'cat2', 'cat3', 'cat4']].sum(axis=1).round(1)
BYCLASS.to_csv(os.path.join(OUT_DIR, 'categories_by_class_top30.csv'))
SENS

# %% [markdown]
# ## 9. Figure 3 (600 dpi JPG)

# %%
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.transforms import Bbox
plt.rcParams.update({'font.family': 'DejaVu Sans', 'axes.spines.top': False, 'axes.spines.right': False,
                     'xtick.labelsize': 7, 'ytick.labelsize': 7, 'axes.labelsize': 7})
COLS = {'cat1': '#2a78d6', 'cat2': '#eb6834', 'cat3': '#1baf7a', 'cat4': '#eda100', 'cat5': '#e87ba4', 'mega': '#6250d6',
        'none_b': '#6f6e69', 'none_c': '#9a9993', 'none_a': '#d6d5cf'}
TXT2 = '#52514e'
SEGS = ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'mega', 'none_b', 'none_c', 'none_a']
cnt = {k: int((primary == k).sum()) for k in ['cat1', 'cat2', 'cat3', 'cat4', 'cat5', 'mega']}
cnt.update(none_a=int(na_mask.sum()), none_b=int(nb_mask.sum()), none_c=int(nc_mask.sum()))
pct = {k: cnt[k] / N * 100 for k in SEGS}
icons = {k: int(np.floor(pct[k])) for k in SEGS}                 # largest-remainder rounding to 100 icons
for k in sorted(SEGS, key=lambda k: -(pct[k] - np.floor(pct[k])))[:100 - sum(icons.values())]: icons[k] += 1
SEGL = {'cat1': 'Underlying disease', 'cat2': 'Suicide, overdose or poisoning', 'cat3': 'Alcohol, illicit drug or toxin',
        'cat4': 'Competing fatal condition', 'none_b': 'Event recognised for a reported drug',
        'none_c': 'Other clinical event', 'none_a': 'No clinical event reported'}
GROUPS = [('Alternative explanation documented', ['cat1', 'cat2', 'cat3', 'cat4']),
          ('Other drugs with the same risk only', ['cat5']), ('Highly complex report', ['mega']),
          ('No alternative explanation documented', ['none_a', 'none_c', 'none_b'])]
SHORT = {'Haematological malignancy': 'Haematological cancer', 'Pulmonary (arterial) hypertension': 'Pulmonary hypertension',
         'Overdose, poisoning or toxicity to various agents': 'Overdose, poisoning, toxicity',
         'Self-harm stated as indication': 'Self-harm as indication',
         'Suicide attempt or suicidal behaviour': 'Suicide attempt or behaviour'}
PAIRL = {'Anticoagulant + Antiplatelet': 'Anticoagulant + antiplatelet',
         'Immunosuppressant/biologic + Systemic corticosteroid': 'Immunosuppressant + corticosteroid',
         'Chemotherapy/antineoplastic + Systemic corticosteroid': 'Chemotherapy + corticosteroid',
         'Chemotherapy/antineoplastic + Immunosuppressant/biologic': 'Chemotherapy + immunosuppressant',
         'Anticoagulant + SSRI/SNRI': 'Anticoagulant + SSRI/SNRI', 'Anticoagulant + NSAID': 'Anticoagulant + NSAID'}
CTRY = {'CA': 'Canada', 'PT': 'Portugal', 'GB': 'United Kingdom', 'US': 'United States', 'DE': 'Germany'}
def top_expl(cat, k):
    d = EXPL[EXPL['category'] == cat].sort_values('pct_of_primary', ascending=False).head(k)
    return [(SHORT.get(r.explanation, r.explanation), r.pct_of_primary) for r in d.itertuples()]
panel = {'b': top_expl('cat1', 8), 'c': top_expl('cat2', 4), 'd': top_expl('cat3', 4), 'e': top_expl('cat4', 9),
         'f': [(PAIRL.get(r.pair, r.pair), r.pct_of_cat5) for r in P5.head(6).itertuples()],
         'g': [(CTRY.get(k, k), v) for k, v in (pd.Series(ctry[mg]).value_counts(normalize=True).head(5) * 100).items()]}
nn = none.sum()
panel['h'] = [('No clinical event reported', na_mask.sum() / nn * 100), ("of which 'Death' only", (none & only_death).sum() / nn * 100),
              ('Other clinical event', nc_mask.sum() / nn * 100), ('Event recognised for a drug', nb_mask.sum() / nn * 100)]
PROF_ROWS = [('Consumer reporter', 'consumer'), ('Physician reporter', 'physician'), ('Age missing', 'age_missing'),
             ('Informative indication', 'informative_indication'), ('Off-label use', 'off_label'),
             ('Lack of efficacy or progression', 'lack_of_efficacy_or_progression')]

W, H = 7.2, 9.55
fig = plt.figure(figsize=(W, H))
def ax_in(x, y_top, w, h): return fig.add_axes([x / W, 1 - (y_top + h) / H, w / W, h / H])
def head(x, y_top, letter, text):
    fig.text(x / W, 1 - y_top / H, letter, fontsize=9, fontweight='bold', va='baseline')
    fig.text((x + 0.17) / W, 1 - y_top / H, text, fontsize=8, va='baseline')
def bars(ax, rows, color, sub_idx=(), xlabel=False):
    y = np.arange(len(rows))[::-1]
    for i, (yy, (lab, v)) in enumerate(zip(y, rows)):
        ax.barh(yy, v, height=0.45 if i in sub_idx else 0.62, color=color, alpha=0.45 if i in sub_idx else 1, edgecolor='none')
        ax.text(v + 2, yy, f'{v:.1f}' if v < 10 else f'{v:.0f}', va='center', ha='left', fontsize=7, color=TXT2)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows]); ax.tick_params(axis='y', length=0)
    ax.set_xlim(0, 100); ax.set_xticks([0, 50, 100]); ax.set_ylim(-0.6, len(rows) - 0.4)
    if xlabel: ax.set_xlabel("% of the category's deaths")
axa = ax_in(0.05, 0.42, 2.2, 2.2)
for i, k in enumerate([k for k in SEGS for _ in range(icons[k])]):
    r_, c_ = divmod(i, 10)
    axa.add_patch(Circle((c_, 9 - r_), 0.40, facecolor=COLS[k], edgecolor='white', linewidth=0.4))
axa.set_xlim(-0.6, 9.6); axa.set_ylim(-0.6, 9.6); axa.set_aspect('equal'); axa.axis('off')
head(0.0, 0.25, 'a', 'All fatal reports (one icon = 1%)')
axl = ax_in(2.55, 0.10, 4.45, 2.55); axl.axis('off'); axl.set_xlim(0, 1); axl.set_ylim(0, 1)
alt_pct = sum(pct[k] for k in ['cat1', 'cat2', 'cat3', 'cat4'])
axl.text(0.0, 0.94, f'{alt_pct:.1f}%', fontsize=16, fontweight='bold', va='center')
axl.text(0.245, 0.965, f'of {N:,} fatal reports document at least one', fontsize=7, va='center', color=TXT2)
axl.text(0.245, 0.905, 'explanation for the death other than another drug', fontsize=7, va='center', color=TXT2)
yy, step = 0.80, 0.062
for gname, ks in GROUPS:
    if len(ks) > 1:
        axl.text(0.0, yy, gname, fontsize=7, fontweight='bold', va='center')
        axl.text(1.0, yy, f'{sum(pct[k] for k in ks):.1f}%', fontsize=7, fontweight='bold', va='center', ha='right'); yy -= step
    for k in ks:
        axl.add_patch(plt.Rectangle((0.0, yy - 0.02), 0.028, 0.04, facecolor=COLS[k], edgecolor='none'))
        bold = 'bold' if len(ks) == 1 else 'normal'
        axl.text(0.042, yy, SEGL.get(k, gname) if len(ks) > 1 else gname, fontsize=7, va='center', fontweight=bold)
        axl.text(0.82, yy, f'{cnt[k]:,}', fontsize=7, va='center', ha='right', color=TXT2)
        axl.text(1.0, yy, f'{pct[k]:.1f}%', fontsize=7, va='center', ha='right', fontweight=bold); yy -= step
    yy -= 0.018
LX, RX, AW = 1.95, 5.48, 1.42
specs = [(2.95, 1.25, ('b', f"Underlying disease, {pct['cat1']:.1f}%: mostly cancer", 'cat1'),
          ('c', f"Suicide, overdose or poisoning, {pct['cat2']:.1f}%", 'cat2')),
         (4.75, 1.30, ('d', f"Alcohol, illicit drug or toxin, {pct['cat3']:.1f}%", 'cat3'),
          ('e', f"Competing fatal condition, {pct['cat4']:.1f}%", 'cat4')),
         (6.60, 0.95, ('f', f"Other drugs with the same risk only, {pct['cat5']:.1f}%", 'cat5'),
          ('g', f"Highly complex report, {pct['mega']:.1f}%: mostly Canada", 'mega'))]
for ytop, h_, L, Rr in specs:
    for (letter, title, col), x0, hx in ((L, LX, 0.0), (Rr, RX, 3.62)):
        bars(ax_in(x0, ytop, AW, h_), panel[letter], COLS[col]); head(hx, ytop - 0.12, letter, title)
ytop, h_ = 7.95, 0.95
bars(ax_in(LX, ytop, AW, h_), panel['h'], COLS['none_c'], sub_idx=(1,), xlabel=True)
head(0.0, ytop - 0.12, 'h', f"No alternative documented, {sum(pct[k] for k in ['none_a', 'none_b', 'none_c']):.1f}%")
axi = ax_in(RX, ytop, AW, h_); yv = np.arange(len(PROF_ROWS))[::-1]
for y_, (lab, key) in zip(yv, PROF_ROWS):
    a_, n_ = PROF.loc[key, 'All fatal cases'], PROF.loc[key, 'None documented (all)']
    axi.plot([a_, n_], [y_, y_], color='#cfcec9', lw=1.2, zorder=1)
    axi.scatter([a_], [y_], s=20, facecolor='white', edgecolor='#0b0b0b', lw=0.9, zorder=3)
    axi.scatter([n_], [y_], s=20, facecolor=COLS['none_c'], edgecolor=COLS['none_c'], zorder=3)
axi.set_yticks(yv); axi.set_yticklabels([r[0] for r in PROF_ROWS]); axi.tick_params(axis='y', length=0)
axi.set_xlim(0, 100); axi.set_xticks([0, 50, 100]); axi.set_ylim(-0.6, len(PROF_ROWS) - 0.4); axi.set_xlabel('% of deaths')
head(3.62, ytop - 0.12, 'i', 'No alternative documented vs all reports')
axi.scatter([], [], s=20, facecolor=COLS['none_c'], edgecolor=COLS['none_c'], label='No alternative')
axi.scatter([], [], s=20, facecolor='white', edgecolor='#0b0b0b', lw=0.9, label='All reports')
axi.legend(loc='lower right', fontsize=7, handletextpad=0.1, borderaxespad=0.1, frameon=False)
fig.savefig(os.path.join(OUT_DIR, 'Figure3_case_level.jpg'), dpi=600, bbox_inches=Bbox([[0, 0], [W, H]]),
            pil_kwargs={'quality': 88, 'optimize': True, 'progressive': True})
plt.close(fig)
print('Figure 3 saved')

# %% [markdown]
# ## 10. Supplementary Table S5 (case-level rules), allocation file and key numbers

# %%
pd.DataFrame([
    ('Allocation', 'highly complex > underlying disease > suicide/overdose > alcohol/illicit/toxin > competing condition > other drugs > none'),
    ('Underlying disease', 'U01-U12 on PTs and informative indications; U13 only with a suicide or self-harm PT; U14-U16 not used'),
    ('Suicide, overdose or poisoning', 'S01-S03'), ('Alcohol, illicit drug or toxin', 'A01-A05'),
    ('Competing: infection (C01, C02)', 'not counted if a reported drug is in the IMMUNO lexicon'),
    ('Competing: COVID-19 (C03)', 'always counted'),
    ('Competing: C04, C05, ischaemic stroke, C07', 'not counted if a reported drug is in the cardiovascular-risk list'),
    ('Competing: haemorrhage (C09, haemorrhagic stroke, subdural haematoma)', 'not counted if a reported drug is in the BLEED lexicon'),
    ('Competing: injury (C11 without subdural haematoma)', 'always counted'),
    ('Not used at case level', 'C08 respiratory failure, C10 organ failure, C12 other acute events'),
    ('Other drugs with the same risk', '>=2 pharmacological groups of the lexicon of the reported event family (any role), >=1 suspected'),
    ('Highly complex', '>=20 suspected products, or >=10 and >=20 PTs'),
    ('Cardiovascular-risk list', '; '.join(CVRISK_STEMS)),
], columns=['element', 'rule']).to_csv(os.path.join(OUT_DIR, 'case_level_rules.csv'), index=False)
pd.DataFrame({'PRIMARYID': PIDS, 'CASEID': demo['CASEID'].astype(str).to_numpy(), 'category': primary,
              'none_subgroup': np.where(na_mask, 'no_clinical_event', np.where(nb_mask, 'event_recognised_for_reported_drug',
                                        np.where(nc_mask, 'other_clinical_event', ''))),
              **{f'flag_{k}': R['flag'][k] for k in R['flag']}, 'n_suspected_products': n_susp, 'n_PT': n_pt}
             ).to_parquet(os.path.join(OUT_DIR, 'case_level_allocation.parquet'), index=False)
KEY = dict(N=N, alt=int(alt.sum()), alt_pct=round(alt.mean() * 100, 1),
           **{f'n_{k}': int((primary == k).sum()) for k in ORDER}, **{f'pct_{k}': round((primary == k).mean() * 100, 1) for k in ORDER},
           none_a=int(na_mask.sum()), none_b=int(nb_mask.sum()), none_c=int(nc_mask.sum()),
           only_death=int(only_death.sum()), minimal_information=int(minimal.sum()),
           mal_pt_only=int(mal_pt_only.sum()), ranitidine_mal_pt_only=int((rani & mal_pt_only).sum()))
json.dump(KEY, open(os.path.join(OUT_DIR, 'key_numbers.json'), 'w'), indent=1)

# %% [markdown]
# ## 11. Validation of the rules against the blinded reviewer (300 reports of notebook 02)
# The reviewer answered, for each report, whether it documents an explanation for the death other than the class → event
# relationship (Y/N/U) and, optionally, which categories (1–6). Reports marked U (cannot judge) are excluded from the
# statistics, as pre-specified. Wilson 95% confidence intervals.

# %%
def wilson(k, n, z=1.96):
    if n == 0: return [None, None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(p, 4), round(c - h, 4), round(c + h, 4)]
def kappa(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool); po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return round((po - pe) / (1 - pe), 3) if pe < 1 else None

if os.path.exists(VALIDATION_FORM) and os.path.exists(VALIDATION_KEY):
    form = pd.read_excel(VALIDATION_FORM, sheet_name='Review')
    vkey = pd.read_excel(VALIDATION_KEY)
    v = form.merge(vkey[['review_id', 'PRIMARYID', 'primary', 'not_attributable', 'cat1', 'cat2', 'cat3', 'cat4', 'cat5',
                         'mega']], on='review_id', suffixes=('', '_key'))
    assert len(v) == 300 and (v['PRIMARYID'].astype(str) == v['PRIMARYID_key'].astype(str)).all()
    v['reviewer'] = v['R_alternative (Y/N/U)'].astype(str).str.strip().str.upper()
    v['rules'] = np.where(v['not_attributable'].astype(bool), 'Y', 'N')
    XT = pd.crosstab(v['rules'].map({'Y': 'rules: explanation', 'N': 'rules: none'}), v['reviewer'], margins=True)
    XT.to_csv(os.path.join(OUT_DIR, 'validation_crosstab.csv'))
    a_ = v[v['reviewer'].isin(['Y', 'N'])]
    alg, ref = (a_['rules'] == 'Y').values, (a_['reviewer'] == 'Y').values
    tp, fp = int((alg & ref).sum()), int((alg & ~ref).sum()); fn, tn = int((~alg & ref).sum()), int((~alg & ~ref).sum())
    VAL = dict(n_sample=len(v), reviewer_Y=int((v['reviewer'] == 'Y').sum()), reviewer_N=int((v['reviewer'] == 'N').sum()),
               reviewer_U=int((v['reviewer'] == 'U').sum()), rules_explanation=int((v['rules'] == 'Y').sum()),
               rules_none=int((v['rules'] == 'N').sum()), n_assessed=len(a_), TP=tp, FP=fp, FN=fn, TN=tn,
               agreement=wilson(tp + tn, len(a_)), sensitivity=wilson(tp, tp + fn), specificity=wilson(tn, tn + fp),
               PPV=wilson(tp, tp + fp), NPV=wilson(tn, tn + fn), kappa=kappa(alg, ref),
               agreement_U_as_disagreement=round((tp + tn) / len(v), 4),
               note=('[proportion, 95% CI low, 95% CI high]; U excluded. Kappa is not informative when the reviewer '
                     'uses one answer only (no N): it is 0 by construction, and specificity is not estimable.'))
    json.dump(VAL, open(os.path.join(OUT_DIR, 'validation_summary.json'), 'w'), indent=1)
    # category level, among the reports the reviewer judged Y
    yv = v[v['reviewer'] == 'Y'].copy()
    rc = yv['R_categories (1-6, comma-separated)'].astype(str).map(lambda s: {int(x) for x in re.findall(r'[1-6]', s)})
    CATA = []
    for i, (col, lab) in enumerate([('cat1', 'Underlying disease or indication'), ('cat2', 'Suicide, overdose or poisoning'),
                                    ('cat3', 'Alcohol, illicit drug or toxin'), ('cat4', 'Competing fatal condition'),
                                    ('cat5', 'Other drug with the same risk'), ('mega', 'Highly complex report')], 1):
        r, a = rc.map(lambda s: i in s).values, yv[col].astype(bool).values
        CATA.append(dict(category=i, label=lab, reviewer=int(r.sum()), rules=int(a.sum()), both=int((r & a).sum()),
                         agreement_pct=round((r == a).mean() * 100, 1), kappa=kappa(a, r)))
    CATA = pd.DataFrame(CATA); CATA.to_csv(os.path.join(OUT_DIR, 'validation_category_agreement.csv'), index=False)
    disc = v[(v['reviewer'] != v['rules'])][['review_id', 'ATC_CLASS', 'PT_INDEX', 'primary', 'rules', 'reviewer',
                                             'R_categories (1-6, comma-separated)', 'R_comment']]
    disc.to_csv(os.path.join(OUT_DIR, 'validation_discordant.csv'), index=False)
    print(XT); print(json.dumps(VAL, indent=1)); print(CATA.to_string(index=False))
else:
    print('validation files not found:', VALIDATION_FORM, VALIDATION_KEY)
KEY
