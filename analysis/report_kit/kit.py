"""Shared helpers for the per-benchmark failure-analysis reports (pipeline docs/teammate_instructions/failure_analysis_pipeline.md).
Stats (Wilson, exact McNemar, Holm, paired bootstrap, Cohen's g), matplotlib charts as inline SVG, hand-drawn SVG
diagrams, an HTML page builder in the OfficeBench report style, and PDF output through headless Edge."""
import html as _html, io, os, re, subprocess, math, shutil
import numpy as np
from scipy.stats import binomtest
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"svg.fonttype": "none", "font.family": "Segoe UI", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9aa3b2",
                     "axes.labelcolor": "#333", "xtick.color": "#444", "ytick.color": "#444"})

# palette (OfficeBench report)
C = dict(gEN="#2f5597", gBN="#d97706", oEN="#8c95a6", oBN="#1f8a84", PP="#c9d6ea", PF="#d97706", FP="#1f8a84",
         FF="#dde1e7", grid="#e6e9ef", ink="#1f2937", mute="#6b7280", amber="#d97706", blue="#2f5597", teal="#1f8a84")
FAM_COLORS = ["#d97706", "#2f5597", "#8c95a6", "#7b5ea7", "#1f8a84", "#c0c6d0", "#b45309", "#5b8bd0", "#9ccfca"]


# ----------------------------------------------------------------- stats
def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def mcnemar(b, c):
    return 1.0 if b + c == 0 else binomtest(b, b + c, 0.5).pvalue


def holm(ps):
    ps = list(ps); m = len(ps); order = sorted(range(m), key=lambda i: ps[i]); out = [0] * m; run = 0
    for r, i in enumerate(order):
        run = max(run, min(1, (m - r) * ps[i])); out[i] = run
    return out


def boot(en, bn, B=4000, seed=7):
    """Paired bootstrap over tasks: 95% CI of gap (pp) and MELR (%)."""
    en = np.asarray(en, float); bn = np.asarray(bn, float); n = len(en)
    rng = np.random.default_rng(seed); g = []; m = []
    for _ in range(B):
        i = rng.integers(0, n, n); e = en[i].mean(); b = bn[i].mean(); g.append(100 * (e - b))
        if e > 0: m.append(100 * (e - b) / e)
    q = lambda a: (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if len(a) else (float("nan"),) * 2
    return q(g), q(m)


def paired(en, bn, seed=7):
    """Full pipeline §2/§11 row for paired 0/1 vectors."""
    en = np.asarray(en, int); bn = np.asarray(bn, int); n = len(en)
    pp = int(((en == 1) & (bn == 1)).sum()); pf = int(((en == 1) & (bn == 0)).sum())
    fp = int(((en == 0) & (bn == 1)).sum()); ff = int(((en == 0) & (bn == 0)).sum())
    er, br = en.mean() if n else 0, bn.mean() if n else 0
    (glo, ghi), (mlo, mhi) = boot(en, bn, seed=seed) if n else ((0, 0), (0, 0))
    return dict(n=n, en=int(en.sum()), bn=int(bn.sum()), en_rate=er, bn_rate=br, en_ci=wilson(en.sum(), n), bn_ci=wilson(bn.sum(), n),
                gap=100 * (er - br), gap_ci=(glo, ghi), melr=100 * (er - br) / er if er else float("nan"), melr_ci=(mlo, mhi),
                PP=pp, PF=pf, FP=fp, FF=ff, p=mcnemar(pf, fp), g=(pf / (pf + fp) - 0.5) if pf + fp else 0.0,
                odds=(pf / fp) if fp else float("inf"))


def pct(x, d=1): return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.{d}f}%"
def pp(x, d=1): return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:+.{d}f} pp"
def pv(p): return "<0.001" if p < 0.001 else f"{p:.3f}"
def ci(a, d=1, unit=""): return f"[{a[0]:.{d}f}, {a[1]:.{d}f}]{unit}"
def frac(k, n): return f"{k} / {n} ({100 * k / n:.1f}%)" if n else "–"


# ----------------------------------------------------------------- charts (matplotlib → svg string)
def _svg(fig):
    b = io.StringIO(); fig.savefig(b, format="svg", bbox_inches="tight"); plt.close(fig)
    s = b.getvalue(); return s[s.index("<svg"):]


def _clean(ax, xgrid=False):
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    if xgrid: ax.xaxis.grid(True, color=C["grid"], lw=0.8); ax.set_axisbelow(True)
    else: ax.yaxis.grid(True, color=C["grid"], lw=0.8); ax.set_axisbelow(True)


