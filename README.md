# Reproducing data in "Large language model consensus substantially improves the cell type annotation accuracy for scRNA-seq data" with a random number generator

**Summary**

- 1,931 cells in four sheets of Supplementary Data 1 (source data for Figs. 2–5) equal NumPy normal draws: Fig. 2a runs, Fig. 3b and Fig. 5c from seed 42, Fig. 2b from seed 123. Another 137 cells equal closed-form formulas.
- Each block is normal noise around a smooth curve (Figs. 2b, 3b) or around one mean per group (Figs. 2a, 5c); Fig. 2a uses the sheet's own Mean_Accuracy with SD (CI_Upper − CI_Lower)/1.35, clipped 0.05 outside the CI.
- The paper presents the values as "100 independent runs", single cell clusters and "50 independent trials", and does not say they were simulated.
- The published Fig. 2a plots the file's values. Figs. 2b, 3b and 5c plot other draws of the same recipes (another loop order; R `set.seed(42)`).

**Paper.** Chen Yang, Xianyang Zhang and Jun Chen, "Large language model consensus substantially improves the cell type annotation accuracy for scRNA-seq data", *Communications Biology* 9, 1577 (2026). [doi:10.1038/s42003-026-10420-8](https://doi.org/10.1038/s42003-026-10420-8) · [Europe PMC PMC13796929](https://europepmc.org/article/PMC/PMC13796929)

## Important

Findings discussed in this README file are presented for informational purposes only. Nothing shown or expressed is intended to be an accusation of misconduct against any party, nor should be used in place of an independent investigation by responsible authorities. We believe the material included here is accurate; however, this material has not been independently verified, audited, or tested. We cannot and do not guarantee that it is error-free. Everything here is based on publicly available information, which may be incomplete or in error. Additional information, such as raw data or clarification by the authors, could affect the information presented and any concerns expressed. So far as we know, none of the authors involved in the production of this material have any financial conflicts of interest with the research or researchers discussed.

## How to reproduce

1. **Find the published values.** Open the article at https://doi.org/10.1038/s42003-026-10420-8 (or https://pmc.ncbi.nlm.nih.gov/articles/PMC13796929/), go to Supplementary information and download Supplementary Data 1, `42003_2026_10420_MOESM4_ESM.xlsx`. The values are in these sheets:
   - `Figure 2a Data`, column C `Accuracy`, cells C4:C603 (summary in rows 609–614);
   - `Figure 2b Data`, column D `Accuracy`, cells D4:D1203;
   - `Figure 3b Data`, columns A `Consensus_Score` and B `Hallucination_Probability`, rows 4–38;
   - `Figure 5c Data`, columns C `Consensus_Rounds` and D `Consensus_Score`, rows 4–51;
   - `Figure 5a Data` C4:D27, `Figure 5b Data` C4:D21, `Figure 5d Data` B4:D9.

   The files `fig2a_runs.csv`, `fig2a_summary.csv`, `fig2b_difficulty.csv`, `fig3b_consensus.csv`, `fig5a_noise_types.csv`, `fig5b_cell_types.csv`, `fig5c_rounds.csv` and `fig5d_decisions.csv` in this repository are transcriptions of those cells; the column `sheet_row` gives the spreadsheet row.
2. **Get the code.**
   ```
   git clone https://github.com/Metascience-Observatory-Reproductions/Communications-Biology-2026-PMC13796929-10.1038--s42003-026-10420-8-llm-consensus-source-data.git
   cd Communications-Biology-2026-PMC13796929-10.1038--s42003-026-10420-8-llm-consensus-source-data
   ```
3. **Install.** Python 3, then
   ```
   pip install -r requirements.txt
   ```
   The replay uses NumPy's legacy `RandomState` (`np.random.seed`, `np.random.normal`), whose stream has not changed between NumPy versions. `replay.R` needs R (base R only).
4. **Run the replay.**
   ```
   python replay.py
   ```
   ```
   Supplementary Data 1 (42003_2026_10420_MOESM4_ESM.xlsx), every value compared at its printed precision
     Figure 2a Data  Accuracy                        seed 42     600 of   600
     Figure 2b Data  Accuracy                        seed 123   1200 of  1200
     Figure 3b Data  Consensus_Score                 formula      35 of    35
     Figure 3b Data  Hallucination_Probability       seed 42      35 of    35
     Figure 5c Data  Consensus_Rounds                seed 42      48 of    48
     Figure 5c Data  Consensus_Score                 seed 42      48 of    48
     Figure 5a Data  mLLMCelltype_Accuracy           formula      24 of    24
     Figure 5a Data  GPTCelltype_Accuracy            formula      24 of    24
     Figure 5b Data  mLLMCelltype_Accuracy           formula      18 of    18
     Figure 5b Data  GPTCelltype_Accuracy            formula      18 of    18
     Figure 5d Data  Direct_Consensus_Pct            formula       6 of     6
     Figure 5d Data  Consensus_After_Discussion_Pct  formula       6 of     6
     Figure 5d Data  Uncertain_Pct                   formula       6 of     6

   Generator cells: 1931 of 1931; formula cells: 137 of 137
   2068 of 2068 cells reproduced (1931 of 1931 by the generator).
   ```
   Success is the last line `2068 of 2068 cells reproduced (1931 of 1931 by the generator).` and exit status 0. The script writes `compare.csv` with the published value, the generated value and their difference for every cell.
5. **Check it by hand, without this repository's code.** Paste into Python:
   ```python
   import numpy as np
   np.random.seed(42)
   runs = np.random.normal(0.593, (0.67 - 0.50) / 1.35, 100)   # 1 LLM: Mean_Accuracy, CI 0.50-0.67
   runs = np.clip(runs, 0.45, 0.72)                            # CI_Lower - 0.05, CI_Upper + 0.05
   print([round(float(v), 4) for v in runs[:5]])
   np.random.seed(123)
   print(round(float(np.clip(np.random.normal(0.95 - 0.25 * np.exp(-0.3), 0.08), 0.65, 0.97)), 4))  # 2b, sample 1, Easy, 1 LLM
   ```
   It prints
   ```
   [0.6555, 0.5756, 0.6746, 0.72, 0.5635]
   0.6779
   ```
   The five values are `Figure 2a Data` cells C4 (0.6555), C5 (0.5756), C6 (0.6746), C7 (0.72) and C8 (0.5635); the last is `Figure 2b Data` cell D4 (0.6779).
6. **R.** `Rscript replay.R` regenerates the values plotted in the published Figs. 3b and 5c and ends with `82 of 82 plotted dots of Figs. 3b and 5c reproduced by R set.seed(42); rnorm()`

## Dataset

Supplementary Data 1 holds "Numerical source data underlying all main-text figures (Figs. 2–5), provided as a multi-sheet Excel workbook with one sheet per figure panel." (Description of Additional Supplementary Files); the Data availability statement says "Source data underlying all main-text figures are provided in Supplementary Data 1."

- **Fig. 2a**: "The shaded area represents the standard deviation based on 100 independent runs for each number of LLMs"; accuracy rises "from an average of 59.3% with a single LLM to 75.8% with an ensemble of six."
- **Fig. 2b**: "(+22.4% and +38.0% accuracy improvement respectively, going from 1 to 6 LLMs)".
- **Fig. 3b**: "Each point represents a single cell cluster from the TS dataset."; "Annotations were manually reviewed against these criteria to determine hallucination status."
- **Fig. 5c**: "To assess variability, we performed 50 independent trials at each noise level, recording annotation accuracy, deliberation rounds required, and decision types."

The workbook's contents sheet labels only the Fig. 4a sheet "ACTUAL DATA".

## Finding

```python
import csv
import numpy as np

# Figure 2a Data, column C: 100 runs for each number of LLMs (rows 4-603).
# Mean_Accuracy, CI_Lower and CI_Upper are the sheet's own Summary Statistics (rows 609-614).
SUMMARY = {1: (0.593, 0.50, 0.67), 2: (0.632, 0.56, 0.70), 3: (0.692, 0.64, 0.74),
           4: (0.714, 0.68, 0.75), 5: (0.735, 0.71, 0.76), 6: (0.758, 0.74, 0.77)}
np.random.seed(42)
fig2a = []
for n in range(1, 7):
    mean, ci_lower, ci_upper = SUMMARY[n]
    runs = np.random.normal(mean, (ci_upper - ci_lower) / 1.35, 100)
    runs = np.clip(runs, ci_lower - 0.05, ci_upper + 0.05)
    for run_id in range(1, 101):
        fig2a.append((n, run_id, round(float(runs[run_id - 1]), 4)))

# Figure 2b Data, column D: 200 samples x 6 numbers of LLMs, in sheet row order (rows 4-1203).
# Difficulty: (top, drop, rate, lowest, highest); mean = top - drop * exp(-rate * n).
CURVE = {"Easy": (0.95, 0.25, 0.30, 0.65, 0.97),
         "Medium": (0.85, 0.25, 0.35, 0.55, 0.87),
         "Hard": (0.65, 0.32, 0.45, 0.40, 0.67)}
SAMPLES = (("Easy", range(1, 67)), ("Medium", range(67, 133)), ("Hard", range(133, 201)))
np.random.seed(123)
fig2b = []
for difficulty, sample_ids in SAMPLES:
    top, drop, rate, lowest, highest = CURVE[difficulty]
    for sample_id in sample_ids:
        for n in range(1, 7):
            accuracy = np.random.normal(top - drop * np.exp(-rate * n), 0.09 - 0.01 * n)
            accuracy = np.clip(accuracy, lowest, highest)
            fig2b.append((sample_id, difficulty, n, round(float(accuracy), 4)))

# Figure 3b Data (rows 4-38): column A is evenly spaced, column B is a line plus noise.
consensus = np.concatenate([np.linspace(0.45, 0.60, 10), np.linspace(0.60, 0.80, 15),
                            np.linspace(0.80, 0.95, 10)])
np.random.seed(42)
hallucination = 0.45 * (1 - consensus) + np.random.normal(0, 0.015, 35)
fig3b = [(round(float(x), 4), round(float(y), 4)) for x, y in zip(consensus, hallucination)]

# Figure 5c Data (rows 4-51): 8 samples per noise level; a rounds draw, then a score draw.
ROUNDS = {0: (1.5, 0.10), 10: (2.0, 0.15), 20: (2.6, 0.20), 30: (3.2, 0.25), 40: (4.1, 0.30), 50: (4.8, 0.35)}
SCORE = {0: (0.95, 0.02), 10: (0.91, 0.03), 20: (0.86, 0.04), 30: (0.80, 0.05), 40: (0.72, 0.06), 50: (0.62, 0.07)}
np.random.seed(42)
fig5c = []
for level in (0, 10, 20, 30, 40, 50):
    for sample_id in range(1, 9):
        rounds = np.random.normal(*ROUNDS[level])
        score = np.random.normal(*SCORE[level])
        fig5c.append((level, sample_id, round(float(rounds), 2), round(float(score), 4)))

# Figure 5a, 5b and 5d Data: formulas, no random numbers.
fig5a = []
for noise_type, rate_m, rate_g in (("Housekeeping Gene Injection", 0.45, 0.85),
                                    ("Wrong Cell Type Label Injection", 1.00, 1.65),
                                    ("Random Gene Injection", 0.75, 1.35),
                                    ("Marker Gene Random Loss", 0.85, 1.45)):
    for level in (0, 10, 20, 30, 40, 50):
        fig5a.append((level, noise_type, round(100 - rate_m * level, 2), round(100 - rate_g * level, 2)))
fig5b = []
for cell_type, rate_m, rate_g in (("Major Cell Types", 0.25, 0.55), ("Cell Subtypes", 0.65, 1.10),
                                  ("Rare Cell Types", 0.95, 1.60)):
    for level in (0, 10, 20, 30, 40, 50):
        extra = max(0, level - 30) ** 1.5
        fig5b.append((level, cell_type, round(100 - rate_m * level - 0.01 * extra, 2),
                      round(100 - rate_g * level - 0.03 * extra, 2)))
fig5d = []
for level in (0, 10, 20, 30, 40, 50):
    direct = 95 * np.exp(-0.045 * level)
    after = 1.5 * level if level <= 30 else 45 - 0.8 * (level - 30)
    uncertain = 5 + 0.2 * level if level <= 30 else 11 + 0.15 * (level - 30) ** 1.8
    total = direct + after + uncertain
    fig5d.append((level, round(100 * direct / total, 2), round(100 * after / total, 2),
                  round(100 * uncertain / total, 2)))

# Write one CSV per sheet.
for name, rows in (("fig2a.csv", fig2a), ("fig2b.csv", fig2b), ("fig3b.csv", fig3b),
                   ("fig5a.csv", fig5a), ("fig5b.csv", fig5b), ("fig5c.csv", fig5c), ("fig5d.csv", fig5d)):
    with open(name, "w", newline="") as f:
        csv.writer(f).writerows(rows)
```

- **Fig. 2a**: 100 draws per number of LLMs from N(Mean_Accuracy, (CI_Upper − CI_Lower)/1.35), clipped, 4 decimals; seed 42, draws 0–599 in sheet order.
- **Fig. 2b**: mean top − drop·exp(−rate·n), SD 0.09 − 0.01n, clipped per difficulty; seed 123, draws 0–1199 in sheet row order.
- **Fig. 3b**: x is three evenly spaced runs; y = 0.45(1 − x) + N(0, 0.015) from the unrounded x; seed 42, draws 0–34.
- **Fig. 5c**: seed 42 again; per sample a rounds draw (2 decimals), then a score draw; draws 0–95.
- **Figs. 5a, 5b, 5d**: formulas without random numbers.
- The paper does not say that any of these values were simulated.

Run and check it as in "How to reproduce".

## Published vs generated values

First and last cells of each block; `compare.csv` has all 2,068.

<table>
<tr><th>Sheet</th><th>Cell</th><th>Column</th><th>Row</th><th>Source</th><th>Published</th><th>Generated</th><th>Difference</th></tr>
<tr><td>Figure 2a Data</td><td>C4</td><td>Accuracy</td><td>1 LLM, run 1</td><td>seed 42, draw 0</td><td>0.6555</td><td>0.6555491896384515</td><td>-4.92e-05</td></tr>
<tr><td>Figure 2a Data</td><td>C7</td><td>Accuracy</td><td>1 LLM, run 4</td><td>seed 42, draw 3 (clipped to upper bound)</td><td>0.72</td><td>0.7200000000000001</td><td>-1.11e-16</td></tr>
<tr><td>Figure 2a Data</td><td>C603</td><td>Accuracy</td><td>6 LLMs, run 100</td><td>seed 42, draw 599</td><td>0.7664</td><td>0.7663844554009968</td><td>1.55e-05</td></tr>
<tr><td>Figure 2b Data</td><td>D4</td><td>Accuracy</td><td>sample 1 Easy, 1 LLM</td><td>seed 123, draw 0</td><td>0.6779</td><td>0.6779449965655256</td><td>-4.50e-05</td></tr>
<tr><td>Figure 2b Data</td><td>D1203</td><td>Accuracy</td><td>sample 200 Hard, 6 LLMs</td><td>seed 123, draw 1199</td><td>0.5857</td><td>0.5857379070956482</td><td>-3.79e-05</td></tr>
<tr><td>Figure 3b Data</td><td>B4</td><td>Hallucination_Probability</td><td>point 1</td><td>seed 42, draw 0</td><td>0.255</td><td>0.2549507122951685</td><td>4.93e-05</td></tr>
<tr><td>Figure 3b Data</td><td>B38</td><td>Hallucination_Probability</td><td>point 35</td><td>seed 42, draw 34</td><td>0.0348</td><td>0.03483817368154785</td><td>-3.82e-05</td></tr>
<tr><td>Figure 5c Data</td><td>C4</td><td>Consensus_Rounds</td><td>noise 0%, sample 1</td><td>seed 42, draw 0</td><td>1.55</td><td>1.5496714153011233</td><td>3.29e-04</td></tr>
<tr><td>Figure 5c Data</td><td>D4</td><td>Consensus_Score</td><td>noise 0%, sample 1</td><td>seed 42, draw 1</td><td>0.9472</td><td>0.9472347139765762</td><td>-3.47e-05</td></tr>
<tr><td>Figure 5c Data</td><td>C51</td><td>Consensus_Rounds</td><td>noise 50%, sample 8</td><td>seed 42, draw 94</td><td>4.66</td><td>4.662762146403745</td><td>-2.76e-03</td></tr>
<tr><td>Figure 5c Data</td><td>D51</td><td>Consensus_Score</td><td>noise 50%, sample 8</td><td>seed 42, draw 95</td><td>0.5176</td><td>0.5175539536307516</td><td>4.60e-05</td></tr>
<tr><td>Figure 5d Data</td><td>D9</td><td>Uncertain_Pct</td><td>noise 50%</td><td>formula</td><td>52.98</td><td>52.97933307308239</td><td>6.67e-04</td></tr>
</table>

## Figures 2, 3b and 5c compared with Supplementary Data 1

`make_overlays.py` reads dots, lines and band edges from the article PDF's vector figures, calibrated on their own ticks.

| Panel | Element | Plotted | File values | File values with a plotted point | Plotted points without a file value | Tolerance |
|---|---|---|---|---|---|---|
| Fig. 2a | dots | 593 | 600 | 593 | 0 | ±0.02 percentage points |
| Fig. 2a | mean line (6 vertices) | 6 | 6 | 6 | – | ±0.02 percentage points |
| Fig. 2a | shaded band edges | 11 | 12 | 11 | – | ±0.01 percentage points |
| Fig. 2b | dots | 1195 | 1200 | 294 | 901 | ±0.02 percentage points |
| Fig. 2b | mean lines (18 vertices) | 18 | 18 | 0 | – | ±0.02 percentage points |
| Fig. 3b | dots | 35 | 35 | 0 | 35 | ±0.002 in x and ±0.0005 in y |
| Fig. 5c | dots (Consensus_Rounds) | 47 | 48 | 11 | 36 | ±0.01 rounds |
| Fig. 5c | mean markers | 6 | 6 | 0 | – | ±0.01 rounds |
| Fig. 3b | dots vs R set.seed(42) | 35 | 35 | 35 | 0 | ±0.002 in x and ±0.0005 in y |
| Fig. 5c | dots vs R set.seed(42) | 47 | 48 | 47 | 0 | ±0.01 rounds |

- **Fig. 2a** plots the file's values: every measured dot has one, and six of the 7 values without a dot repeat a value that has one. The line passes through Mean_Accuracy (not the run means, up to 1.01 points away), and the band edges equal CI_Lower and CI_Upper (largest difference 0.001), though the caption calls the band a standard deviation.
- **Fig. 2b** plots the same seed-123 recipe drawn in the order number of LLMs, difficulty, sample: 1,195 of those values have a dot (294 of the file's), and the mean lines equal their means (0.001; file means differ by up to 1.76 points). The caption's +22.4% and +38.0% match the plotted lines; the file gives +20.2% and +39.1%.
- **Fig. 3b** dots sit at the file's 35 x values but not its y values; R `set.seed(42); 0.45*(1-x) + rnorm(35, 0, 0.015)` gives all 35 (largest difference 5.9e-05).
- **Fig. 5c**: 11 of 48 file values have a dot and the mean markers differ by up to 0.13 rounds; R `set.seed(42)` with the same loop accounts for all 47 measured dots. Dot colours were not compared.

## Figure overlays

The article is CC BY-NC-ND 4.0, so these images are replots, not marked-up copies of the published panels: the file's values are red, the dot positions measured from the published figure are grey rings, and values generated by R `set.seed(42)` are black.

![Fig. 2: Supplementary Data 1 values and the dots measured from the published Fig. 2a and 2b, replotted](overlays/figure_2_replot.png)

Fig. 2 of Yang et al. 2026 (CC BY-NC-ND 4.0): dot positions measured from the published figure and replotted; no published pixels.

![Fig. 2b: distance from each value to the nearest published dot, file order and reordered draws](overlays/figure_2b_nearest_dot.png)

Fig. 2b of Yang et al. 2026 (CC BY-NC-ND 4.0): dot positions measured from the published figure; no published pixels.

![Figs. 3b and 5c: Supplementary Data 1 values, R set.seed(42) values and the dots measured from the published panels, replotted](overlays/figure_3b_5c_replot.png)

Figs. 3b and 5c of Yang et al. 2026 (CC BY-NC-ND 4.0): dot positions measured from the published figure and replotted; no published pixels.

## Blocks by seed

NumPy's legacy normal generator, two seeds (42 and 123), five blocks:

| seed | generator | sheet, column | cells | draws (0-based) | where |
|---|---|---|---|---|---|
| 42 | NumPy `np.random.normal` | Figure 2a Data, Accuracy | 600 | 0-599 (every draw) | C4:C603 |
| 42 | NumPy `np.random.normal` | Figure 3b Data, Hallucination_Probability | 35 | 0-34 (every draw) | B4:B38 |
| 42 | NumPy `np.random.normal` | Figure 5c Data, Consensus_Rounds | 48 | 0-94 (every other draw) | C4:C51 |
| 42 | NumPy `np.random.normal` | Figure 5c Data, Consensus_Score | 48 | 1-95 (every other draw) | D4:D51 |
| 123 | NumPy `np.random.normal` | Figure 2b Data, Accuracy | 1200 | 0-1199 (every draw) | D4:D1203 |
| total | | | 1931 | | |

Seed 42 restarts for Figs. 2a, 3b and 5c, so all three start from the same draws. No draws are skipped.

## Supporting observations

`python checks.py` prints these.

1. The Fig. 2a runs do not reproduce the sheet's own summary: for 1 LLM they average 0.5829 (Mean_Accuracy 0.593); 24 of those 100 sit exactly at the clip bounds 0.45 and 0.72; 292 of all 600 runs lie outside their own CI.
2. For 1 LLM the runs' mean ± SD is 58.29 ± 8.96%, against the plotted band 50–67%.
3. Fig. 2b: Easy holds samples 1–66, Medium 67–132, Hard 133–200.
4. Fig. 3a's last value is 0.045; the published panel labels it 4%.
5. Fig. 3b: r(x, y) = −0.980; its residuals are the same draws as Fig. 2a runs 1–35.
6. Fig. 4a Accuracy equals (Full_Matches + 0.5 × Partial_Matches)/Total_Entries in all 49 rows for both methods.
7. Fig. 5a, wrong-label injection at 30%: 70 for mLLMCelltype, 50.5 for GPTCelltype.
8. Fig. 5c has 8 rows per noise level; the Methods state 50 trials.
9. Fig. 5d Uncertain_Pct rises with noise (13.64, 27.97, 52.98 at 30–50%), while the caption notes "the counterintuitive reduction in “Uncertain” decisions at very high noise levels (40–50%)".
10–11. The block table and the figure comparison above.

## Earlier version

The bioRxiv preprint ([10.1101/2025.04.10.647852v1](https://doi.org/10.1101/2025.04.10.647852), posted 17 April 2025) shows the Fig. 2a curve as Extended Data Fig. 2a with a "confidence interval based on 100 independent replications", lines and band only. Its Extended Data Fig. 4 caption states Fig. 5 recipe constants: "individual consensus attempts (n = 8 per noise level)", "standard deviation increasing from 0.1 to 0.35", "from 1.5 deliberation rounds at baseline to 4.8 deliberation rounds at 50% noise levels", "exponential decay rate −0.045" and "non-linear growth with exponent 1.8". The published version describes the same panels as "50 independent trials at each noise level".

## Not explained

- Why the file and three of the figures hold different draws of the same recipes.
- Fig. 2a: one value (6 LLMs, run with 73.79%) has no measured dot, possibly hidden behind another dot.
- Fig. 2b: the 5 values whose reordered draw has no measured dot are probably hidden behind other dots; this was not confirmed.
- Fig. 5c: one of the 48 R-generated values has no measured dot; the colour of the dots (Consensus_Score) was not compared.
- Fig. 3a's four values follow no generator found here.

## Open checks

- The authors' reproducibility repository (https://github.com/cafferychen777/mLLMCelltype_Reproducibility, named in Code availability) was not available to this review. A person should check whether it generates these sheets.
- What the "ACTUAL DATA" label on the Fig. 4a sheet means for the other sheets.
- The Peer Review File describes “1 LLM” as "Average performance across all six individual LLMs when used independently (each run 100 times, then averaged)."; it was not read further.

## Technical notes

- NumPy's legacy normal (polar method) is counted here one value per draw; the Fig. 5c loop puts rounds on even draws and scores on odd draws. Clipped values still use one draw.
- Values are compared at the sheet's printed precision.
- R's `rnorm` (inversion on Mersenne Twister) differs from NumPy's for the same seed; `rngdetect`'s screen also found the plotted Fig. 3b residuals as `r_mt:normal`, seed 42 (`screen/`).
- Supplementary Data 2 (`42003_2026_10420_MOESM5_ESM.xlsx`, per-dataset and sensitivity results) was screened in nine parts of at most three columns; no part matched a generator (`screen/`).

## Status

- Found with `rngdetect` version 0.6.1 (Europe PMC table screen, 2026-12-20).
- Reviewer verdict: *pending*.
- The authors and the journal have not been contacted.
- This repository documents a reproducible numerical match and does not establish how or why the values entered the paper.

## About this reproduction

> This repository documents one paper. A short script reproduces values that the paper
> presents as data or results exactly from a standard random-number generator with a
> well-known seed. The scripts are self-contained (NumPy, and MATLAB/GNU Octave or R where the
> authors probably used that language), so you do not need to trust any detection tool: run
> them and compare the output with the published values.
>
> The match was replayed independently and reviewed against the paper's text. The scripts and
> this write-up were prepared with AI assistance (Claude Opus 5.5); `replay.py` fails unless every
> cell it reports as reproduced equals the published value, and any published cell that does
> not reproduce is listed under "Not explained".
>
> **Reading it.** A reproduced column shows that the published numbers equal a generator's
> output. It does not show how they got there. There can be innocent explanations, such as a
> placeholder table left in by mistake, a disclosed simulation we missed, or undisclosed
> anonymisation. The sections above state what the paper says about the values and what is
> still unexplained.

<!-- rngdetect-kit:start -->
## Generator details

Every block the `rngdetect` screen matched in this paper, with the call that regenerates it.
`rngdetect_replay_kit/` replays each block in a fresh session and checks it cell by cell against the
published values (`published_values.csv` gives each value's sheet and cell). The kit is
written automatically from the screen's fits and covers only those blocks; the sections above
cover the rest of the reproduction.

| block | where | Python (NumPy) | MATLAB / R | stream positions | values reproduced |
|---|---|---|---|---|---|
| F1B1 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.757999, 0.022224, 600)` | — | 500–599 | 100 of 100 |
| F1B2 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.714001, 0.051853, 374)` | — | 324–373 | 50 of 50 |
| F1B3 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.735, 0.03704, 431)` | — | 400–430 | 30 of 30 |
| F1B4 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.735, 0.03703, 471)` | — | 443–470 | 28 of 28 |
| F1B5 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.73501, 0.03704, 500)` | — | 472–499 | 27 of 27 |
| F1B6 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.714, 0.05185, 323)` | — | 300–322 | 23 of 23 |
| F1B7 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.593, 0.12594, 100)` | — | 83–99 | 16 of 16 |
| F1B8 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.692, 0.07407, 300)` | — | 286–299 | 14 of 14 |
| F1B9 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.593, 0.1259, 47)` | — | 32–46 | 11 of 11 |
| F1B10 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.69199, 0.07405, 248)` | — | 237–247 | 11 of 11 |
| F1B11 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.59299, 0.1259, 20)` | — | 7–19 | 10 of 10 |
| F1B12 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.692001, 0.074076, 220)` | — | 210–219 | 10 of 10 |
| F1B13 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.692, 0.07408, 234)` | — | 224–233 | 10 of 10 |
| F1B14 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.692, 0.07407, 282)` | — | 272–281 | 10 of 10 |
| F1B15 | 42003_2026_10420_MOESM4_ESM.xlsx  | `np.random.seed(42)`, then `np.random.normal(0.73498, 0.03703, 442)` | — | 432–441 | 10 of 10 |

