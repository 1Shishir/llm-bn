import pandas as pd
from sklearn.metrics import cohen_kappa_score
key = pd.read_excel("step5_ANSWER_KEY_do_not_share.xlsx")
rev = pd.read_csv("step5_review_package/reviewer_labels.csv", encoding="utf-8-sig")
m = key.merge(rev, on="Case_ID")
for a, b in [("first_failure_point", "Reviewer_First_Failure_Point"), ("failure_type", "Reviewer_Failure_Type"), ("confound", "Reviewer_Confound")]:
    agree = (m[a] == m[b]).mean(); k = cohen_kappa_score(m[a], m[b])
    print(f"{a}: agreement {agree:.0%} ({(m[a]==m[b]).sum()}/{len(m)}), kappa {k:.2f}")
# collapsed confound: artifact (simulator/translation/tool) vs agent-side (genuine/general)
art = lambda s: "artifact" if s in ("Bangla user-simulator error", "Translation/localization error", "Tool/environment failure") else "agent"
print("artifact-vs-agent agreement:", (m.confound.map(art) == m.Reviewer_Confound.map(art)).mean().round(2),
      "kappa", round(cohen_kappa_score(m.confound.map(art), m.Reviewer_Confound.map(art)), 2))
print(m[m.confound != m.Reviewer_Confound][["Case_ID", "domain", "model", "confound", "Reviewer_Confound"]].to_string(index=False))