def grouped_bars(groups, series, note=None, width=7.4, height=3.0, ylim=100):
    """groups: [(label, n_label)], series: [(name, color, [(k, n), ...])]."""
    fig, ax = plt.subplots(figsize=(width, height)); k = len(series); w = 0.8 / k; x = np.arange(len(groups))
    for i, (name, col, vals) in enumerate(series):
        r = [100 * a / b if b else 0 for a, b in vals]
        bars = ax.bar(x - 0.4 + w * (i + .5), r, w * 0.92, color=col, label=name)
        for bb, (a, b), rv in zip(bars, vals, r):
            if b: ax.text(bb.get_x() + bb.get_width() / 2, rv + 1.2, f"{rv:.0f}%", ha="center", va="bottom", fontsize=6.3, color="#333", rotation=90 if k > 3 else 0)
    ax.set_xticks(x); ax.set_xticklabels([f"{g}\n{n}" for g, n in groups], fontsize=8)
    ax.set_ylim(0, ylim + 12); ax.set_yticks(range(0, ylim + 1, 25)); ax.set_yticklabels([f"{t}%" for t in range(0, ylim + 1, 25)], fontsize=7)
    _clean(ax); ax.legend(ncol=len(series), frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, 1.18))
    if note: fig.text(0.5, -0.04, note, ha="center", fontsize=7, color=C["mute"])
    return _svg(fig)


def paired_stack(rows, note=None, width=7.4):
    """rows: [(label, sublabel, PP, PF, FP, FF)] horizontal stacked bars."""
    fig, ax = plt.subplots(figsize=(width, 0.55 * len(rows) + 0.9))
    names = [("PP", "both pass", C["PP"]), ("PF", "English only passes", C["PF"]), ("FP", "Bangla only passes", C["FP"]), ("FF", "both fail", C["FF"])]
    for i, r in enumerate(rows[::-1]):
        left = 0; tot = sum(r[2:6]) or 1
        for j, (key, lab, col) in enumerate(names):
            v = r[2 + j]; v100 = 100 * v / tot
            ax.barh(i, v100, left=left, color=col, height=0.62, label=lab if i == 0 else None, edgecolor="white", lw=0.6)
            if v:
                ax.text(left + v100 / 2, i, str(v), ha="center", va="center", fontsize=7.5 if v100 > 3.5 else 6, color="white" if key in ("PF", "FP") else "#222", fontweight="bold")
            left += v100
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([f"{r[0]}\n{r[1]}" for r in rows[::-1]], fontsize=7.5)
    ax.set_xticks([]); ax.spines["bottom"].set_visible(False); _clean(ax, True); ax.xaxis.grid(False)
    ax.legend(ncol=4, frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    if note: fig.text(0.5, -0.02, note, ha="center", fontsize=7, color=C["mute"])
    return _svg(fig)


def family_stack(rows, fams, colors=None, note=None, width=7.4, share=True):
    """rows: [(label, sublabel, {fam: count})] → 100% stacked horizontal bars with counts inside."""
    colors = colors or FAM_COLORS
    fig, ax = plt.subplots(figsize=(width, 0.6 * len(rows) + 1.1))
    for i, (lab, sub, d) in enumerate(rows[::-1]):
        tot = sum(d.values()) or 1; left = 0
        for j, f in enumerate(fams):
            v = d.get(f, 0); w = 100 * v / tot if share else v
            ax.barh(i, w, left=left, color=colors[j % len(colors)], height=0.6, edgecolor="white", lw=0.8, label=f if i == len(rows) - 1 else None)
            if v and w > 4: ax.text(left + w / 2, i, str(v), ha="center", va="center", fontsize=7.5, color="white" if colors[j % len(colors)] not in ("#c0c6d0", "#dde1e7", "#9ccfca", "#c9d6ea") else "#222", fontweight="bold")
            left += w
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([f"{r[0]}\n{r[1]}" for r in rows[::-1]], fontsize=7.5)
    ax.set_xticks([]); ax.spines["bottom"].set_visible(False); _clean(ax, True); ax.xaxis.grid(False)
    h, l = ax.get_legend_handles_labels()
    ax.legend(h, l, ncol=3, frameon=False, fontsize=7, loc="lower center", bbox_to_anchor=(0.45, 1.0))
    if note: fig.text(0.5, -0.03, note, ha="center", fontsize=7, color=C["mute"], wrap=True)
    return _svg(fig)


def forest(rows, xlabel="English minus Bangla success rate, percentage points (95% bootstrap interval)", width=7.4, xlim=None):
    """rows: [(label, gap, lo, hi, n, bold)]; amber when the interval excludes zero."""
    fig, ax = plt.subplots(figsize=(width, 0.36 * len(rows) + 0.9)); y = np.arange(len(rows))[::-1]
    for yi, (lab, g, lo, hi, n, bold) in zip(y, rows):
        col = C["amber"] if (lo > 0 or hi < 0) else "#5b6472"
        if yi % 2 == 0: ax.axhspan(yi - .5, yi + .5, color="#f4f6f9", zorder=0)
        ax.plot([lo, hi], [yi, yi], color=col, lw=1.4, zorder=2)
        ax.plot([lo, lo], [yi - .15, yi + .15], color=col, lw=1.2); ax.plot([hi, hi], [yi - .15, yi + .15], color=col, lw=1.2)
        ax.plot(g, yi, "o", color=col, ms=5.5, zorder=3); ax.text(hi + .6, yi, f"{g:+.1f}", va="center", fontsize=7.5, fontweight="bold", color="#222")
    ax.axvline(0, color="#333", lw=0.9)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=7.3)
    for t, r in zip(ax.get_yticklabels(), rows):
        if r[5]: t.set_fontweight("bold")
    ax2 = ax.twinx(); ax2.set_ylim(ax.get_ylim()); ax2.set_yticks(y); ax2.set_yticklabels([str(r[4]) for r in rows], fontsize=7, color=C["mute"])
    for s in ("top", "right", "left"): ax2.spines[s].set_visible(False)
    ax2.tick_params(length=0)
    if xlim: ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel, fontsize=7.5, color=C["mute"]); _clean(ax, True); ax.yaxis.grid(False)
    ax.set_ylim(-.6, len(rows) - .4); ax2.set_ylim(-.6, len(rows) - .4)
    return _svg(fig)


