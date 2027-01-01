"""Figure 4: value-based drug acquisition cost threshold (grayscale, current price marked).

The curves are read from the archived two-way threshold tables of model
version 0.3.3. The older-adult point is read from the table of structural and
older-adult scenarios. Run after scripts/run_structural_and_older_adult_scenarios.py. Edit only the settings block.
"""

import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# ---------------------------------------------------------------------------
# Settings (edit here)
# ---------------------------------------------------------------------------
MODEL_DIR = Path(__file__).resolve().parents[1]  # repository root
SCENARIO_CSV = MODEL_DIR / "outputs" / "tables" / "structural_and_older_adult_scenarios.csv"
OUTPUT_DIR = MODEL_DIR / "outputs" / "figures" / "publication"
OUTPUT_STEM = "Figure4_Drug_Cost_Thresholds"
FIGURE_SIZE_INCHES = (7.0, 9.4)   # printed at about full page width
BASE_FONT_SIZE = 11
RASTER_DPI = 1200
OLDER_ADULT_CASE = "Older-adult hospitalization risk 4.34%"
# ---------------------------------------------------------------------------

TABLES = MODEL_DIR / "outputs" / "tables"
a = pd.read_csv(TABLES / "two_way_threshold_control_risk.csv", encoding="utf-8-sig")
b = pd.read_csv(TABLES / "two_way_threshold_hospital_risk.csv", encoding="utf-8-sig")
ref = pd.read_csv(TABLES / "two_way_threshold_reference_points.csv", encoding="utf-8-sig").set_index("point")
params = pd.read_csv(MODEL_DIR / "data" / "parameters.csv", encoding="utf-8-sig").set_index("parameter_id")
scenarios = pd.read_csv(SCENARIO_CSV, encoding="utf-8-sig").set_index("case")
current_price = float(params.loc["drug_cost_pep", "base_value"])
base_hosp = float(params.loc["p_hospital_given_symptomatic", "base_value"])
older = scenarios.loc[OLDER_ADULT_CASE]

plt.rcParams.update({
    "font.size": BASE_FONT_SIZE, "font.family": "DejaVu Sans",
    "axes.labelsize": BASE_FONT_SIZE + 1, "axes.titlesize": BASE_FONT_SIZE + 1,
    "xtick.labelsize": BASE_FONT_SIZE, "ytick.labelsize": BASE_FONT_SIZE,
    "legend.fontsize": BASE_FONT_SIZE - 0.5, "ps.fonttype": 42, "pdf.fonttype": 42,
})
ORDER = ["Base case (months 1-12)", "Through 6 months only", "Halved", "No post-acute benefit"]
LEGEND = {"Base case (months 1-12)": "Base case (months 1 to 12)", "Through 6 months only": "Through 6 months only",
          "Halved": "Halved", "No post-acute benefit": "No post-acute benefit"}
STYLES = {"Base case (months 1-12)": ("-", 2.4, "black"), "Through 6 months only": ("--", 1.8, "black"),
          "Halved": ("-.", 1.8, "0.35"), "No post-acute benefit": (":", 2.2, "black")}
YLABEL = "Drug cost threshold\n(JPY thousands per course)"
WHITE = dict(boxstyle="square,pad=0.25", facecolor="white", edgecolor="none")
ARROW = dict(arrowstyle="->", linewidth=1.0, color="black")

fig, axes = plt.subplots(2, 1, figsize=FIGURE_SIZE_INCHES)

ax = axes[0]
for label in ORDER:
    g = a.loc[a["postacute_label"] == label]
    ls, lw, color = STYLES[label]
    ax.plot(g["control_symptomatic_risk"] * 100, g["drug_cost_threshold_jpy"] / 1000, linestyle=ls, linewidth=lw, color=color, label=LEGEND[label])
ax.axhline(current_price / 1000, color="black", linewidth=2.6)
ax.text(0.4, current_price / 1000 + 1.3, f"Current price: JPY {current_price:,.0f}", ha="left", va="bottom", fontweight="bold")
ax.axhline(0, color="0.5", linewidth=0.8)
hr, jp = ref.loc["high_risk_subgroup"], ref.loc["japan_region_with_high_risk_rr"]
ax.plot([hr["control_symptomatic_risk"] * 100], [hr["drug_cost_threshold_jpy"] / 1000], "o", color="black", markersize=8, zorder=5)
ax.plot([jp["control_symptomatic_risk"] * 100], [jp["drug_cost_threshold_jpy"] / 1000], "s", color="black", markersize=8, zorder=5)
ax.annotate(f"High-risk subgroup\n(9.9%; JPY {hr['drug_cost_threshold_jpy']:,.0f})", xy=(hr["control_symptomatic_risk"] * 100, hr["drug_cost_threshold_jpy"] / 1000),
            xytext=(1.0, 30.0), va="center", arrowprops=ARROW, bbox=WHITE)
