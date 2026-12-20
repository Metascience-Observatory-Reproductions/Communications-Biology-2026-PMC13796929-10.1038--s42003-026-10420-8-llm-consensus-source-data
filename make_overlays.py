"""Compare Supplementary Data 1 with the published Figs. 2a, 2b, 3b and 5c.

Reads the article PDF (sources/10.1038--s42003-026-10420-8.pdf, PMC Open Access copy of
PMC13796929), the transcribed sheets (fig*.csv) and compare.csv (from replay.py). Writes:

  figure_points.csv      every plotted dot, line vertex and mean marker read from the PDF
  figure_comparison.csv  per-panel counts
  overlays/figure_<N>_replot.png    committed: the file's values and the dot positions
                                    measured from the panel, drawn afresh (no published pixels)
  sources/overlays_local/figure_<N>_overlay.png   not committed: the same on the published
                                    panel (the article is CC BY-NC-ND 4.0)

The figures are vector graphics. Their semi-transparent dots were flattened into many
fragments, so each dot's centre is recovered from its circular arcs: three points of every
Bezier arc give a circumcentre; arcs whose radius equals the panel's marker radius are kept
and centres within 0.05 pt are merged. Axis calibration uses the tick marks' positions from the
PDF; the tick labels are drawn as glyph outlines, so their values are written below as read
from the figure. Nothing is fitted to the data.
"""
import csv
from collections import defaultdict
from pathlib import Path

import fitz  # PyMuPDF
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
PDF = HERE / "sources" / "10.1038--s42003-026-10420-8.pdf"
OUT = HERE / "overlays"
LOCAL = HERE / "sources" / "overlays_local"


def llms(k):
    return "1 LLM" if k == 1 else f"{k} LLMs"


# Panels: page (1-based), plot-area box in PDF points, marker radius, and two labelled
# ticks per calibrated axis: (PDF coordinate of the tick mark, label value as printed).
PANELS = {
    "2a": dict(page=4, box=(112.18, 56.61, 296.41, 194.37), radius=1.019, fill_min=0.45,
               y_ticks=((177.15, 50.0), (73.83, 80.0)),            # "50" and "80" (%)
               x_first=125.24, x_step=31.61),                       # "1 LLMs" ... "6 LLMs"
    "2b": dict(page=4, box=(326.14, 56.61, 510.37, 194.37), radius=0.832, fill_min=0.45,
               y_ticks=((194.37, 40.0), (56.61, 100.0)),           # "40" and "100" (%)
               x_first=338.34, x_step=31.98),
    "3b": dict(page=4, box=(328.5, 355.9, 462.44, 439.21), radius=(1.095, 1.58), fill_min=None,
               y_ticks=((433.64, 0.0), (361.47, 0.35)),            # "0%" and "35%"
               x_ticks=((334.59, 0.40), (456.35, 1.00))),          # "40%" and "100%"
    "5c": dict(page=6, box=(90.45, 238.66, 245.05, 371.89), radius=1.05, fill_min=None,
               y_ticks=((350.54, 2.0), (252.61, 5.0)),             # "2" and "5" rounds
               x_ticks=((93.47, 0.0), (242.02, 50.0))),            # "0%" and "50%"
}
TOL = {"2a": 0.02, "2b": 0.02, "3b": 0.0005, "5c": 0.01}   # in the file's units (% for 2a/2b)


def calib(ticks):
    (p0, v0), (p1, v1) = ticks
    return lambda p: v0 + (np.asarray(p) - p0) * (v1 - v0) / (p1 - p0)


def inv_calib(ticks):
    (p0, v0), (p1, v1) = ticks
    return lambda v: p0 + (np.asarray(v) - v0) * (p1 - p0) / (v1 - v0)


def arc_centres(items, radii):
    out = []
    for it in items:
        if it[0] != "c":
            continue
        p0, p1, p2, p3 = [np.array([q.x, q.y]) for q in it[1:5]]
        if np.hypot(*(p3 - p0)) < 0.4:
            continue
        m = 0.125 * p0 + 0.375 * p1 + 0.375 * p2 + 0.125 * p3
        (ax, ay), (bx, by), (cx, cy) = p0, m, p3
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-9:
            continue
        ux = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
        uy = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
        r = np.hypot(ax - ux, ay - uy)
        if any(abs(r - R) < 0.01 for R in radii):
            out.append((ux, uy))
    return out