def hbar_compare(rows, names=("English", "Bangla"), colors=(C["oEN"], C["oBN"]), note=None, width=7.0):
    """rows: [(label, a, b)] → paired horizontal bars, each row scaled to its own max."""
    fig, ax = plt.subplots(figsize=(width, 0.62 * len(rows) + 0.6))
    for i, (lab, a, b) in enumerate(rows[::-1]):
        m = max(a, b, 1e-9); y = i * 1.0
        ax.barh(y + .17, a / m, .32, color=colors[0], label=names[0] if i == 0 else None)
        ax.barh(y - .17, b / m, .32, color=colors[1], label=names[1] if i == 0 else None)
        fa = lambda v: f"{v:.2f}" if isinstance(v, float) and v % 1 else f"{int(v)}"
        ax.text(a / m + .01, y + .17, fa(a), va="center", fontsize=7.3, fontweight="bold"); ax.text(b / m + .01, y - .17, fa(b), va="center", fontsize=7.3, fontweight="bold")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=7.5); ax.set_xticks([]); ax.set_xlim(0, 1.12)
    ax.spines["bottom"].set_visible(False); _clean(ax, True); ax.xaxis.grid(False)
    ax.legend(ncol=2, frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.4, 1.0))
    if note: fig.text(0.5, -0.02, note, ha="center", fontsize=7, color=C["mute"])
    return _svg(fig)


def count_bars(rows, cats, colors=None, width=7.2, note=None):
    """rows: [(label, {cat: count}, bold)] → horizontal stacked counts (by domain/app size), total at the end."""
    colors = colors or ["#1f3a68", "#4f7cc0", "#a9c1e6", "#7fb8b3", "#c0c6d0", "#d9a35c"]
    fig, ax = plt.subplots(figsize=(width, 0.42 * len(rows) + 0.7))
    for i, (lab, d, bold) in enumerate(rows[::-1]):
        left = 0
        for j, c in enumerate(cats):
            v = d.get(c, 0)
            if v:
                ax.barh(i, v, left=left, color=colors[j % len(colors)], height=0.62, edgecolor="white", lw=0.8)
                ax.text(left + v / 2, i, str(v), ha="center", va="center", fontsize=7.2, color="white" if j < 2 else "#222", fontweight="bold")
            left += v
        ax.text(left + .3, i, str(left), va="center", fontsize=7.5, fontweight="bold")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=7.3)
    for t, r in zip(ax.get_yticklabels(), rows[::-1]):
        if r[2]: t.set_fontweight("bold")
    ax.set_xticks([]); ax.spines["bottom"].set_visible(False); _clean(ax, True); ax.xaxis.grid(False)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=colors[j % len(colors)]) for j in range(len(cats))], cats, ncol=len(cats), frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.0))
    if note: fig.text(0.5, -0.03, note, ha="center", fontsize=7, color=C["mute"])
    return _svg(fig)


def agreement(cols, colcolors, patterns, width=7.4, labels=None):
    """cols: run names; patterns: [(tuple_of_0/1, count, note)] sorted desc. Dot matrix + bar."""
    n = len(patterns); fig = plt.figure(figsize=(width, 0.27 * n + 0.8))
    ax = fig.add_axes([0.02, 0.02, 0.4, 0.86]); bx = fig.add_axes([0.45, 0.02, 0.53, 0.86], sharey=ax)
    mx = max(c for _, c, _ in patterns)
    for i, (pat, cnt, note) in enumerate(patterns):
        y = n - 1 - i
        if i % 2 == 0:
            ax.axhspan(y - .5, y + .5, color="#f4f6f9", zorder=0); bx.axhspan(y - .5, y + .5, color="#f4f6f9", zorder=0)
        for j, v in enumerate(pat):
            ax.scatter(j, y, s=55, facecolor=colcolors[j] if v else "white", edgecolor=colcolors[j] if v else "#555", lw=0.9, zorder=3)
        col = C["amber"] if not any(pat) else ("#8c95a6" if all(pat) else C["blue"])
        bx.barh(y, cnt, color=col, height=0.6); bx.text(cnt + mx * 0.01, y, str(cnt), va="center", fontsize=7, fontweight="bold")
        if note: bx.text(mx * 1.12, y, note, va="center", fontsize=6.6, color=C["mute"])
    ax.set_xlim(-.6, len(cols) - .4); ax.set_ylim(-.6, n - .4); ax.axis("off"); bx.axis("off"); bx.set_xlim(0, mx * 1.9)
    for j, c in enumerate(cols): ax.text(j, n - .1, c, ha="center", va="bottom", fontsize=6.8, color=colcolors[j], fontweight="bold")
    bx.text(0, n - .1, "tasks", va="bottom", fontsize=7, fontweight="bold")
    return _svg(fig)


