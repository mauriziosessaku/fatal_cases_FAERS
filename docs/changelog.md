# Changelog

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