def dots(page, spec):
    radii = spec["radius"] if isinstance(spec["radius"], tuple) else (spec["radius"],)
    x0, y0, x1, y1 = spec["box"]
    cs = []
    for dr in page.get_drawings():
        r = dr["rect"]
        fill = dr.get("fill")
        if dr["type"] != "f" or not fill or r.width > 2 * max(radii) + 0.1 or r.height > 2 * max(radii) + 0.1:
            continue
        if not (x0 - 2 < r.x0 and r.x1 < x1 + 2 and y0 - 2 < r.y0 and r.y1 < y1 + 2):
            continue
        if spec["fill_min"] is not None and min(fill) < spec["fill_min"]:
            continue
        if spec["fill_min"] is None and max(fill) - min(fill) < 0.05 and max(fill) < 0.2:
            continue          # black outline fragments of the 3b markers / regression line
        cs += arc_centres(dr["items"], radii)
    cs = np.array(cs)
    used = np.zeros(len(cs), bool)
    merged = []
    for i in np.argsort(cs[:, 0]):
        if used[i]:
            continue
        grp = (np.hypot(*(cs - cs[i]).T) < 0.05) & ~used
        used |= grp
        merged.append(cs[grp].mean(0))
    return np.array(merged)


def match(file_vals, plot_vals, tol):
    """One-to-one: each file value takes the nearest unused plotted value within tol."""
    plot_vals = np.asarray(plot_vals, float)
    used = np.zeros(len(plot_vals), bool)
    hit = np.zeros(len(file_vals), bool)
    for i in np.argsort(file_vals):
        free = np.where(~used & (np.abs(plot_vals - file_vals[i]) <= tol))[0]
        if len(free):
            j = free[np.argmin(np.abs(plot_vals[free] - file_vals[i]))]
            used[j] = hit[i] = True
    return hit, used


def read(name):
    with open(HERE / name, newline="") as f:
        return list(csv.DictReader(f))


compare = defaultdict(dict)
for r in read("compare.csv"):
    compare[r["sheet"]][r["cell"]] = r
doc = fitz.open(PDF)
POINTS, COMP = [], []
OUT.mkdir(exist_ok=True)
LOCAL.mkdir(parents=True, exist_ok=True)


def record(panel, kind, x_pt, y_pt, value, group=""):
    POINTS.append(dict(panel=panel, kind=kind, group=group, x_pt=round(float(x_pt), 3),
                       y_pt=round(float(y_pt), 3), value=round(float(value), 4)))


def lines_and_markers(page, box, colors):
    """Polyline vertices and markers (3.3 pt squares/circles) of the given stroke colours."""
    x0, y0, x1, y1 = box
    out = defaultdict(list)
    for dr in page.get_drawings():
        r = dr["rect"]
        if not (x0 - 4 < r.x0 and r.x1 < x1 + 4 and y0 - 4 < r.y0 and r.y1 < y1 + 4):
            continue
        col = dr.get("color")
        if dr["type"] == "s" and col is not None and len(dr["items"]) == 5:
            key = tuple(round(c, 2) for c in col)
            if key in colors:
                pts = [dr["items"][0][1]] + [it[2] for it in dr["items"]]
                out[colors[key]] = [(p.x, p.y) for p in pts]
    return out


def local_overlay(panel, spec, draw, title):
    page = doc[spec["page"] - 1]
    x0, y0, x1, y1 = spec["box"]
    clip = fitz.Rect(x0 - 35, y0 - 12, x1 + 8, y1 + 22)
    pix = page.get_pixmap(clip=clip, dpi=432)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    fig, axs = plt.subplots(1, 2, figsize=(14, 14 * img.shape[0] / img.shape[1] / 2 + 0.8))
    for ax in axs:
        ax.imshow(img, extent=(clip.x0, clip.x1, clip.y1, clip.y0))
        ax.set_axis_off()
    axs[0].set_title("published")
    draw(axs[1])
    axs[1].set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(LOCAL / f"figure_{panel}_overlay.png", dpi=110)
    plt.close(fig)


# ------------------------------------------------------------------ Fig. 2a
spec = PANELS["2a"]
page = doc[spec["page"] - 1]
yv, ypt = calib(spec["y_ticks"]), inv_calib(spec["y_ticks"])
D = dots(page, spec)
k_of = np.round((D[:, 0] - spec["x_first"]) / spec["x_step"]).astype(int) + 1
vals = yv(D[:, 1])
for (x, y), k, v in zip(D, k_of, vals):
    record("2a", "dot", x, y, v, llms(k))