# ----------------------------------------------------------------- hand-drawn svg diagrams
def esc(s): return _html.escape(str(s), quote=True)


def _wrap(text, width):
    words = str(text).split(); lines = []; cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur: lines.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    return lines


def _txt(x, y, text, size=11, color="#1f2937", weight="normal", anchor="start", width=None, lh=1.3, italic=False):
    lines = _wrap(text, width) if width else str(text).split("\n")
    st = ' font-style="italic"' if italic else ""
    return "".join(f'<text x="{x}" y="{y + i * size * lh:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}"{st}>{esc(l)}</text>' for i, l in enumerate(lines))


def _box(x, y, w, h, fill="#f6f7f9", stroke="#b9c0cc", r=8, dash=False, sw=1.2):
    d = ' stroke-dasharray="5,4"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def _arrow(x1, y1, x2, y2, color="#1f2937", w=1.4):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" marker-end="url(#ah)"/>'


def _defs():
    return ('<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#1f2937"/></marker>'
            '<marker id="aa" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#d97706"/></marker></defs>')


def svg_wrap(w, h, body):
    return f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Nirmala UI, sans-serif">{_defs()}{body}</svg>'


def pipeline_steps(title, steps):
    """steps: [(name, what, how, output)] five-step horizontal pipeline (OfficeBench Figure 1)."""
    W, n = 1100, len(steps); bw = 190; gap = (W - 20 - n * bw) / (n - 1); out = [_txt(10, 22, title, 15, weight="bold"), _txt(10, 40, "each step hands its output to the next", 10, C["mute"])]
    for i, (name, what, how, res) in enumerate(steps):
        x = 10 + i * (bw + gap); y = 55
        out.append(_box(x, y, bw, 300, "#f6f6f6", "#c5c9d0"))
        out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="30" rx="8" fill="#f3dfc9"/>')
        out.append(f'<circle cx="{x + 18}" cy="{y + 15}" r="10" fill="#d97706"/>' + _txt(x + 18, y + 19, str(i + 1), 11, "white", "bold", "middle"))
        out.append(_txt(x + 34, y + 20, name, 12, weight="bold"))
        out.append(_txt(x + 12, y + 58, "WHAT", 9, "#d97706", "bold")); out.append(_txt(x + 12, y + 74, what, 10.5, weight="bold", width=30))
        out.append(_txt(x + 12, y + 130, "HOW", 9, "#d97706", "bold")); out.append(_txt(x + 12, y + 146, how, 9.5, "#374151", width=34))
        out.append(f'<rect x="{x + 14}" y="{y + 255}" width="{bw - 28}" height="26" rx="13" fill="#fbeee0" stroke="#e8a663"/>' + _txt(x + bw / 2, y + 272, res, 9.5, "#b45309", "bold", "middle"))
        if i < n - 1: out.append(_arrow(x + bw + 4, y + 150, x + bw + gap - 4, y + 150))
    return svg_wrap(W, 365, "".join(out))


