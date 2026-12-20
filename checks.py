"""Consistency checks on Supplementary Data 1 that need no generator search.

Reads the transcribed sheets (fig*.csv) and, for observation 11, figure_comparison.csv
(written by make_overlays.py). Prints numbered observations.
"""
import csv
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def read(name):
    with open(HERE / name, newline="") as f:
        return list(csv.DictReader(f))


def head(n, text):
    print(f"\n{n}. {text}")


runs = read("fig2a_runs.csv")
summ = {int(r["Number_of_LLMs"]): r for r in read("fig2a_summary.csv")}
acc = {k: np.array([float(r["Accuracy"]) for r in runs if int(r["Number_of_LLMs"]) == k]) for k in range(1, 7)}

head(1, "Fig. 2a runs against the sheet's own Summary Statistics (rows 609-614)")
print("   LLMs  n   mean    SD     min     max   distinct | Mean_Accuracy CI_Lower CI_Upper | (CI_Upper-CI_Lower)/1.35 | at CI_Lower-0.05 / CI_Upper+0.05")
for k in range(1, 7):
    a, s = acc[k], summ[k]
    lo, hi, m = float(s["CI_Lower"]), float(s["CI_Upper"]), float(s["Mean_Accuracy"])
    print(f"   {k}   {len(a)}  {a.mean():.4f} {a.std(ddof=1):.4f} {a.min():.4f} {a.max():.4f}  {len(set(a)):3d}    |"
          f"    {m:.3f}       {lo:.2f}     {hi:.2f}   |        {(hi - lo) / 1.35:.5f}         |"
          f"   {np.sum(np.isclose(a, lo - 0.05))} / {np.sum(np.isclose(a, hi + 0.05))}")
outside = sum(int(np.sum((acc[k] < float(summ[k]["CI_Lower"])) | (acc[k] > float(summ[k]["CI_Upper"])))) for k in range(1, 7))
print(f"   Runs outside their own [CI_Lower, CI_Upper]: {outside} of 600.")

head(2, "Fig. 2a: what the published line and band show (figure_comparison.csv) against the runs")
for k in range(1, 7):
    a = acc[k]
    print(f"   {k} LLM{'s' if k > 1 else ' '}: mean of runs ± SD = {100 * a.mean():.2f} ± {100 * a.std(ddof=1):.2f} %  "
          f"({100 * (a.mean() - a.std(ddof=1)):.2f}-{100 * (a.mean() + a.std(ddof=1)):.2f});  "
          f"Mean_Accuracy {100 * float(summ[k]['Mean_Accuracy']):.1f}, CI {100 * float(summ[k]['CI_Lower']):.0f}-{100 * float(summ[k]['CI_Upper']):.0f}")

rows2b = read("fig2b_difficulty.csv")
head(3, "Fig. 2b group means and the caption's '+22.4% and +38.0%' (Medium, Hard, 1 to 6 LLMs)")
counts = Counter(r["Difficulty"] for r in rows2b)
samples = {d: sorted({int(r["Sample_ID"]) for r in rows2b if r["Difficulty"] == d}) for d in counts}
print("   samples: " + ", ".join(f"{d} {len(samples[d])} (IDs {samples[d][0]}-{samples[d][-1]})" for d in ("Easy", "Medium", "Hard")))
CURVE = {"Easy": (0.95, 0.25, 0.30), "Medium": (0.85, 0.25, 0.35), "Hard": (0.65, 0.32, 0.45)}
for d in ("Easy", "Medium", "Hard"):
    g = {k: np.array([float(r["Accuracy"]) for r in rows2b if r["Difficulty"] == d and int(r["Number_of_LLMs"]) == k]) for k in range(1, 7)}
    top, drop, rate = CURVE[d]
    c1, c6 = top - drop * np.exp(-rate), top - drop * np.exp(-6 * rate)
    print(f"   {d:6s} file means 1..6 LLMs: " + " ".join(f"{100 * g[k].mean():.2f}" for k in range(1, 7))
          + f" | change 1->6: {100 * (g[6].mean() / g[1].mean() - 1):+.1f}% relative, {100 * (g[6].mean() - g[1].mean()):+.1f} points"
          + f" | recipe means: {100 * (c6 / c1 - 1):+.1f}% relative, {100 * (c6 - c1):+.1f} points")