runs = read("fig2a_runs.csv")
summ = {int(r["Number_of_LLMs"]): r for r in read("fig2a_summary.csv")}
file_k = np.array([int(r["Number_of_LLMs"]) for r in runs])
file_v = np.array([100 * float(r["Accuracy"]) for r in runs])
hit = np.zeros(len(runs), bool)
nplot_matched = 0
for k in range(1, 7):
    h, u = match(file_v[file_k == k], vals[k_of == k], TOL["2a"])
    hit[file_k == k] = h
    nplot_matched += u.sum()
line = lines_and_markers(page, spec["box"], {(0.13, 0.44, 0.71): "mean line"})["mean line"]
line_v = yv([p[1] for p in line])
for (x, y), v in zip(line, line_v):
    record("2a", "line vertex", x, y, v)
line_vs_summary = max(abs(line_v[k - 1] - 100 * float(summ[k]["Mean_Accuracy"])) for k in range(1, 7))
run_means = [file_v[file_k == k].mean() for k in range(1, 7)]
line_vs_runs = max(abs(line_v[k - 1] - run_means[k - 1]) for k in range(1, 7))
COMP.append(dict(panel="Fig. 2a", element="dots", plotted=len(D), file_values=len(runs),
                 file_values_with_plotted_point=int(hit.sum()), plotted_without_file_value=int(len(D) - nplot_matched),
                 tolerance=f"±{TOL['2a']} percentage points", note="all 600 file values are generator cells",
                 unmatched_file_values="; ".join(
                     f"{llms(k)} {v:.2f}% ({int(np.sum((file_k == k) & np.isclose(file_v, v) & ~hit))} of "
                     f"{int(np.sum((file_k == k) & np.isclose(file_v, v)))} runs with this value)"
                     for k, v in sorted(set(zip(file_k[~hit].tolist(), file_v[~hit].tolist()))))))
COMP.append(dict(panel="Fig. 2a", element="mean line (6 vertices)", plotted=len(line_v), file_values=6,
                 file_values_with_plotted_point=int(sum(abs(line_v[k - 1] - 100 * float(summ[k]['Mean_Accuracy'])) <= 0.02 for k in range(1, 7))),
                 plotted_without_file_value="", tolerance="±0.02 percentage points",
                 note=f"vertices vs Mean_Accuracy: largest difference {line_vs_summary:.3f}; vs mean of the 100 runs: largest difference {line_vs_runs:.2f}"))
# Shaded band: drawn as a clip path with holes where dots sit on it, so its corners are often
# hidden. Its edges are straight between categories: for each segment and side, take the line
# through the most outline vertices (within 0.003 pt) and read it at both category positions.
# A segment is used only if, at a category it shares with a neighbouring segment, the two
# readings agree within 0.01 percentage points (or there is no neighbour to check against).
band = None
for dr in page.get_drawings(extended=True):
    r = dr.get("scissor") or dr.get("rect")
    if dr["type"] == "clip" and r is not None and abs(r.x0 - spec["x_first"]) < 0.05 and r.width > 100:
        band = np.unique(np.array([(it[1].x, it[1].y) for it in dr["items"]] +
                                  [(it[-1].x, it[-1].y) for it in dr["items"]]).round(4), axis=0)
cxs = [spec["x_first"] + k * spec["x_step"] for k in range(6)]
seg = {}
for k in range(5):
    a, b = cxs[k], cxs[k + 1]
    P = band[(band[:, 0] >= a - 0.01) & (band[:, 0] <= b + 0.01)]
    mid = np.interp(P[:, 0], [a, b], [line[k][1], line[k + 1][1]])
    for side, Q in (("upper", P[P[:, 1] < mid]), ("lower", P[P[:, 1] > mid])):
        best = None
        for i in range(len(Q)):
            for j in range(i + 1, len(Q)):
                if abs(Q[i, 0] - Q[j, 0]) < 3:
                    continue
                s = (Q[j, 1] - Q[i, 1]) / (Q[j, 0] - Q[i, 0])
                n = int((np.abs(Q[:, 1] - (Q[i, 1] + s * (Q[:, 0] - Q[i, 0]))) < 0.003).sum())
                if best is None or n > best[0]:
                    best = (n, float(yv(Q[i, 1] + s * (a - Q[i, 0]))), float(yv(Q[i, 1] + s * (b - Q[i, 0]))))
        seg[(k, side)] = best[1:]