def study_design(title, dataset, cells, run_title, loop, limits, scoring_in, scoring_fix, verdict, failed, note=""):
    """Benchmark design figure (OfficeBench Figure 2). cells: [(model, [(cell title, line2, line3)] x2)]."""
    W = 1100; o = [_txt(10, 20, "1 · Design: " + title, 13, weight="bold")]
    o.append(_box(10, 60, 230, 90, "#f6f7f9")); o.append(_txt(125, 85, dataset[0], 13, weight="bold", anchor="middle"))
    for i, l in enumerate(dataset[1:]): o.append(_txt(125, 105 + 16 * i, l, 10, "#4b5563", anchor="middle"))
    o.append(_arrow(245, 105, 290, 105))
    o.append(_txt(470, 52, "English prompt", 11, weight="bold", anchor="middle")); o.append(_txt(690, 52, "Bangla prompt", 11, weight="bold", anchor="middle"))
    for r, (model, cs) in enumerate(cells):
        y = 60 + r * 78; o.append(_txt(350, y + 42, model, 11, weight="bold", anchor="end"))
        for c, (t1, t2, t3) in enumerate(cs):
            x = 365 + c * 220; o.append(_box(x, y, 210, 70, "white"))
            o.append(_txt(x + 105, y + 20, t1, 9.5, "#374151", anchor="middle")); o.append(_txt(x + 105, y + 38, t2, 9.5, "#4b5563", anchor="middle")); o.append(_txt(x + 105, y + 58, t3, 11, weight="bold", anchor="middle"))
    y0 = 60 + len(cells) * 78
    if note: o.append(_txt(365, y0 + 8, note, 9.5, C["mute"], width=120))
    y = y0 + 45; o.append(_txt(10, y, "2 · One run: " + run_title, 13, weight="bold"))
    o.append(_box(10, y + 12, 760, 150, "white", "#c5c9d0", dash=True))
    bx = [(40, 200, loop[0]), (295, 190, loop[1]), (540, 200, loop[2])]
    for x, w, (h, sub) in bx:
        o.append(_box(x, y + 35, w, 70, "white")); o.append(_txt(x + w / 2, y + 58, h, 11, weight="bold", anchor="middle"))
        o.append(_txt(x + w / 2, y + 76, sub, 9, "#4b5563", anchor="middle", width=34))
    o.append(_arrow(242, y + 70, 292, y + 70)); o.append(_arrow(487, y + 70, 537, y + 70))
    o.append(f'<path d="M640,{y + 107} L640,{y + 135} L140,{y + 135} L140,{y + 109}" fill="none" stroke="#1f2937" stroke-width="1.3" marker-end="url(#ah)"/>')
    o.append(_txt(390, y + 152, loop[3], 9.5, "#4b5563", anchor="middle"))
    o.append(_box(790, y + 12, 300, 150, "white")); o.append(_txt(805, y + 34, "Limits that shape the failures", 11, weight="bold"))
    for i, l in enumerate(limits): o.append(_txt(805, y + 54 + i * 17, l, 9.5, "#374151"))
    y2 = y + 195; o.append(_txt(10, y2, "3 · Scoring", 13, weight="bold"))
    for i, s in enumerate(scoring_in):
        o.append(_box(10, y2 + 15 + i * 48, 190, 38, "white")); o.append(_txt(105, y2 + 39 + i * 48, s, 9.5, anchor="middle")); o.append(_arrow(202, y2 + 34 + i * 48, 240, y2 + 50))
    o.append(_box(245, y2 + 15, 330, 85, "white")); o.append(_txt(260, y2 + 37, scoring_fix[0], 11, weight="bold"))
    for i, l in enumerate(scoring_fix[1:]): o.append(_txt(260, y2 + 56 + i * 15, l, 9.3, "#374151"))
    o.append(_arrow(577, y2 + 57, 615, y2 + 57)); o.append(_box(620, y2 + 15, 220, 85, "white"))
    for i, l in enumerate(verdict): o.append(_txt(730, y2 + 38 + i * 17, l, 10 if i else 11, "#374151" if i else C["ink"], "normal" if i else "bold", "middle"))
    o.append(f'<line x1="842" y1="{y2 + 57}" x2="878" y2="{y2 + 57}" stroke="#d97706" stroke-width="2" marker-end="url(#aa)"/>')
    o.append(_box(882, y2 + 15, 208, 85, "#fffaf3", "#d97706", sw=1.8))
    o.append(_txt(986, y2 + 45, failed[0], 16, "#d97706", "bold", "middle"))
    for i, l in enumerate(failed[1:]): o.append(_txt(986, y2 + 66 + i * 15, l, 9.5, "#4b5563", anchor="middle"))
    return svg_wrap(W, y2 + 112, "".join(o))


