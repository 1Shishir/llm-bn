"""WorkBench (EN C0 vs BN C6) log + per-task efficiency analysis. Read-only on inputs."""
import re, glob, json, sys
import pandas as pd, numpy as np
from scipy import stats
R='./benchmarks/WorkBench-bangla-main/results/'
out=[]
def P(*a):
    s=' '.join(str(x) for x in a); print(s); out.append(s)

models={'gemma4:31b':'ollama-gemma4-31b','gpt-oss:20b':'ollama-gpt-oss-20b'}
# ---- 1. per-task efficiency (requests, tool calls) EN vs BN
P('## 1. Per-task efficiency (n_llm_requests, n_tool_calls) EN(C0) vs BN(C6)')
for m,k in models.items():
    d=f'{R}comparisons/pilot_{k}_c6_vs_c0/'
    a=pd.read_csv(d+'per_task_ref.csv'); b=pd.read_csv(d+'per_task_treat.csv')
    x=a.merge(b,on='task_uid',suffixes=('_en','_bn'))
    for col in ['n_llm_requests','n_tool_calls']:
        e,bn=x[col+'_en'],x[col+'_bn']
        w=stats.wilcoxon(e,bn,zero_method='wilcox') if (e-bn).abs().sum()>0 else None
        P(f'{m} {col}: EN mean {e.mean():.2f} median {e.median()} | BN mean {bn.mean():.2f} median {bn.median()} | BN/EN {bn.sum()/e.sum():.3f} | Wilcoxon p={w.pvalue:.3f}' if w else f'{m} {col} identical')
    # zero-call runs, errors
    for s in ['en','bn']:
        P(f'  {m} {s}: zero tool-call runs={int((x["n_tool_calls_"+s]==0).sum())}, harness error rows={int(x["error_"+s].notna().sum())}, side-effect rate={x["side_effect_"+s].mean():.3f}, total requests={int(x["n_llm_requests_"+s].sum())}')
    # efficiency by pair class
    pc=pd.read_csv(d+'paired.csv')[['task_uid','pair_class']]
    y=x.merge(pc,on='task_uid')
    g=y.groupby('pair_class')[['n_tool_calls_en','n_tool_calls_bn','n_llm_requests_en','n_llm_requests_bn']].mean().round(2)
    P(g.to_string())
    # per domain tool calls ratio
    g2=y.groupby('domain_en')[['n_tool_calls_en','n_tool_calls_bn']].sum(); g2['ratio']=(g2.n_tool_calls_bn/g2.n_tool_calls_en).round(3)
    P(g2.to_string())
    # correct vs over-calling
    y['dcalls']=y.n_tool_calls_bn-y.n_tool_calls_en
    P(f'  {m}: tasks where BN used more tool calls={int((y.dcalls>0).sum())}, fewer={int((y.dcalls<0).sum())}, same={int((y.dcalls==0).sum())}')
    P(f'  {m}: pass rate when BN used MORE calls: EN {y[y.dcalls>0].correct_en.mean():.2f} BN {y[y.dcalls>0].correct_bn.mean():.2f}; FEWER: EN {y[y.dcalls<0].correct_en.mean():.2f} BN {y[y.dcalls<0].correct_bn.mean():.2f}')

# ---- 2. log parsing: time per task, steps, errors, retries
P('\n## 2. Log parsing (### Steps / Time / Error, retries)')
def parse(path):
    rows=[];cur=None
    txt=open(path,encoding='utf-8',errors='replace').read().replace('\r','')
    # insert newlines before known tokens that got glued ("Error: noneINFO:")
    txt=re.sub(r'(?<!\n)(INFO: HTTP)',r'\n\1',txt)
    retries={'timeout':0,'500':0,'conn':0,'other':0}
    for ln in txt.split('\n'):
        m=re.match(r'### Steps: (\d+) \| Time: ([\d.]+)s \| Error: (.*)',ln)
        if m: rows.append((int(m[1]),float(m[2]),m[3].strip()))
        if ln.startswith('Retryable error'):
            if 'Timeout' in ln: retries['timeout']+=1
            elif '500' in ln or 'InternalServer' in ln: retries['500']+=1
            elif 'Connection' in ln: retries['conn']+=1
            else: retries['other']+=1
    http=len(re.findall(r'HTTP/1.1 (\d+)',txt)); non200=len(re.findall(r'HTTP/1.1 (?!200)\d+',txt))
    return pd.DataFrame(rows,columns=['steps','time','error']),retries,http,non200
files={'gemma C0':R+'logs/pilot/ollama-gemma4-31b/c0_2026-10-04.log','gemma C1':R+'logs/pilot/ollama-gemma4-31b/c1_2026-10-04.log','gemma C6':R+'logs/pilot/ollama-gemma4-31b/c6_2026-10-05_16-12-02.log',
'gpt-oss C0 (resumed run)':R+'logs/pilot/ollama-gpt-oss-20b/c0_2026-10-05_22-53-07.log','gpt-oss C6 (resumed run)':R+'logs/pilot/ollama-gpt-oss-20b/c6_2026-10-07_05-53-19.log',
'gpt-oss C0 (1st pass)':R+'logs/pilot/ollama-gpt-oss-20b/c0_2026-10-05_21-50-28.log','gpt-oss C6 (1st pass)':R+'logs/pilot/ollama-gpt-oss-20b/c6_2026-10-05_23-57-37.log'}
res={}
for n,f in files.items():
    df,rt,http,non200=parse(f); res[n]=df
    ok=df[df.error=='none']
    P(f'{n}: tasks logged={len(df)}, wall time sum={df.time.sum()/60:.1f} min, median/task={df.time.median():.1f}s, p90={df.time.quantile(.9):.1f}s, max={df.time.max():.0f}s, steps mean={df.steps.mean():.2f}, errored={int((df.error!="none").sum())}, retries={rt}, HTTP calls={http} (non-200={non200})')
    if len(df)-len(ok): P('   errors:',df[df.error!='none'].error.str.slice(0,70).value_counts().to_dict())
# EN vs BN time on gemma (clean) 
a,b=res['gemma C0'],res['gemma C6']
P(f"gemma time/task EN {a.time.mean():.1f}s vs BN {b.time.mean():.1f}s; Mann-Whitney p={stats.mannwhitneyu(a.time,b.time).pvalue:.3f}; steps EN {a.steps.mean():.2f} vs BN {b.steps.mean():.2f}, p={stats.mannwhitneyu(a.steps,b.steps).pvalue:.3f}")
open('./agent/analysis/workbench_log_analysis/log_analysis_output.txt','w',encoding='utf-8').write('\n'.join(out))