def valid(s_k, side):
    """A segment is trusted if, at a category it shares with a neighbouring segment, the two
    readings agree within 0.01 percentage points."""
    left = (s_k - 1, side) in seg and abs(seg[(s_k - 1, side)][1] - seg[(s_k, side)][0]) <= 0.01
    right = (s_k + 1, side) in seg and abs(seg[(s_k + 1, side)][0] - seg[(s_k, side)][1]) <= 0.01
    return left or right


band_rows = []
for k in range(6):
    sd = file_v[file_k == k + 1].std(ddof=1)
    for side, col in (("lower", "CI_Lower"), ("upper", "CI_Upper")):
        # the segment left of category k reads it at its right end (index 1), the segment
        # right of it at its left end (index 0); only validated segments are used
        reads = [seg[(s_k, side)][end] for s_k, end in ((k - 1, 1), (k, 0))
                 if (s_k, side) in seg and valid(s_k, side)]
        value = float(np.median(reads)) if reads else None
        stat = run_means[k] - sd if side == "lower" else run_means[k] + sd
        band_rows.append((k + 1, side, value, 100 * float(summ[k + 1][col]), stat))
        if value is not None:
            record("2a", f"band {side} edge", cxs[k], float(ypt(value)), value, llms(k + 1))
measured = [r for r in band_rows if r[2] is not None]
band_vs_ci = max(abs(v - c) for _, _, v, c, _ in measured)
band_vs_sd = min(abs(v - s) for _, _, v, _, s in measured)
COMP.append(dict(panel="Fig. 2a", element="shaded band edges", plotted=len(measured), file_values=12,
                 file_values_with_plotted_point=sum(abs(v - c) <= 0.01 for _, _, v, c, _ in measured),
                 plotted_without_file_value="", tolerance="±0.01 percentage points",
                 note=f"{12 - len(measured)} edge(s) hidden by dots; measured edges vs CI_Lower/CI_Upper: largest difference {band_vs_ci:.3f}; "
                      f"vs mean ± SD of the 100 runs: smallest difference {band_vs_sd:.2f}"))
CAT = spec["x_first"] + (file_k - 1) * spec["x_step"]


def draw2a(ax):
    ax.hlines(ypt(file_v), CAT - 6, CAT + 6, color="red", lw=0.3, alpha=0.9)


local_overlay("2a", spec, draw2a, f"Fig. 2a: {hit.sum()} of {len(runs)} file values have a plotted dot within ±0.02 pp")

# ------------------------------------------------------------------ Fig. 2b
spec = PANELS["2b"]
page = doc[spec["page"] - 1]
yv, ypt = calib(spec["y_ticks"]), inv_calib(spec["y_ticks"])
D2 = dots(page, spec)
k2 = np.round((D2[:, 0] - spec["x_first"]) / spec["x_step"]).astype(int) + 1
v2 = yv(D2[:, 1])
for (x, y), k, v in zip(D2, k2, v2):
    record("2b", "dot", x, y, v, llms(k))
rows2b = read("fig2b_difficulty.csv")
fk = np.array([int(r["Number_of_LLMs"]) for r in rows2b])
fv = np.array([100 * float(r["Accuracy"]) for r in rows2b])
fd = np.array([r["Difficulty"] for r in rows2b])
# The same recipe and seed drawn in another loop order: number of LLMs, then difficulty, then
# sample (the sheet's rows run difficulty, sample, number of LLMs).
CURVE = {"Easy": (0.95, 0.25, 0.30, 0.65, 0.97), "Medium": (0.85, 0.25, 0.35, 0.55, 0.87),
         "Hard": (0.65, 0.32, 0.45, 0.40, 0.67)}
COUNT = {"Easy": 66, "Medium": 66, "Hard": 68}
np.random.seed(123)
alt_k, alt_d, alt_v = [], [], []
for n in range(1, 7):
    for diff in ("Easy", "Medium", "Hard"):
        top, drop, rate, lo, hi = CURVE[diff]
        for s in range(COUNT[diff]):
            alt_k.append(n); alt_d.append(diff)
            alt_v.append(100 * round(float(np.clip(np.random.normal(top - drop * np.exp(-rate * n), 0.09 - 0.01 * n), lo, hi)), 4))