def coding_scheme(families, tags, tiebreak, reliability, applied):
    """Decision scheme (OfficeBench Figure 10). families: [(name, codes, desc, highlight)]."""
    W = 1100; o = []
    o.append(_box(120, 10, 200, 160, "white")); o.append(_txt(135, 33, "Evidence, one failed run", 11, weight="bold"))
    for i, l in enumerate(["the task text, as written", "the English and Bangla runs", "every step: message → tool call", "→ tool result", "the final state", "the result of each check"]):
        o.append(_txt(135, 54 + i * 18, l, 9.5, "#4b5563"))
    o.append(f'<path d="M322,90 L360,90 L360,40 L388,40" fill="none" stroke="#1f2937" stroke-width="1.3" marker-end="url(#ah)"/>')
    o.append(_box(392, 10, 250, 62, "white", "#d97706", sw=1.8)); o.append(_txt(517, 34, "Is the final output correct", 12, weight="bold", anchor="middle")); o.append(_txt(517, 50, "for the task as written?", 12, weight="bold", anchor="middle")); o.append(_txt(517, 65, "meaning, not surface form", 8.5, C["mute"], anchor="middle"))
    o.append('<path d="M517,72 L517,95 M380,95 L725,95" stroke="#1f2937" stroke-width="1.3" fill="none"/>')
    o.append(_arrow(380, 95, 380, 128)); o.append(_arrow(725, 95, 725, 128))
    o.append(_txt(390, 112, "yes, but scored FAIL", 9.5, weight="bold")); o.append(_txt(735, 112, "no", 9.5, weight="bold"))
    o.append(_box(255, 130, 250, 58, "white")); o.append(_txt(380, 152, "Benchmark side", 11, weight="bold", anchor="middle")); o.append(_txt(380, 170, "the check, the simulator, the translation", 9, "#4b5563", anchor="middle")); o.append(_txt(380, 182, "or the tool is wrong", 9, "#4b5563", anchor="middle"))
    o.append(_box(600, 130, 250, 58, "white")); o.append(_txt(725, 152, "Find the decisive step (pipeline §8)", 11, weight="bold", anchor="middle")); o.append(_txt(725, 170, "earliest step that, corrected alone,", 9, "#4b5563", anchor="middle")); o.append(_txt(725, 182, "would most likely have passed", 9, "#4b5563", anchor="middle"))
    o.append(_arrow(725, 188, 725, 212)); o.append(_box(600, 214, 250, 50, "white")); o.append(_txt(725, 234, "Steps 1–7: translation → simulator →", 9.5, anchor="middle")); o.append(_txt(725, 250, "understanding → tool → argument → env → verify", 9.5, anchor="middle"))
    o.append(_box(890, 130, 190, 130, "white", "#d97706", dash=True)); o.append(_txt(905, 152, "Tie-break", 11, "#d97706", "bold"))
    o.append(_txt(905, 172, tiebreak, 9.2, "#4b5563", width=33))
    o.append(_arrow(380, 188, 380, 290)); o.append(_arrow(725, 264, 725, 290))
    o.append(_box(255, 292, 600, 52, "white")); o.append(_txt(555, 314, "One confound label per EN-pass/BN-fail case, plus first failure point and failure type", 11, weight="bold", anchor="middle"))
    o.append(_txt(555, 333, tags, 9, "#4b5563", anchor="middle"))
    o.append(f'<line x1="555" y1="344" x2="555" y2="364" stroke="#d97706" stroke-width="2" marker-end="url(#aa)"/>'); o.append(_txt(565, 362, "the confound is one of seven classes", 9.5, "#d97706", "bold"))
    n = len(families); bw = (W - 40 - (n - 1) * 8) / n
    for i, (name, codes, desc, hi) in enumerate(families):
        x = 20 + i * (bw + 8); o.append(_box(x, 372, bw, 92, "#fffaf3" if hi else "white", "#d97706" if hi else "#b9c0cc", sw=1.6 if hi else 1.2))
        o.append(_txt(x + 8, 391, name, 10, "#b45309" if hi else C["ink"], "bold", width=int(bw / 6.2)))
        o.append(_txt(x + 8, 422, codes, 8.5, "#1f2937", "bold")); o.append(_txt(x + 8, 437, desc, 8.3, "#4b5563", width=int(bw / 5)))
    o.append(_box(20, 478, 520, 62, "white")); o.append(_txt(35, 499, "Is the coding reliable?", 11, weight="bold")); o.append(_txt(35, 518, reliability, 9.3, "#4b5563", width=95))
    o.append(_box(560, 478, 520, 62, "white", "#d97706", sw=1.6)); o.append(_txt(575, 499, applied[0], 11, "#b45309", "bold")); o.append(_txt(575, 518, applied[1], 9.3, "#4b5563", width=95))
    return svg_wrap(W, 548, "".join(o))


