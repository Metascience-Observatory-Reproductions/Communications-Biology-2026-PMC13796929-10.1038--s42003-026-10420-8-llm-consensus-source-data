"""Regenerate the values of Supplementary Data 1 (42003_2026_10420_MOESM4_ESM.xlsx) of
Yang, Zhang & Chen, Communications Biology 9:1577 (2026), and compare every cell.

NumPy only (legacy np.random.seed / np.random.normal, whose stream has not changed between
NumPy versions). Reads the transcribed sheets (fig*.csv), writes compare.csv, and exits
non-zero unless every cell listed below equals the generated value at the printed precision.

Cells made by the generator:
  Figure 2a Data   Accuracy                      600  np.random.seed(42)
  Figure 2b Data   Accuracy                     1200  np.random.seed(123)
  Figure 3b Data   Hallucination_Probability      35  np.random.seed(42)
  Figure 5c Data   Consensus_Rounds, _Score       96  np.random.seed(42)
Cells that follow a formula with no random part:
  Figure 3b Data   Consensus_Score                35
  Figure 5a Data   both accuracy columns          48
  Figure 5b Data   both accuracy columns          36
  Figure 5d Data   the three percentage columns   18
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROWS = []          # one dict per compared cell


def read(name):
    with open(HERE / name, newline="") as f:
        return list(csv.DictReader(f))


def add(sheet, col_letter, row, label, column, published, generated, decimals,
        source, draw="", note=""):
    ROWS.append(dict(sheet=sheet, cell=f"{col_letter}{row}", label=label, column=column,
                     source=source, draw=draw, note=note, published=published,
                     generated=generated, decimals=decimals))


# ---------------------------------------------------------------- Figure 2a Data
# 100 runs per number of LLMs, drawn from N(Mean_Accuracy, (CI_Upper - CI_Lower) / 1.35)
# and clipped to [CI_Lower - 0.05, CI_Upper + 0.05]; the six (mean, CI) rows are the
# sheet's own "Summary Statistics" table (rows 609-614).
summary = {int(r["Number_of_LLMs"]): r for r in read("fig2a_summary.csv")}
runs = read("fig2a_runs.csv")
np.random.seed(42)
gen2a = {}
for n in range(1, 7):
    mean = float(summary[n]["Mean_Accuracy"])
    lo = float(summary[n]["CI_Lower"])
    hi = float(summary[n]["CI_Upper"])
    raw = np.random.normal(mean, (hi - lo) / 1.35, 100)
    gen2a[n] = (raw, np.clip(raw, lo - 0.05, hi + 0.05), lo - 0.05, hi + 0.05)
for r in runs:
    n, i = int(r["Number_of_LLMs"]), int(r["Run_ID"]) - 1
    raw, val, lo, hi = gen2a[n]
    note = "clipped to lower bound" if raw[i] < lo else "clipped to upper bound" if raw[i] > hi else ""
    add("Figure 2a Data", "C", r["sheet_row"], f"{n} LLM{'s' if n > 1 else ''}, run {i + 1}", "Accuracy",
        r["Accuracy"], float(val[i]), 4, "seed 42", (n - 1) * 100 + i, note)

# ---------------------------------------------------------------- Figure 2b Data
# 200 samples (Easy 1-66, Medium 67-132, Hard 133-200) x 6 numbers of LLMs, in sheet row
# order: mean = top - drop * exp(-rate * n), SD = 0.09 - 0.01 * n, then clipped.
CURVE = {  # difficulty: (top, drop, rate, lower bound, upper bound)
    "Easy": (0.95, 0.25, 0.30, 0.65, 0.97),
    "Medium": (0.85, 0.25, 0.35, 0.55, 0.87),
    "Hard": (0.65, 0.32, 0.45, 0.40, 0.67),
}
np.random.seed(123)
for k, r in enumerate(read("fig2b_difficulty.csv")):
    top, drop, rate, lo, hi = CURVE[r["Difficulty"]]
    n = int(r["Number_of_LLMs"])
    raw = np.random.normal(top - drop * np.exp(-rate * n), 0.09 - 0.01 * n)
    note = "clipped to lower bound" if raw < lo else "clipped to upper bound" if raw > hi else ""
    add("Figure 2b Data", "D", r["sheet_row"], f"sample {r['Sample_ID']} {r['Difficulty']}, {n} LLM{'s' if n > 1 else ''}",
        "Accuracy", r["Accuracy"], float(np.clip(raw, lo, hi)), 4, "seed 123", k, note)

# ---------------------------------------------------------------- Figure 3b Data
# x: three evenly spaced runs; y = 0.45 * (1 - x) + N(0, 0.015)
rows3b = read("fig3b_consensus.csv")
x = np.concatenate([np.linspace(0.45, 0.60, 10), np.linspace(0.60, 0.80, 15),
                    np.linspace(0.80, 0.95, 10)])
np.random.seed(42)
y = 0.45 * (1 - x) + np.random.normal(0, 0.015, 35)
for i, r in enumerate(rows3b):
    add("Figure 3b Data", "A", r["sheet_row"], f"point {i + 1}", "Consensus_Score",
        r["Consensus_Score"], float(x[i]), 4, "formula")
    add("Figure 3b Data", "B", r["sheet_row"], f"point {i + 1}", "Hallucination_Probability",
        r["Hallucination_Probability"], float(y[i]), 4, "seed 42", i)

# ---------------------------------------------------------------- Figure 5c Data
# 8 samples per noise level; for each sample one draw for rounds, then one for the score.
ROUNDS = {0: (1.5, 0.10), 10: (2.0, 0.15), 20: (2.6, 0.20), 30: (3.2, 0.25), 40: (4.1, 0.30), 50: (4.8, 0.35)}
SCORE = {0: (0.95, 0.02), 10: (0.91, 0.03), 20: (0.86, 0.04), 30: (0.80, 0.05), 40: (0.72, 0.06), 50: (0.62, 0.07)}
np.random.seed(42)
for i, r in enumerate(read("fig5c_rounds.csv")):
    level = int(r["Noise_Level"])
    rounds = np.random.normal(*ROUNDS[level])
    score = np.random.normal(*SCORE[level])
    label = f"noise {level}%, sample {r['Sample_ID']}"
    add("Figure 5c Data", "C", r["sheet_row"], label, "Consensus_Rounds", r["Consensus_Rounds"],
        float(rounds), 2, "seed 42", 2 * i)
    add("Figure 5c Data", "D", r["sheet_row"], label, "Consensus_Score", r["Consensus_Score"],
        float(score), 4, "seed 42", 2 * i + 1)

# ---------------------------------------------------------------- Figure 5a/5b/5d Data (formulas)
RATE_5A = {"Housekeeping Gene Injection": (0.45, 0.85), "Wrong Cell Type Label Injection": (1.00, 1.65),
           "Random Gene Injection": (0.75, 1.35), "Marker Gene Random Loss": (0.85, 1.45)}
for r in read("fig5a_noise_types.csv"):
    L = int(r["Noise_Level"]); m, g = RATE_5A[r["Noise_Type"]]
    label = f"{r['Noise_Type']}, noise {L}%"
    add("Figure 5a Data", "C", r["sheet_row"], label, "mLLMCelltype_Accuracy", r["mLLMCelltype_Accuracy"], 100 - m * L, 2, "formula")
    add("Figure 5a Data", "D", r["sheet_row"], label, "GPTCelltype_Accuracy", r["GPTCelltype_Accuracy"], 100 - g * L, 2, "formula")

RATE_5B = {"Major Cell Types": (0.25, 0.55), "Cell Subtypes": (0.65, 1.10), "Rare Cell Types": (0.95, 1.60)}
for r in read("fig5b_cell_types.csv"):
    L = int(r["Noise_Level"]); m, g = RATE_5B[r["Cell_Type_Category"]]
    extra = max(0, L - 30) ** 1.5
    label = f"{r['Cell_Type_Category']}, noise {L}%"
    add("Figure 5b Data", "C", r["sheet_row"], label, "mLLMCelltype_Accuracy", r["mLLMCelltype_Accuracy"], 100 - m * L - 0.01 * extra, 2, "formula")
    add("Figure 5b Data", "D", r["sheet_row"], label, "GPTCelltype_Accuracy", r["GPTCelltype_Accuracy"], 100 - g * L - 0.03 * extra, 2, "formula")

for r in read("fig5d_decisions.csv"):
    L = int(r["Noise_Level"])
    direct = 95 * np.exp(-0.045 * L)
    after = 1.5 * L if L <= 30 else 45 - 0.8 * (L - 30)
    unsure = 5 + 0.2 * L if L <= 30 else 11 + 0.15 * (L - 30) ** 1.8
    total = direct + after + unsure
    for col, letter, v in (("Direct_Consensus_Pct", "B", direct), ("Consensus_After_Discussion_Pct", "C", after),
                           ("Uncertain_Pct", "D", unsure)):
        add("Figure 5d Data", letter, r["sheet_row"], f"noise {L}%", col, r[col], float(100 * v / total), 2, "formula")

# ---------------------------------------------------------------- compare and report
fields = ["sheet", "cell", "label", "column", "source", "draw", "note", "published", "generated", "diff"]
bad = []
with open(HERE / "compare.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for c in ROWS:
        pub, gen = float(c["published"]), float(c["generated"])
        d = pub - gen
        if round(gen, c["decimals"]) != pub:
            bad.append(c)
        w.writerow({**{k: c[k] for k in fields if k in c}, "generated": repr(gen),
                    "diff": "0" if d == 0 else f"{d:.2e}"})

print("Supplementary Data 1 (42003_2026_10420_MOESM4_ESM.xlsx), every value compared at its printed precision")
groups = {}
for c in ROWS:
    key = (c["sheet"], c["column"], c["source"])
    ok = round(float(c["generated"]), c["decimals"]) == float(c["published"])
    n, k = groups.get(key, (0, 0))
    groups[key] = (n + 1, k + ok)
for (sheet, col, src), (n, k) in groups.items():
    print(f"  {sheet:15s} {col:31s} {src:9s} {k:5d} of {n:5d}")
gen_rows = [c for c in ROWS if c["source"] != "formula"]
n_gen_ok = sum(round(float(c["generated"]), c["decimals"]) == float(c["published"]) for c in gen_rows)
print(f"\nGenerator cells: {n_gen_ok} of {len(gen_rows)}; formula cells: "
      f"{len(ROWS) - len(gen_rows) - sum(c['source'] == 'formula' for c in bad)} of {len(ROWS) - len(gen_rows)}")
for c in bad[:20]:
    print("MISMATCH", c["sheet"], c["cell"], c["published"], c["generated"])
print(f"{len(ROWS) - len(bad)} of {len(ROWS)} cells reproduced ({n_gen_ok} of {len(gen_rows)} by the generator).")
sys.exit(1 if bad else 0)