alt_k, alt_d, alt_v = np.array(alt_k), np.array(alt_d), np.array(alt_v)
hit2 = np.zeros(len(fv), bool); hit_alt = np.zeros(len(alt_v), bool)
used_file = used_alt = 0
for k in range(1, 7):
    h, u = match(fv[fk == k], v2[k2 == k], TOL["2b"]); hit2[fk == k] = h; used_file += u.sum()
    h, u = match(alt_v[alt_k == k], v2[k2 == k], TOL["2b"]); hit_alt[alt_k == k] = h; used_alt += u.sum()
mk = lines_and_markers(page, spec["box"], {(0.26, 0.57, 0.78): "Easy", (0.5, 0.8, 0.73): "Medium", (0.94, 0.23, 0.17): "Hard"})
line_rows = []
for diff in ("Easy", "Medium", "Hard"):
    for k, (x, y) in enumerate(mk[diff], start=1):
        v = float(yv(y))
        record("2b", "line vertex", x, y, v, diff)
        line_rows.append((diff, k, v, fv[(fd == diff) & (fk == k)].mean(), alt_v[(alt_d == diff) & (alt_k == k)].mean()))
diff_file = max(abs(a - b) for _, _, a, b, _ in line_rows)
diff_alt = max(abs(a - c) for _, _, a, _, c in line_rows)
COMP.append(dict(panel="Fig. 2b", element="dots", plotted=len(D2), file_values=len(fv),
                 file_values_with_plotted_point=int(hit2.sum()), plotted_without_file_value=int(len(D2) - used_file),
                 tolerance=f"±{TOL['2b']} percentage points",
                 note=f"same recipe and seed drawn in the order LLMs-difficulty-sample: {hit_alt.sum()} of {len(alt_v)} values have a plotted dot; {len(D2) - used_alt} dots have none"))
COMP.append(dict(panel="Fig. 2b", element="mean lines (18 vertices)", plotted=len(line_rows), file_values=18,
                 file_values_with_plotted_point=sum(abs(a - b) <= 0.02 for _, _, a, b, _ in line_rows),
                 plotted_without_file_value="", tolerance="±0.02 percentage points",
                 note=f"vertices vs group means of the file: largest difference {diff_file:.2f}; vs group means of the reordered draws: largest difference {diff_alt:.3f}"))
CAT2 = spec["x_first"] + (fk - 1) * spec["x_step"]


def draw2b(ax):
    ax.hlines(ypt(fv), CAT2 - 6, CAT2 + 6, color="red", lw=0.25, alpha=0.8)


local_overlay("2b", spec, draw2b, f"Fig. 2b: {hit2.sum()} of {len(fv)} file values have a plotted dot within ±0.02 pp")

# ------------------------------------------------------------------ Fig. 3b
spec = PANELS["3b"]
page = doc[spec["page"] - 1]
yv, ypt = calib(spec["y_ticks"]), inv_calib(spec["y_ticks"])
xv, xpt = calib(spec["x_ticks"]), inv_calib(spec["x_ticks"])
D3 = dots(page, spec)
xv3, yv3 = xv, yv
for x, y in D3:
    record("3b", "dot", x, y, yv(y), f"x={xv(x):.4f}")
rows3 = read("fig3b_consensus.csv")
fx = np.array([float(r["Consensus_Score"]) for r in rows3]); fy = np.array([float(r["Hallucination_Probability"]) for r in rows3])
used = np.zeros(len(D3), bool); hit3 = np.zeros(len(fx), bool)
for i in range(len(fx)):
    dd = np.hypot((xv(D3[:, 0]) - fx[i]) / 0.002, (yv(D3[:, 1]) - fy[i]) / TOL["3b"])
    dd[used] = np.inf
    j = np.argmin(dd)
    if dd[j] <= 1:
        used[j] = hit3[i] = True
hx, _ = match(fx, xv(D3[:, 0]), 0.002)
resid = yv(D3[:, 1]) - 0.45 * (1 - xv(D3[:, 0]))
COMP.append(dict(panel="Fig. 3b", element="dots", plotted=len(D3), file_values=len(fx),
                 file_values_with_plotted_point=int(hit3.sum()), plotted_without_file_value=int((~used).sum()),
                 tolerance="±0.002 in x and ±0.0005 in y",
                 note=f"x alone: {hx.sum()} of {len(fx)} Consensus_Score values have a dot at that x (±0.002); "
                      f"plotted y minus 0.45(1-x): SD {resid.std(ddof=1):.4f} (file: {np.std(fy - 0.45 * (1 - fx), ddof=1):.4f})"))


