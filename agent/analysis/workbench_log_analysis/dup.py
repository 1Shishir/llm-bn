import pandas as pd, json
R='./benchmarks/WorkBench-bangla-main/results/failure_pipeline/'
t=pd.read_csv(R+'pilot_ollama-gemma4-31b_c6_vs_c0/task_table.csv')
for _,r in t.iterrows():
    j=json.loads(r.en_final_state); ro=j['read_only']; d=len(ro)-len(set(ro))
    if d>0: print(r.task_uid, r.pair_class, 'EN dup reads',d,'of',len(ro),'| BN reads',len(json.loads(r.bn_final_state)['read_only']))