def case_figure(title, subtitle, task, en_steps, bn_steps, diverge, checks, verdict, code, stats):
    """One real case through the pipeline (OfficeBench Figure 9).
    en_steps/bn_steps: [(head, sub)], diverge: index in bn_steps, checks: [(ok, name, detail)],
    verdict: (question, answer, sub), code: (CODE, name, desc), stats: [(big, small)]."""
    W = 1100; o = [_txt(10, 20, title, 14, weight="bold"), _txt(10, 37, subtitle, 9.5, C["mute"])]
    o.append(_box(10, 48, 1080, 252, "#f6f6f6", "#d5d8de", r=10)); o.append(_txt(1080, 70, "What the agent did", 11, C["mute"], "bold", "end"))
    o.append(f'<rect x="22" y="58" width="80" height="20" rx="10" fill="#fbeee0" stroke="#e8a663"/>' + _txt(62, 72, "1 · The task", 9.5, "#b45309", "bold", "middle"))
    o.append(_box(22, 85, 215, 200, "white")); o.append(_txt(32, 105, task, 9.6, "#1f2937", width=38))
    o.append(f'<rect x="250" y="58" width="150" height="20" rx="10" fill="#fbeee0" stroke="#e8a663"/>' + _txt(325, 72, "2 · The two runs", 9.5, "#b45309", "bold", "middle"))
    for lane, (lab, steps, col) in enumerate([("EN", en_steps, C["blue"]), ("BN", bn_steps, C["amber"])]):
        y = 92 + lane * 100
        o.append(f'<rect x="250" y="{y + 18}" width="34" height="22" rx="11" fill="{col}"/>' + _txt(267, y + 33, lab, 10, "white", "bold", "middle"))
        k = len(steps); bw = min(175, (790 - (k - 1) * 22) / max(k, 1))
        for i, (h, s) in enumerate(steps):
            x = 295 + i * (bw + 22); hl = lane == 1 and i == diverge
            o.append(_box(x, y, bw, 62, "#fff7ed" if hl else "white", "#d97706" if hl else "#b9c0cc", sw=2 if hl else 1.2))
            o.append(_txt(x + bw / 2, y + 20, h, 9.8, weight="bold", anchor="middle", width=int(bw / 6.3)))
            o.append(_txt(x + bw / 2, y + 40, s, 8.6, "#4b5563", anchor="middle", width=int(bw / 5.2)))
            if i < k - 1: o.append(_arrow(x + bw + 2, y + 31, x + bw + 20, y + 31))
    o.append(_box(10, 310, 1080, 250, "#fffaf3", "#f0d9bd", r=10)); o.append(_txt(1080, 332, "What the pipeline does", 11, "#b45309", "bold", "end"))
    o.append(f'<rect x="22" y="320" width="150" height="20" rx="10" fill="#fbeee0" stroke="#e8a663"/>' + _txt(97, 334, "3 · The checks", 9.5, "#b45309", "bold", "middle"))
    for i, (ok, name, det) in enumerate(checks[:5]):
        y = 348 + i * 40; o.append(_box(22, y, 500, 32, "#eef6ee" if ok else "#fbeaea", "#9cc79c" if ok else "#e0a3a3", r=4))
        o.append(_txt(36, y + 21, "✓" if ok else "✗", 13, "#2e7d32" if ok else "#c62828", "bold")); o.append(_txt(58, y + 20, name, 9.5, weight="bold"))
        o.append(_txt(510, y + 20, det, 8.8, "#4b5563", anchor="end"))
    o.append(_arrow(530, 430, 560, 430))
    o.append(f'<rect x="565" y="320" width="100" height="20" rx="10" fill="#fbeee0" stroke="#e8a663"/>' + _txt(615, 334, "4 · The code", 9.5, "#b45309", "bold", "middle"))
    o.append(_box(565, 348, 260, 56, "white", "#d97706", sw=1.6)); o.append(_txt(695, 371, verdict[0], 10.5, weight="bold", anchor="middle", width=44))
    o.append(_arrow(695, 404, 695, 420)); o.append(_box(575, 422, 240, 44, "white", "#d97706")); o.append(_txt(695, 441, verdict[1], 10, "#2e7d32" if verdict[1].startswith("Yes") else "#c62828", "bold", "middle")); o.append(_txt(695, 457, verdict[2], 8.8, "#4b5563", anchor="middle"))
    o.append(_arrow(695, 466, 695, 482)); o.append(_box(565, 484, 260, 66, "#fdebd3", "#d97706", sw=1.8))
    o.append(_txt(580, 515, code[0], 18, "#d97706", "bold")); o.append(_txt(650, 505, code[1], 10.5, weight="bold")); o.append(_txt(650, 522, code[2], 8.8, "#4b5563", width=30))
    o.append(f'<rect x="850" y="320" width="100" height="20" rx="10" fill="#fbeee0" stroke="#e8a663"/>' + _txt(900, 334, "Not a one-off", 9.5, "#b45309", "bold", "middle"))
    for i, (big, small) in enumerate(stats[:4]):
        o.append(_txt(855, 370 + i * 47, big, 19, "#d97706", "bold")); o.append(_txt(855, 386 + i * 47, small, 8.8, "#4b5563", width=40))
    return svg_wrap(W, 568, "".join(o))


# ----------------------------------------------------------------- html page
CSS = """
@page { size: A4; margin: 16mm 14mm 16mm 14mm; }
body { font-family: 'Segoe UI', 'Nirmala UI', sans-serif; color: #1f2937; font-size: 10pt; line-height: 1.45; background: #fff; }
h1 { font-size: 21pt; line-height: 1.2; margin: 0 0 8px; }
h2 { font-size: 15pt; margin: 22px 0 8px; padding-top: 10px; border-top: 2px solid #e3e6ec; page-break-after: avoid; }
h3 { font-size: 11.5pt; color: #2f5597; margin: 16px 0 6px; page-break-after: avoid; }
p { margin: 6px 0; } ul, ol { margin: 6px 0 6px 18px; padding-left: 4px; } li { margin: 2px 0; }
.lead { font-style: italic; color: #374151; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #eef0f4; padding: 0 3px; border-radius: 3px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 10px; font-size: 8.6pt; page-break-inside: avoid; }
th { background: #2f5597; color: #fff; text-align: left; padding: 5px 6px; font-weight: 600; }
td { padding: 4px 6px; border-bottom: 1px solid #e3e6ec; vertical-align: top; }
tr:nth-child(even) td { background: #f6f8fb; }
td.n, th.n { text-align: right; white-space: nowrap; }
figure { margin: 10px 0 14px; page-break-inside: avoid; } figure svg { max-width: 100%; height: auto; }
figcaption { font-size: 8.8pt; color: #374151; margin-top: 4px; }
.wide { page: wide; }
.note { border-left: 3px solid #d97706; background: #fffaf3; padding: 6px 10px; margin: 8px 0; font-size: 9.2pt; }
.case { page-break-inside: avoid; margin-bottom: 8px; }
.case h4 { color: #2f5597; font-size: 10.5pt; margin: 10px 0 2px; }
.case ul { margin-top: 2px; } .pb { page-break-before: always; }
hr { border: 0; border-top: 2px solid #e3e6ec; margin: 14px 0; }
"""