def draw3b(ax):
    ax.plot(xpt(fx), ypt(fy), "o", mfc="none", mec="red", ms=6, mew=0.8)


local_overlay("3b", spec, draw3b, f"Fig. 3b: {hit3.sum()} of {len(fx)} file points have a plotted dot")

# ------------------------------------------------------------------ Fig. 5c
spec = PANELS["5c"]
page = doc[spec["page"] - 1]
yv, ypt = calib(spec["y_ticks"]), inv_calib(spec["y_ticks"])
xv, xpt = calib(spec["x_ticks"]), inv_calib(spec["x_ticks"])
D5 = dots(page, spec)
lvl = np.round(xv(D5[:, 0]) / 10).astype(int) * 10
for (x, y), L in zip(D5, lvl):
    record("5c", "dot", x, y, yv(y), f"noise {L}%")
rows5 = read("fig5c_rounds.csv")
fl = np.array([int(r["Noise_Level"]) for r in rows5]); fr = np.array([float(r["Consensus_Rounds"]) for r in rows5])
hit5 = np.zeros(len(fr), bool); used5 = 0
for L in sorted(set(fl)):
    h, u = match(fr[fl == L], yv(D5[lvl == L, 1]), TOL["5c"]); hit5[fl == L] = h; used5 += u.sum()
COMP.append(dict(panel="Fig. 5c", element="dots (Consensus_Rounds)", plotted=len(D5), file_values=len(fr),
                 file_values_with_plotted_point=int(hit5.sum()), plotted_without_file_value=int(len(D5) - used5),
                 tolerance=f"±{TOL['5c']} rounds", note="dot colour (Consensus_Score) not compared"))
# Mean markers: the 3.5 pt filled circles on the black line.
big = []
for dr in page.get_drawings():       # the black-outlined markers on the line (3.8 pt)
    r = dr["rect"]
    if dr["type"] == "fs" and 3.6 < r.width < 4.0 and 3.6 < r.height < 4.0 and spec["box"][0] - 4 < r.x0 < spec["box"][2] \
            and spec["box"][1] < r.y0 < spec["box"][3]:
        big.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
big = sorted(set((round(x, 2), round(y, 2)) for x, y in big))
mean_rows = []
for x, y in big:
    L = int(round(float(xv(x)) / 10) * 10)
    record("5c", "mean marker", x, y, yv(y), f"noise {L}%")
    mean_rows.append((L, float(yv(y)), fr[fl == L].mean(), yv(D5[lvl == L, 1]).mean()))
COMP.append(dict(panel="Fig. 5c", element="mean markers", plotted=len(mean_rows), file_values=6,
                 file_values_with_plotted_point=sum(abs(a - b) <= 0.01 for _, a, b, _ in mean_rows),
                 plotted_without_file_value="", tolerance="±0.01 rounds",
                 note="markers vs file means: " + ", ".join(f"{L}% {a:.3f}/{b:.3f}" for L, a, b, _ in mean_rows)
                      + f"; vs means of the plotted dots: largest difference {max(abs(a - c) for _, a, _, c in mean_rows):.3f}"))


def draw5c(ax):
    ax.hlines(ypt(fr), xpt(fl) - 3, xpt(fl) + 3, color="red", lw=0.8)


local_overlay("5c", spec, draw5c, f"Fig. 5c: {hit5.sum()} of {len(fr)} file values have a plotted dot within ±0.01 rounds")

