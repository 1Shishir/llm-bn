"""Figures for the COLING 2027 paper. All numbers are transcribed from
docs/cross_benchmark/CROSS_BENCHMARK_FAILURE_ANALYSIS.pdf (Tables 1.1, 2.2, 3.1)
and the per-benchmark sensitivity tables (OfficeBench S9, tau2 S7, WorkBench S4, TAC S5)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["TeX Gyre Termes", "Times New Roman", "DejaVu Serif"],
    "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#52514e", "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e",
    "ytick.color": "#0b0b0b", "pdf.fonttype": 42, "axes.linewidth": 0.6,
})
BLUE, ORANGE, AQUA, VIOLET, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7", "#b5b4ad"
INK2 = "#52514e"
W = 3.03  # ACL single-column width in inches

# ---------------------------------------------------------------- Fig: gap before/after
rows = [  # label, raw, lo, hi, corrected, clo, chi
    ("OfficeBench · gemma", 8.0, 3.0, 13.0, 1.9, -1.9, 5.6),
    ("OfficeBench · gpt-oss", -6.7, -12.0, -1.3, -3.3, -7.7, 1.5),
    ("τ²-bench · gemma", 11.5, 5.0, 17.4, 5.8, -1.9, 12.8),
    ("τ²-bench · gpt-oss", -0.7, -10.7, 8.7, -0.7, -10.5, 9.1),
    ("WorkBench · gemma", -1.1, -10.0, 7.8, -3.4, -11.4, 4.5),
    ("WorkBench · gpt-oss", 5.6, -5.6, 16.7, 8.0, -2.3, 18.2),
    ("TheAgentCompany · gemma", 13.0, 0.0, 26.1, 0.0, None, None),
]
fig, ax = plt.subplots(figsize=(W, 2.35))
y = np.arange(len(rows))[::-1].astype(float)
for yi, (lab, r, lo, hi, c, clo, chi) in zip(y, rows):
    ax.plot([lo, hi], [yi + 0.16] * 2, color=BLUE, lw=1.6, solid_capstyle="round")
    ax.plot(r, yi + 0.16, "o", color=BLUE, ms=4.2, mec="white", mew=0.8)
    if clo is not None:
        ax.plot([clo, chi], [yi - 0.16] * 2, color=ORANGE, lw=1.6, solid_capstyle="round")
    ax.plot(c, yi - 0.16, "D", color=ORANGE, ms=3.8, mec="white", mew=0.8)
ax.axvline(0, color=INK2, lw=0.6, ls=(0, (3, 2)))
ax.set_yticks(y)
ax.set_yticklabels([r[0] for r in rows])
ax.tick_params(axis="y", length=0)
ax.set_xlabel("English − Bangla success (points; 95% CI)")
ax.grid(axis="x", color="#e4e3df", lw=0.5)
ax.set_axisbelow(True)
ax.plot([], [], "o-", color=BLUE, ms=4, lw=1.4, label="As scored")
ax.plot([], [], "D-", color=ORANGE, ms=3.6, lw=1.4, label="After symmetric correction")
ax.legend(loc="lower center", bbox_to_anchor=(0.35, 1.0), ncol=2, frameon=False, fontsize=7,
          handlelength=1.6, columnspacing=1.2)
plt.tight_layout(pad=0.2)
plt.savefig("figs/fig_gap.pdf", bbox_inches="tight")
plt.close()

# ---------------------------------------------------------------- stacked bar helper
def stacked(data, cats, colors, fname, xlabel, height):
    names = list(data)[::-1]
    fig, ax = plt.subplots(figsize=(W, height))
    for i, n in enumerate(names):
        v = np.array(data[n], float)
        p = 100 * v / v.sum()
        left = 0.0
        for j, x in enumerate(p):
            if x > 0:
                ax.barh(i, x, left=left, height=0.68, color=colors[j], edgecolor="white", lw=0.9,
                        label=cats[j] if cats[j] not in ax.get_legend_handles_labels()[1] else None)
                if x >= 11:
                    ax.text(left + x / 2, i, f"{int(v[j])}", ha="center", va="center", fontsize=6.4,
                            color="white" if colors[j] in (BLUE, VIOLET, ORANGE) else "#0b0b0b")
            left += x
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 100)
    ax.set_xlabel(xlabel)
    ax.spines["left"].set_visible(False)
    h, l = ax.get_legend_handles_labels()
    order = [l.index(c) for c in cats if c in l]
    ax.legend([h[k] for k in order], [l[k] for k in order], ncol=3, fontsize=6.3, loc="lower center",
              bbox_to_anchor=(0.4, 1.0), frameon=False, handlelength=1.0, columnspacing=0.8)
    plt.tight_layout(pad=0.2)
    plt.savefig(fname, bbox_inches="tight")
    plt.close()

# ---------------------------------------------------------------- Fig: attribution (Table 3.1)
cats = ["Genuine Bangla (agent)", "General weakness (agent)", "Simulated party",
        "Checker / translation / tool", "Unclear / noise"]
data = {  # C1, C6, C2, C3+C4+C5, C7
    "OfficeBench · gemma (42)": [6, 3, 0, 26, 7],
    "OfficeBench · gpt-oss (25)": [7, 1, 0, 8, 9],
    "τ²-bench · gemma (40)": [6, 14, 19, 1, 0],
    "τ²-bench · gpt-oss (26)": [2, 7, 16, 0, 1],
    "WorkBench · gemma (7)": [2, 3, 0, 2, 0],
    "WorkBench · gpt-oss (15)": [1, 14, 0, 0, 0],
    "TheAgentCompany (8)": [0, 3, 0, 2, 3],
}
stacked(data, cats, [ORANGE, VIOLET, BLUE, AQUA, GREY], "figs/fig_attribution.pdf",
        "% of analysed EN-pass/BN-fail cases", 2.45)

# ---------------------------------------------------------------- Fig: first failure stage (Table 2.2)
cats = ["Task-level reasoning", "Action execution", "Control (verify / stop)",
        "Final response only", "Unclear"]
data = {
    "OfficeBench · gemma (42)": [18, 6, 3, 15, 0],
    "OfficeBench · gpt-oss (25)": [13, 3, 6, 3, 0],
    "τ²-bench · gemma (40)": [17, 10, 12, 1, 0],
    "τ²-bench · gpt-oss (26)": [16, 3, 4, 0, 3],
    "WorkBench · gemma (7)": [5, 2, 0, 0, 0],
    "WorkBench · gpt-oss (15)": [2, 12, 1, 0, 0],
    "TheAgentCompany (8)": [2, 2, 3, 0, 1],
}
stacked(data, cats, [BLUE, ORANGE, AQUA, VIOLET, GREY], "figs/fig_stage.pdf",
        "% of analysed cases, by first failing stage", 2.45)
print("figures written")
