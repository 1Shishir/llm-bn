import numpy as np, pandas as pd
from scipy.stats import binomtest
rng = np.random.default_rng(1)
x = pd.read_excel("analysis/paired_table_merged.xlsx", sheet_name=None)
DOM = ["airline", "retail", "telecom", "banking"]
def usable(b, cols): return b[cols].fillna("").isin(["PASS", "FAIL"]).all(axis=1)
all4 = pd.concat([x[d][usable(x[d], ["gemma_EN", "gemma_BN", "oss_EN", "oss_BN"])] for d in DOM])
gem = pd.concat([x[d][usable(x[d], ["gemma_EN", "gemma_BN"])] for d in DOM])
def arr(df, tag): return (df[f"{tag}_EN"] == "PASS").to_numpy(), (df[f"{tag}_BN"] == "PASS").to_numpy()
def core(en, bn):
    pf, fp = int((en & ~bn).sum()), int((~en & bn).sum()); n = len(en)
    p = binomtest(pf, pf + fp, 0.5).pvalue if pf + fp else 1.0
    g = pf / (pf + fp) - 0.5 if pf + fp else 0.0
    orr = (pf + .5) / (fp + .5); se = np.sqrt(1 / (pf + .5) + 1 / (fp + .5))
    return dict(n=n, EN=en.mean(), BN=bn.mean(), gap=en.mean() - bn.mean(), PF=pf, FP=fp, p=p,
                cohens_g=g, OR=orr, OR_lo=np.exp(np.log(orr) - 1.96 * se), OR_hi=np.exp(np.log(orr) + 1.96 * se))
def holm(ps):
    o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1, run)
    return adj
# 1+2: per domain/model with Holm and effect sizes
rows = []
for d in DOM:
    sub = all4[all4.Domain == d]
    for tag, m in [("gemma", "gemma4-31b"), ("oss", "gpt-oss")]:
        rows.append(dict(Domain=d, Model=m, **core(*arr(sub, tag))))
t = pd.DataFrame(rows); t["p_holm"] = holm(t.p.to_numpy())
ov = pd.DataFrame([dict(Domain="ALL", Model=m, **core(*arr(all4, tag))) for tag, m in [("gemma", "gemma4-31b"), ("oss", "gpt-oss")]])
ov["p_holm"] = holm(ov.p.to_numpy())
res1 = pd.concat([ov, t], ignore_index=True)
# 3: do models differ in gap? paired bootstrap over tasks
def gapdiff(df, B=5000):
    ge, gb = arr(df, "gemma"); oe, ob = arr(df, "oss"); n = len(df)
    obs = (ge.mean() - gb.mean()) - (oe.mean() - ob.mean()); bs = []
    for _ in range(B):
        i = rng.integers(0, n, n); bs.append((ge[i].mean() - gb[i].mean()) - (oe[i].mean() - ob[i].mean()))
    lo, hi = np.percentile(bs, [2.5, 97.5]); p = 2 * min((np.array(bs) <= 0).mean(), (np.array(bs) >= 0).mean())
    return dict(n=n, gemma_gap_minus_oss_gap=obs, CI_lo=lo, CI_hi=hi, boot_p=min(1, p))
res3 = pd.DataFrame([dict(Subset="ALL 130", **gapdiff(all4))] +
                    [dict(Subset=d, **gapdiff(all4[all4.Domain == d])) for d in ["airline", "retail"]] +
                    [dict(Subset="130 without telecom", **gapdiff(all4[all4.Domain != "telecom"]))])
# 4: sensitivity for gemma
sens = []
for name, df in [("gemma all 435", gem), ("gemma 435 w/o telecom", gem[gem.Domain != "telecom"]), ("gemma 130 only", all4),
                 ("gemma 130 w/o telecom", all4[all4.Domain != "telecom"]), ("oss 130 w/o telecom", all4[all4.Domain != "telecom"])]:
    tag = "oss" if name.startswith("oss") else "gemma"
    c = core(*arr(df, tag)); c["MELR"] = c["gap"] / c["EN"]; sens.append(dict(Subset=name, **c))
res4 = pd.DataFrame(sens)
with pd.ExcelWriter("analysis/step2_inference_130.xlsx") as w:
    res1.to_excel(w, sheet_name="domain_model_holm_effect", index=False); res3.to_excel(w, sheet_name="model_gap_difference", index=False); res4.to_excel(w, sheet_name="sensitivity", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(res1.round(3).to_string(index=False)); print(); print(res3.round(3).to_string(index=False)); print(); print(res4.round(3).to_string(index=False))