# ------------------------------------------------------------------ R set.seed(42) values (replay.R)
RV = read("r_figure_values.csv") if (HERE / "r_figure_values.csv").exists() else []
r3 = np.array([(float(r["x"]), float(r["value"])) for r in RV if r["panel"] == "3b"]).reshape(-1, 2)
r5 = np.array([(float(r["x"]), float(r["value"])) for r in RV if r["panel"] == "5c"]).reshape(-1, 2)
if len(r3):
    used = np.zeros(len(D3), bool); n3r = 0
    for xr, yr in r3:
        dd = np.hypot((xv3(D3[:, 0]) - xr) / 0.002, (yv3(D3[:, 1]) - yr) / 0.0005); dd[used] = np.inf
        j = np.argmin(dd)
        if dd[j] <= 1:
            used[j] = True; n3r += 1
    n5r = 0
    for L in sorted(set(fl)):
        h, _ = match(r5[r5[:, 0] == L, 1], yv(D5[lvl == L, 1]), TOL["5c"]); n5r += h.sum()
    COMP.append(dict(panel="Fig. 3b", element="dots vs R set.seed(42)", plotted=len(D3), file_values=len(r3),
                     file_values_with_plotted_point=n3r, plotted_without_file_value=int((~used).sum()),
                     tolerance="±0.002 in x and ±0.0005 in y", note="values from replay.R (r_figure_values.csv), not in Supplementary Data 1"))
    COMP.append(dict(panel="Fig. 5c", element="dots vs R set.seed(42)", plotted=len(D5), file_values=len(r5),
                     file_values_with_plotted_point=int(n5r), plotted_without_file_value=int(len(D5) - n5r),
                     tolerance=f"±{TOL['5c']} rounds", note="values from replay.R (r_figure_values.csv), not in Supplementary Data 1"))