ax.annotate(f"Japan region\n(23.0%; JPY {jp['drug_cost_threshold_jpy']:,.0f})", xy=(jp["control_symptomatic_risk"] * 100, jp["drug_cost_threshold_jpy"] / 1000),
            xytext=(14.5, 41.0), va="center", ha="center", arrowprops=ARROW, bbox=WHITE)
ax.set_xlim(0, 30)
ax.set_ylim(-8, 60)
ax.set_xlabel("Symptomatic COVID-19 risk without PEP (%)")
ax.set_ylabel(YLABEL)
ax.set_title("A. Baseline attack rate (relative risk 0.24)", loc="left", fontweight="bold")
handles, labels = ax.get_legend_handles_labels()

ax = axes[1]
for label in ORDER:
    g = b.loc[b["postacute_label"] == label]
    ls, lw, color = STYLES[label]
    ax.plot(g["p_hospital_given_symptomatic"] * 100, g["drug_cost_threshold_jpy"] / 1000, linestyle=ls, linewidth=lw, color=color)
ax.axhline(current_price / 1000, color="black", linewidth=2.6)
ax.text(19.8, current_price / 1000 - 4.0, f"Current price: JPY {current_price:,.0f}", ha="right", va="top", fontweight="bold")
ax.axhline(0, color="0.5", linewidth=0.8)
base_threshold = float(hr["drug_cost_threshold_jpy"])
ax.plot([base_hosp * 100], [base_threshold / 1000], "o", color="black", markersize=8, zorder=5)
ax.plot([float(older["p_hospital"]) * 100], [float(older["drug_cost_threshold_jpy"]) / 1000], "^", color="black", markersize=9, zorder=5)
ax.annotate(f"Base case\n(0.785%; JPY {base_threshold:,.0f})", xy=(base_hosp * 100, base_threshold / 1000), xytext=(0.5, 84), va="center", arrowprops=ARROW, bbox=WHITE)
ax.annotate(f"Older adults\n({float(older['p_hospital']) * 100:.1f}%; JPY {float(older['drug_cost_threshold_jpy']):,.0f})",
            xy=(float(older["p_hospital"]) * 100, float(older["drug_cost_threshold_jpy"]) / 1000), xytext=(8.5, 10.0), va="center", arrowprops=ARROW, bbox=WHITE)
ax.set_xlim(0, 20)
ax.set_ylim(-8, 104)
ax.set_xlabel("Hospitalization risk after symptomatic COVID-19 (%)")
ax.set_ylabel(YLABEL)
ax.set_title("B. Hospitalization risk (high-risk subgroup attack rates)", loc="left", fontweight="bold")

for ax in axes:
    ax.grid(True, linewidth=0.5, color="0.85")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
fig.tight_layout(h_pad=2.0, rect=(0, 0.075, 1, 1))
fig.legend(handles, labels, title="Post-acute QALY loss (both panels)", title_fontsize=BASE_FONT_SIZE - 0.5, loc="lower center",
           ncol=2, frameon=True, framealpha=1.0, edgecolor="0.6", handlelength=3.2)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
fig.savefig(OUTPUT_DIR / f"{OUTPUT_STEM}.eps", facecolor="white")
fig.savefig(OUTPUT_DIR / f"{OUTPUT_STEM}_preview.png", dpi=150, facecolor="white")
raster = io.BytesIO()
fig.savefig(raster, format="png", dpi=RASTER_DPI, facecolor="white")
plt.close(fig)

# Grayscale TIFF and JPEG at the raster resolution.
from PIL import Image  # noqa: E402
Image.MAX_IMAGE_PIXELS = None
raster.seek(0)
img = Image.open(raster).convert("L")
img.save(OUTPUT_DIR / f"{OUTPUT_STEM}.tif", compression="tiff_lzw", dpi=(RASTER_DPI, RASTER_DPI))
img.save(OUTPUT_DIR / f"{OUTPUT_STEM}.jpg", quality=95, dpi=(RASTER_DPI, RASTER_DPI))
print("Figure 4 written:", img.size, "pixels")