pts = read("figure_points.csv")
for d in ("Easy", "Medium", "Hard"):
    v = [float(r["value"]) for r in pts if r["panel"] == "2b" and r["kind"] == "line vertex" and r["group"] == d]
    print(f"   {d:6s} published line (figure_points.csv): " + " ".join(f"{a:.2f}" for a in v)
          + f" | change 1->6: {100 * (v[5] / v[0] - 1):+.1f}% relative, {v[5] - v[0]:+.1f} points")

head(4, "Fig. 3a Data")
for r in read("fig3a_rounds.csv"):
    print(f"   {r['Stage']:8s} {r['Hallucination_Probability']}")
print("   Round 3 is 0.045 in the sheet; the published panel labels it '4%'.")

rows3 = read("fig3b_consensus.csv")
x = np.array([float(r["Consensus_Score"]) for r in rows3]); y = np.array([float(r["Hallucination_Probability"]) for r in rows3])
head(5, "Fig. 3b Data")
xs = np.concatenate([np.linspace(0.45, 0.60, 10), np.linspace(0.60, 0.80, 15), np.linspace(0.80, 0.95, 10)])
print(f"   {len(x)} points; Consensus_Score equals three evenly spaced runs rounded to 4 decimals "
      f"(0.45-0.60 in 10, 0.60-0.80 in 15, 0.80-0.95 in 10): {int(np.sum(np.round(xs, 4) == x))} of {len(x)}; "
      f"x values that occur twice: {', '.join(f'{v:g}' for v, c in sorted(Counter(x).items()) if c > 1)}")
res = y - 0.45 * (1 - x)
print(f"   Hallucination_Probability - 0.45*(1 - Consensus_Score): mean {res.mean():+.4f}, SD {res.std(ddof=1):.4f}; "
      f"Pearson r(x, y) = {np.corrcoef(x, y)[0, 1]:.3f}")
z1 = (acc[1][:35] - float(summ[1]["Mean_Accuracy"])) / ((float(summ[1]["CI_Upper"]) - float(summ[1]["CI_Lower"])) / 1.35)
free = (acc[1][:35] > float(summ[1]["CI_Lower"]) - 0.05 + 1e-9) & (acc[1][:35] < float(summ[1]["CI_Upper"]) + 0.05 - 1e-9)
print(f"   Same draws as Fig. 2a runs 1-35 (1 LLM): r between those runs (unclipped ones, {free.sum()}) and the Fig. 3b residuals = "
      f"{np.corrcoef(z1[free], res[free])[0, 1]:.6f}")

head(6, "Fig. 4a Data: Accuracy = (Full_Matches + 0.5 x Partial_Matches) / Total_Entries, rounded to 4 decimals")
rows4 = read("fig4a_benchmark.csv")
for m in ("mLLMCelltype", "GPTCelltype"):
    ok = sum(round((int(r[f"{m}_Full_Matches"]) + 0.5 * int(r[f"{m}_Partial_Matches"])) / int(r["Total_Entries"]), 4) == float(r[f"{m}_Accuracy"]) for r in rows4)
    mean = np.mean([float(r[f"{m}_Accuracy"]) for r in rows4])
    print(f"   {m:12s}: {ok} of {len(rows4)} rows; mean accuracy over the {len(rows4)} datasets {mean:.4f}")
print("   The workbook's contents sheet labels only this sheet 'ACTUAL DATA'.")