- **Stream positions** are 0-based draws after seeding. A block starting at position *k* takes
  the values that follow the first *k* draws; the code draws through the block's last position
  and keeps the block's slice (see `replay.py`).
- **Consecutive blocks.** Blocks under one seed whose positions follow on from each other are
  consistent with one run of the generator drawing them in order.
- **Normal draws** count standard-normal values (NumPy's legacy polar method, generated in pairs).
<!-- rngdetect-kit:end -->

## Files

| File | Contents |
|---|---|
| `fig*.csv` | transcriptions of Supplementary Data 1, one per sheet, with `sheet_row` |
| `replay.py` | regenerates every compared cell with NumPy and writes `compare.csv` |
| `compare.csv` | published, generated and difference for all 2,068 cells |
| `replay.R` | the Fig. 3b and 5c values plotted, from R `set.seed(42)`; writes `r_figure_values.csv`, `compare_figure_R.csv` |
| `checks.py` | the supporting observations |
| `make_overlays.py` | measures the published figures; writes `figure_points.csv`, `figure_comparison.csv`, `overlays/` |
| `overlays/` | replots of Figs. 2, 3b and 5c |
| `screen/` | `rngdetect` screen inputs and outputs |
| `requirements.txt` | Python packages |
| `rngdetect_replay_kit/` | the `rngdetect` replay kit: `published_values.csv` (each matched value with its sheet and cell), `replay.py`, and the `compare.csv` they write |

## Run

```
pip install -r requirements.txt
python replay.py
python checks.py
Rscript replay.R
python make_overlays.py
cd rngdetect_replay_kit && python replay.py
```

`make_overlays.py` needs the article PDF in `sources/` (`10.1038--s42003-026-10420-8.pdf`, from PMC); it is not included.

**Funding stated** (Funding). "The work is supported by the National Institute of Health R01GM144351 (Chen & Zhang), National Science Foundation DMS1830392, DMS2113359, DMS1811747 (Zhang), National Science Foundation DMS2113360, and Mayo Clinic Center for Individualized Medicine (Chen)."
