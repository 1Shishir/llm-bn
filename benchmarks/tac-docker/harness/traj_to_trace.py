#!/usr/bin/env python3
"""Render an OpenHands trajectory (traj_<task>.json) as a readable step-by-step trace.

For every step it shows, in order: the agent's THINKING (the LLM's `thought`), the
ACTION it took (bash command / python / browser actions / message), and the RESULT
(the observation returned). This is the artifact to read when finding out *why* a task
failed: it is the full input -> think -> act -> result -> think -> ... sequence.

Usage:
    python traj_to_trace.py <traj.json> [<out.txt>]   # one file
    python traj_to_trace.py --dir <outputs_dir>        # every traj_*.json in a dir
The score from the matching eval_<task>.json is included in the header when present.
"""
import json
import os
import sys
import glob


def clip(s, n):
    s = '' if s is None else str(s)
    return s if len(s) <= n else s[:n] + f'\n        ... [truncated, {len(s) - n} more chars]'


def render(traj_path, out_path=None):
    with open(traj_path, encoding='utf-8') as f:
        traj = json.load(f)

    task = os.path.basename(traj_path).replace('traj_', '').replace('.json', '')
    eval_path = os.path.join(os.path.dirname(traj_path), f'eval_{task}.json')
    score_line = 'score: (no eval file found)'
    if os.path.exists(eval_path):
        try:
            e = json.load(open(eval_path, encoding='utf-8'))
            fs = e.get('final_score', {})
            cps = ' '.join(f"cp{i + 1}={c['result']}/{c['total']}" for i, c in enumerate(e.get('checkpoints', [])))
            score_line = f"score: {fs.get('result')} / {fs.get('total')}   [{cps}]"
        except Exception as ex:
            score_line = f'score: (could not read eval file: {ex})'

    # token usage: OpenHands tracks a cumulative accumulated_token_usage; the last one wins.
    tok = None
    calls = 0
    for h in traj:
        lm = h.get('llm_metrics')
        if isinstance(lm, dict) and lm.get('accumulated_token_usage'):
            tok = lm['accumulated_token_usage']
        if ((h.get('tool_call_metadata') or {}).get('model_response') or {}).get('usage'):
            calls += 1
    if tok:
        tok_line = (f"tokens : prompt={tok.get('prompt_tokens',0):,}  "
                    f"completion={tok.get('completion_tokens',0):,}  "
                    f"cache_read={tok.get('cache_read_tokens',0):,}  "
                    f"(LLM calls={calls}, model={tok.get('model','?')})")
    else:
        tok_line = f"tokens : (not recorded)  LLM calls={calls}"

    L = []
    L.append('=' * 78)
    L.append(f'TASK   : {task}')
    L.append(f'{score_line}')
    L.append(f'{tok_line}')
    L.append(f'steps  : {len(traj)} trajectory entries')
    L.append('=' * 78)
    L.append('Legend:  [THINK] LLM reasoning   [ACT] action taken   [RESULT] observation')
    L.append('')

    step = 0
    for h in traj:
        kind = h.get('action')
        args = h.get('args') or {}
        obs = h.get('observation')

        if kind == 'system':
            L.append('--- SYSTEM PROMPT (agent role + tools) ' + '-' * 39)
            L.append(clip(args.get('content'), 1500))
            L.append('')
            continue

        if kind == 'message':
            src = h.get('source', '')
            L.append(f'--- INPUT / MESSAGE (from {src}) ' + '-' * 44)
            L.append(clip(args.get('content'), 4000))
            L.append('')
            continue

        # observations (results of the previous action)
        if obs is not None:
            if obs == 'recall':
                continue  # workspace-context boilerplate
            label = {'run': 'bash output', 'browse': 'browser page', 'run_ipython': 'python output'}.get(obs, obs)
            success = h.get('success')
            tail = '' if success is None else f'  (success={success})'
            L.append(f'    [RESULT: {label}]{tail}')
            L.append('    ' + clip(h.get('content'), 2500).replace('\n', '\n    '))
            L.append('')
            continue

        # actions
        thought = args.get('thought') or args.get('final_thought') or ''
        if kind in ('run', 'browse_interactive', 'run_ipython', 'finish', 'recall'):
            step += 1
            L.append(f'========== STEP {step} :: {kind} ' + '=' * (52 - len(str(step)) - len(kind)))
            if thought.strip():
                L.append('  [THINK]')
                L.append('    ' + clip(thought, 3000).replace('\n', '\n    '))
            if kind == 'run':
                L.append('  [ACT: bash]')
                L.append('    $ ' + clip(args.get('command'), 2000).replace('\n', '\n      '))
            elif kind == 'run_ipython':
                L.append('  [ACT: python]')
                L.append('    ' + clip(args.get('code'), 2000).replace('\n', '\n    '))
            elif kind == 'browse_interactive':
                L.append('  [ACT: browser]')
                L.append('    ' + clip(args.get('browser_actions'), 1500).replace('\n', '\n    '))
            elif kind == 'finish':
                L.append('  [ACT: finish]  task_completed=' + str(args.get('task_completed')))
                if args.get('final_thought') and not thought.strip():
                    L.append('    ' + clip(args.get('final_thought'), 3000).replace('\n', '\n    '))
            L.append('')

    if out_path is None:
        out_path = traj_path.replace('traj_', 'trace_').replace('.json', '.txt')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))
    return out_path


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(1)
    if a[0] == '--dir':
        d = a[1]
        n = 0
        for p in sorted(glob.glob(os.path.join(d, 'traj_*.json'))):
            out = render(p)
            print('wrote', out)
            n += 1
        print(f'{n} trace(s) written')
    else:
        out = render(a[0], a[1] if len(a) > 1 else None)
        print('wrote', out)


if __name__ == '__main__':
    main()