head(7, "Fig. 5a/5b/5d Data are exact formulas (replay.py, 'formula' rows of compare.csv)")
r5a = read("fig5a_noise_types.csv")
for r in r5a:
    if r["Noise_Level"] == "30" and r["Noise_Type"].startswith("Wrong"):
        print(f"   Wrong Cell Type Label Injection at 30%: mLLMCelltype {r['mLLMCelltype_Accuracy']}, GPTCelltype {r['GPTCelltype_Accuracy']} "
              "(caption: 'decreased by approximately 30%, compared to a 49.5% decrease')")
print("   5a: 100 - rate x noise; rates mLLMCelltype 0.45/1.00/0.75/0.85, GPTCelltype 0.85/1.65/1.35/1.45 per % noise")
print("   5b: 100 - rate x noise - c x max(0, noise-30)^1.5; rates 0.25/0.65/0.95 and 0.55/1.10/1.60, c = 0.01 and 0.03")
print("   5d: Direct 95 exp(-0.045 L); After 1.5 L (L<=30) else 45 - 0.8 (L-30); Uncertain 5 + 0.2 L (L<=30) else 11 + 0.15 (L-30)^1.8; each / sum x 100")

rows5 = read("fig5c_rounds.csv")
head(8, "Fig. 5c Data per noise level (8 rows each)")
for L in sorted({int(r["Noise_Level"]) for r in rows5}):
    rr = np.array([float(r["Consensus_Rounds"]) for r in rows5 if int(r["Noise_Level"]) == L])
    ss = np.array([float(r["Consensus_Score"]) for r in rows5 if int(r["Noise_Level"]) == L])
    print(f"   {L:2d}%: n {len(rr)}, rounds mean {rr.mean():.3f} SD {rr.std(ddof=1):.3f}; score mean {ss.mean():.4f} SD {ss.std(ddof=1):.4f}")
print("   Methods: 'we performed 50 independent trials at each noise level'.")

rows5d = read("fig5d_decisions.csv")
head(9, "Fig. 5d Data: Uncertain_Pct by noise level")
print("   " + ", ".join(f"{r['Noise_Level']}%: {r['Uncertain_Pct']}" for r in rows5d))
print("   Caption: 'Note the counterintuitive reduction in \"Uncertain\" decisions at very high noise levels (40-50%)'.")

head(10, "Blocks by seed (from compare.csv; markdown rows for the README)")
cmp_rows = [r for r in read("compare.csv") if r["source"] != "formula"]
print("   | seed | generator | sheet, column | cells | draws (0-based) | where |")
print("   |---|---|---|---|---|---|")
tot = 0
for seed in sorted({r["source"] for r in cmp_rows}, key=lambda t: int(t.split()[1])):
    for sheet in sorted({r["sheet"] for r in cmp_rows if r["source"] == seed}):
        for col in sorted({r["column"] for r in cmp_rows if r["source"] == seed and r["sheet"] == sheet}):
            g = [r for r in cmp_rows if r["source"] == seed and r["sheet"] == sheet and r["column"] == col]
            draws = sorted(int(r["draw"]) for r in g)
            step = "every draw" if all(b - a == 1 for a, b in zip(draws, draws[1:])) else "every other draw"
            cells = sorted(g, key=lambda r: int(r["cell"][1:]))
            tot += len(g)
            print(f"   | {seed.split()[1]} | NumPy `np.random.normal` | {sheet}, {col} | {len(g)} | {draws[0]}-{draws[-1]} ({step}) | "
                  f"{cells[0]['cell']}:{cells[-1]['cell']} |")
print(f"   | total | | | {tot} | | |")
head(11, "Figures compared with the file (figure_comparison.csv, from make_overlays.py)")
for r in read("figure_comparison.csv"):
    print(f"   {r['panel']:8s} {r['element']:26s} plotted {r['plotted']:>5s}, file {r['file_values']:>5s}, agree {r['file_values_with_plotted_point']:>5s} "
          f"({r['tolerance']}); {r['note']}")
unmatched = [r for r in read("figure_comparison.csv") if r["panel"] == "Fig. 2a" and r["element"] == "dots"][0]
print(f"   Fig. 2a file values without an extracted dot: {unmatched['unmatched_file_values']}")
