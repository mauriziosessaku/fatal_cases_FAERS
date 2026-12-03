# Changelog

## 1.1.0 (December 2026), second revision

* **New analysis (notebook 03).** Alternative explanations for death in all 1,332,500 fatal cases, each allocated to
  one of seven categories, with six sensitivity analyses (Figure 3, Supplementary Tables S5–S6).
* **Removed.** Polypharmacy analysis (former Figure 6 and its tables).
* **Figure 2.** Redrawn as a single-column chart with a common scale for all classes and the most frequent co-reported
  clinical event of each row.
* **Figures.** Saved as compressed JPG at 600 dpi; published outputs renamed with the paper numbering (main Figures
  1–6, Supplementary Figures S1–S10, Supplementary Tables S1–S7 in order of citation). Former Figures 3–5 are now
  Figures 4–6; former Supplementary Figure S10 is now S7; former Supplementary Figures S7–S9 are now S8–S10; former
  Supplementary Table S5 is now S7.
* **Validation.** Completed by one blinded reviewer; the completed form, the answer key and the agreement statistics
  are now in the repository (`validation/`, `results/validation/`). Of 278 assessable reports, the rules agreed with
  the reviewer in 269 (96.8%).

## 1.0.0 (November 2026), revised submission

* **ATC classes.** Classes are keyed by ATC code. The 25 classes whose ATC name does not describe the drugs assigned
  to them by the alphabetical-first rule are shown with a descriptive label and their code, e.g.
  *Systemic corticosteroids (A01AC)* and *Fentanyl (N01AH)* (`config/atc_class_labels.csv`, Supplementary Table S2).
  The two classes previously both named "Antivirals" are now separate.
* **Exposure circumstances.** "Toxicity to various agents" now counts as unspecified overdose (previously accidental
  exposure); "Intentional product use issue" counts as off-label use (previously abuse or misuse); "Suicidal ideation"
  no longer defines suicide or self-harm. The residual category is renamed "No exposure-circumstance term".
* **New analysis.** Alternative or contributing explanations for death in the 30 most frequent class–event
  combinations (notebook 02), with five sensitivity analyses and a blinded validation sample.
* **Figures.** New Figure 1 (year of first FDA receipt; reporter qualification). Icon arrays of the alternative
  explanations as Figures 3–5, with a compact summary as Supplementary Figure S10. Figure 6 now shows the share of each class's cases with
  polypharmacy.
* **Table 1.** Missing values are reported for every variable.
* **Removed.** Dose analysis (DOSE_AMT is the prescribed dose per administration, not the amount taken).
* **Unchanged.** Deduplication: one version per CASEID (latest FDA receipt date, then highest PRIMARYID).
