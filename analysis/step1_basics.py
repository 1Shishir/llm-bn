import numpy as np, pandas as pd
from scipy.stats import binomtest
rng = np.random.default_rng(0)
x = pd.read_excel("analysis/paired_table_merged.xlsx", sheet_name=None)
parts = []
for d in ["airline", "retail", "telecom", "banking"]:
    b = x[d]; ok = b[["gemma_EN", "gemma_BN", "oss_EN", "oss_BN"]].fillna("").isin(["PASS", "FAIL"]).all(axis=1)
    parts.append(b[ok])
df = pd.concat(parts)
def stats(sub, tag):
    en = (sub[f"{tag}_EN"] == "PASS").to_numpy(); bn = (sub[f"{tag}_BN"] == "PASS").to_numpy()
    n = len(en); pp = (en & bn).sum(); pf = (en & ~bn).sum(); fp = (~en & bn).sum(); ff = (~en & ~bn).sum()
    er, br = en.mean(), bn.mean(); melr = (er - br) / er if er else np.nan
    p = binomtest(int(pf), int(pf + fp), 0.5).pvalue if pf + fp else 1.0
    bs = []
    for _ in range(2000):
        i = rng.integers(0, n, n); e = en[i].mean()
        if e: bs.append((e - bn[i].mean()) / e)
    lo, hi = np.percentile(bs, [2.5, 97.5]) if bs else (np.nan, np.nan)
    return dict(n=n, EN_rate=er, BN_rate=br, gap=er - br, MELR=melr, MELR_CI_lo=lo, MELR_CI_hi=hi,
                PP=pp, PF=pf, FP=fp, FF=ff, McNemar_p=p)
rows = []
for dom in ["ALL", "airline", "retail", "telecom", "banking"]:
    sub = df if dom == "ALL" else df[df.Domain == dom]
    for tag, m in [("gemma", "gemma4-31b"), ("oss", "gpt-oss")]:
        rows.append(dict(Domain=dom, Model=m, **stats(sub, tag)))
r = pd.DataFrame(rows)
r.to_excel("analysis/step1_basic_metrics_130.xlsx", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(r.round(3).to_string(index=False))
# both models fail in BN while both pass in EN
c = df[(df.gemma_Outcome == "EN-pass/BN-fail") & (df.oss_Outcome == "EN-pass/BN-fail")]
print("EN-pass/BN-fail in both models:", len(c), "| gemma only:", ((df.gemma_Outcome == "EN-pass/BN-fail") & (df.oss_Outcome != "EN-pass/BN-fail")).sum(), "| oss only:", ((df.oss_Outcome == "EN-pass/BN-fail") & (df.gemma_Outcome != "EN-pass/BN-fail")).sum())
