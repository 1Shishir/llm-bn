import os, subprocess, sys
R = r"."
EN_S, BN_S = f"{R}/tau2-bench/data/simulations", f"{R}/tau2-bench-bn/data/simulations"
pairs = []
for model, enp, bnp in [("gemma", "en", "bn"), ("oss", "oss_en", "oss_bn")]:
    for dom in ["airline", "retail", "telecom", "banking", "mock"]:
        for part in ["100", "inc", "add"]:
            en = f"{enp}{part}_{dom}" if part == "100" else f"{enp}_{part}_{dom}"
            bn = f"{bnp}{part}_{dom}" if part == "100" else f"{bnp}_{part}_{dom}"
            if all(os.path.exists(f"{root}/{r}/results.json") for root, r in ((EN_S, en), (BN_S, bn))):
                pairs += ["--pair", f"{dom},{en},{bn},{model},{part}"]
subprocess.run([sys.executable, f"{R}/analysis/build_paired_excel.py", "--sim", EN_S, "--bn-sim", BN_S,
                "--out", f"{R}/analysis/paired_table_by_domain.xlsx", "--source", "primary"] + pairs)