class Page:
    def __init__(self, title): self.title = title; self.parts = []; self.fig = 0; self.refs = {}

    def h1(self, t): self.parts.append(f"<h1>{esc(t)}</h1>")
    def h2(self, t, pb=False): self.parts.append(f'<h2{" class=pb" if pb else ""}>{esc(t)}</h2>')
    def h3(self, t): self.parts.append(f"<h3>{esc(t)}</h3>")
    def raw(self, h): self.parts.append(h)
    def p(self, h, cls=None): self.parts.append(f'<p{f" class={cls}" if cls else ""}>{h}</p>')
    def note(self, h): self.parts.append(f'<div class="note">{h}</div>')
    def ul(self, items, ordered=False):
        t = "ol" if ordered else "ul"; self.parts.append(f"<{t}>" + "".join(f"<li>{i}</li>" for i in items) + f"</{t}>")

    def table(self, head, rows, num=None, bold_rows=()):
        num = set(num or []); h = "".join(f'<th class="n">{esc(c)}</th>' if i in num else f"<th>{esc(c)}</th>" for i, c in enumerate(head))
        body = ""
        for ri, r in enumerate(rows):
            cells = "".join((f'<td class="n">' if i in num else "<td>") + (f"<b>{c}</b>" if ri in bold_rows else str(c)) + "</td>" for i, c in enumerate(r))
            body += f"<tr>{cells}</tr>"
        self.parts.append(f"<table><tr>{h}</tr>{body}</table>")

    def figure(self, svg, caption, key=None):
        self.fig += 1; n = self.fig
        if key: self.refs[key] = n
        self.parts.append(f'<figure>{svg}<figcaption>Figure {n}. {caption}</figcaption></figure>'); return n

    def html(self):
        body = "".join(self.parts)
        for k, n in self.refs.items(): body = body.replace("[[fig:" + k + "]]", str(n))
        assert "[[fig:" not in body, re.findall(r"\[\[fig:[^\]]+\]\]", body)
        return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc(self.title)}</title><style>{CSS}</style></head><body>{body}</body></html>'

    def save(self, html_path, pdf_path):
        os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
        open(html_path, "w", encoding="utf-8").write(self.html())
        render_pdf(html_path, pdf_path)


def render_pdf(html_path, pdf_path):
    edge = next((p for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", shutil.which("msedge") or ""] if p and os.path.exists(p)), None)
    if not edge: raise SystemExit("Microsoft Edge not found; open the .html and print to PDF instead.")
    url = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
                    f"--print-to-pdf={os.path.abspath(pdf_path)}", url], check=True, timeout=180, capture_output=True)


def dumbbell(rows, names=("English", "Bangla, latest run", "Bangla, first run"), colors=(C["gEN"], C["gBN"], "#f2b46b"), width=7.4, note=None):
    """rows: [(label, en, bn_latest, bn_first)] partial scores in [0, 1], one row per task."""
    fig, ax = plt.subplots(figsize=(width, 0.27 * len(rows) + 0.9)); y = np.arange(len(rows))[::-1]
    for yi, (lab, e, b, f) in zip(y, rows):
        if yi % 2 == 0: ax.axhspan(yi - .5, yi + .5, color="#f4f6f9", zorder=0)
        ax.plot([min(e, b, f), max(e, b, f)], [yi, yi], color="#c0c6d0", lw=1.6, zorder=1)
        ax.scatter([f], [yi], s=26, color=colors[2], zorder=2, label=names[2] if yi == y[0] else None)
        ax.scatter([b], [yi], s=34, color=colors[1], zorder=3, label=names[1] if yi == y[0] else None)
        ax.scatter([e], [yi], s=34, color=colors[0], marker="D", zorder=4, label=names[0] if yi == y[0] else None)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=7); ax.set_xlim(-0.03, 1.03)
    ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"], fontsize=7)
    ax.set_xlabel("share of checkpoint points earned", fontsize=7.5, color=C["mute"]); _clean(ax, True); ax.yaxis.grid(False); ax.set_ylim(-.6, len(rows) - .4)
    ax.legend(ncol=3, frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.4, 1.0))
    if note: fig.text(0.5, -0.02, note, ha="center", fontsize=7, color=C["mute"])
    return _svg(fig)