# ------------------------------------------------------------------ write tables
with open(HERE / "figure_points.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(POINTS[0])); w.writeheader(); w.writerows(POINTS)
with open(HERE / "figure_comparison.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(COMP[0]), restval=""); w.writeheader(); w.writerows(COMP)
for c in COMP:
    print(f"{c['panel']:8s} {c['element']:26s} plotted {c['plotted']!s:>5s}  file {c['file_values']:5d}  "
          f"agree {c['file_values_with_plotted_point']!s:>5s}  ({c['tolerance']})  {c['note']}")

# ------------------------------------------------------------------ committed replots
# Fig. 2a and 2b: measured dot positions (grey) and the file's values (red dashes).
fig, axs = plt.subplots(1, 2, figsize=(13, 5))
ax = axs[0]
xs = PANELS["2a"]
jit = (D[:, 0] - xs["x_first"]) / xs["x_step"] + 1
ax.plot(jit, vals, "o", ms=2.6, mfc="white", mec="0.2", mew=0.5, zorder=3, label=f"published dots, measured ({len(D)})")
ax.hlines(file_v, file_k - 0.2, file_k + 0.2, color="red", lw=0.5, zorder=1,
          label=f"Accuracy values in the file ({len(file_v)}; {hit.sum()} with a dot within ±0.02 pp)")
ax.plot(range(1, 7), line_v, "-", color="black", lw=1, label="published mean line, measured")
ax.plot(range(1, 7), [100 * float(summ[k]["Mean_Accuracy"]) for k in range(1, 7)], "k+", ms=9,
        label="Mean_Accuracy (summary table)")
ax.set_xlim(0.5, 6.5); ax.set_ylim(45, 85); ax.set_xticks(range(1, 7), [f"{k} LLMs" for k in range(1, 7)])
ax.set_ylabel("Annotation accuracy (%)")
ax.set_title(f"Fig. 2a: {hit.sum()} of {len(runs)} Accuracy values have a plotted dot (±0.02 pp)", fontsize=10)
ax.legend(fontsize=7, loc="lower right")
ax = axs[1]
xs = PANELS["2b"]
jit = (D2[:, 0] - xs["x_first"]) / xs["x_step"] + 1
ax.plot(jit, v2, "o", ms=2.2, mfc="white", mec="0.2", mew=0.4, zorder=3, label=f"published dots, measured ({len(D2)})")
ax.hlines(fv, fk - 0.2, fk + 0.2, color="red", lw=0.4, zorder=1, label=f"file values ({len(fv)}; {hit2.sum()} with a dot within ±0.02 pp)")
for diff, col in (("Easy", "tab:blue"), ("Medium", "tab:green"), ("Hard", "tab:red")):
    ax.plot(range(1, 7), [a for d_, _, a, _, _ in line_rows if d_ == diff], "-", color=col, lw=1)
    ax.plot(range(1, 7), [b for d_, _, _, b, _ in line_rows if d_ == diff], "x", color=col, ms=6)
ax.plot([], [], "k-", lw=1, label="published mean lines, measured")
ax.plot([], [], "kx", label="group means of the file")
ax.set_xlim(0.5, 6.5); ax.set_ylim(40, 100); ax.set_xticks(range(1, 7), [f"{k} LLMs" for k in range(1, 7)])
ax.set_ylabel("Annotation accuracy (%)")
ax.set_title(f"Fig. 2b: {hit2.sum()} of {len(fv)} Accuracy values have a plotted dot (±0.02 pp)", fontsize=10)
ax.legend(fontsize=7, loc="lower right")
fig.suptitle("Supplementary Data 1 replotted with the dot positions measured from the published Fig. 2 (no published pixels)", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "figure_2_replot.png", dpi=130)
plt.close(fig)

# Fig. 2b: distance from each value to the nearest plotted dot of its column
fig, ax = plt.subplots(figsize=(7, 3.6))
near_file = np.array([np.min(np.abs(v2[k2 == k] - v)) for k, v in zip(fk, fv)])
near_alt = np.array([np.min(np.abs(v2[k2 == k] - v)) for k, v in zip(alt_k, alt_v)])
bins = np.r_[0, np.logspace(-3, 1, 41)]
ax.hist(near_alt, bins=bins, histtype="step", color="black", label=f"seed 123 recipe, LLMs-difficulty-sample order ({hit_alt.sum()} of 1200 within ±0.02)")
ax.hist(near_file, bins=bins, histtype="step", color="red", label=f"Supplementary Data 1 values ({hit2.sum()} of 1200 within ±0.02)")
ax.axvline(0.02, color="0.5", ls=":")
ax.set_xscale("symlog", linthresh=1e-3); ax.set_xlim(0, 10)
ax.set_xlabel("distance to the nearest plotted dot in the same column (percentage points)")
ax.set_ylabel("values")
ax.set_title("Fig. 2b: the plotted dots and two orderings of the same draws", fontsize=10)
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig(OUT / "figure_2b_nearest_dot.png", dpi=130)
plt.close(fig)

# Fig. 3b and 5c, with the R set.seed(42) values that replay.R writes (r_figure_values.csv)
fig, axs = plt.subplots(1, 2, figsize=(12, 4.8))
ax = axs[0]
xs = PANELS["3b"]
ax.plot(calib(xs["x_ticks"])(D3[:, 0]), calib(xs["y_ticks"])(D3[:, 1]), "o", ms=8, mfc="none", mec="0.45", label=f"published dots, measured ({len(D3)})")
ax.plot(fx, fy, "o", color="red", ms=3, label=f"Supplementary Data 1 points ({len(fx)}; {hit3.sum()} on a dot)")
if len(r3):
    ax.plot(r3[:, 0], r3[:, 1], "+", color="black", ms=8, mew=0.8, label="R set.seed(42); 0.45(1-x) + rnorm(35, 0, 0.015)")
ax.set_xlim(0.4, 1.0); ax.set_ylim(0, 0.37)
ax.set_xlabel("Consensus score"); ax.set_ylabel("Probability of hallucination")
ax.set_title(f"Fig. 3b: {hit3.sum()} of {len(fx)} file points and {n3r} of {len(r3)} R values have a plotted dot", fontsize=10)
ax.legend(fontsize=7)
ax = axs[1]
xs = PANELS["5c"]
ax.plot(calib(xs["x_ticks"])(D5[:, 0]), calib(xs["y_ticks"])(D5[:, 1]), "o", ms=6, mfc="none", mec="0.45", label=f"published dots, measured ({len(D5)})")
ax.hlines(fr, fl - 1.5, fl + 1.5, color="red", lw=0.9, label=f"Supplementary Data 1 Consensus_Rounds ({len(fr)}; {hit5.sum()} on a dot)")
if len(r5):
    ax.hlines(r5[:, 1], r5[:, 0] + 2, r5[:, 0] + 4, color="black", lw=0.9, label="R set.seed(42); rnorm(8, ...) per level, drawn beside")
ax.set_xlim(-2, 56); ax.set_ylim(1.3, 5.5)
ax.set_xlabel("Noise level (%)"); ax.set_ylabel("Consensus rounds")
ax.set_title(f"Fig. 5c: {hit5.sum()} of {len(fr)} file values and {n5r} of {len(r5)} R values have a plotted dot (±0.01)", fontsize=10)
ax.legend(fontsize=7, loc="upper left")
fig.suptitle("Supplementary Data 1 replotted with the dot positions measured from the published Figs. 3b and 5c (no published pixels)", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "figure_3b_5c_replot.png", dpi=130)
plt.close(fig)
