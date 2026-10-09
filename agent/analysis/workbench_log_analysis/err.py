import pandas as pd, re
R='./benchmarks/WorkBench-bangla-main/results/comparisons/'
def cls(e):
    if pd.isna(e) or e=='': return 'none'
    if re.search(r'500|timed out|Connection|APITimeout|Internal Server',e): return 'provider'
    if 'unexpected keyword' in e: return 'model_bad_kwarg'
    if 'iteration limit' in e: return 'iteration_limit'
    return 'other:'+e[:40]
for k in ['ollama-gpt-oss-20b','ollama-gemma4-31b']:
    d=R+f'pilot_{k}_c6_vs_c0/'
    a=pd.read_csv(d+'per_task_ref.csv'); b=pd.read_csv(d+'per_task_treat.csv'); p=pd.read_csv(d+'paired.csv')
    for n,x in [('EN',a),('BN',b)]:
        x['ec']=x.error.map(cls)
        print(k,n,x.ec.value_counts().to_dict(), 'correct among error rows:', int(x[x.ec!='none'].correct.sum()))
    m=a[['task_uid','ec','correct']].merge(b[['task_uid','ec','correct']],on='task_uid',suffixes=('_en','_bn')).merge(p[['task_uid','pair_class']],on='task_uid')
    print(m[(m.ec_en!='none')|(m.ec_bn!='none')].sort_values('pair_class').to_string(index=False))
    # sensitivity: treat provider errors as missing (drop pairs where either side provider error)
    from scipy.stats import binomtest
    for lab,drop in [('all',[]),('drop provider-error pairs',['provider'])]:
        mm=m[~(m.ec_en.isin(drop)|m.ec_bn.isin(drop))]
        b_=int(((mm.correct_en==1)&(mm.correct_bn==0)).sum()); c_=int(((mm.correct_en==0)&(mm.correct_bn==1)).sum())
        pv=binomtest(b_,b_+c_,0.5).pvalue if b_+c_ else 1
        print(f'  {lab}: n={len(mm)} EN={mm.correct_en.mean():.3f} BN={mm.correct_bn.mean():.3f} b={b_} c={c_} McNemar exact p={pv:.3f}')
