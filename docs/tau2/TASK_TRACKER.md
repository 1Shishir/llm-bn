# τ²-bench Bangla-vs-English — Task Tracker

_Last updated: 2026-10-03. Model `openai/gemma4:31b` (Ollama), seed 301, 1 trial, concurrency 2._

This file tracks the three 250-task sets, their English run, Bangla translation, and Bangla run.

## Legend
- ✅ done · ⬜ not done · 🚫 blocked
- "non-fail" = simulations whose `termination_reason` does NOT contain `error`
  (quota / `gpt-4.1` nl-judge / infra failures are excluded on both languages at analysis time).

---

## Overview

| Set | What it is | EN run | BN translated | BN run |
|---|---|---|---|---|
| **Set 1** | original 250 (mixed domain) | ✅ `en100_*`, `en_inc_*`, `en_add_*` | ✅ `*_bn.json` | ✅ `bn100_*`, `bn_inc_*`, `bn_add_*` |
| **Set 3** | 2nd trial of Set 1's **same** 250 (seed 301) | ✅ `s3_en_*` | ✅ reuses Set 1's `*_bn.json` (0 missing) | ⬜ 🚫 not run (Ollama quota 429) |
| **Teammate 250** | **new, non-overlapping** 250 (retail 49 / banking 57 / telecom 144) | ⬜ | ⬜ **needs translating** | ⬜ |

ID facts (verified): Set 3 EN ∩ Set 1 BN = **200/200** (0 untranslated). Set 3 EN ∩ Teammate 250 = **0**.

---

## Set 1 — original 250  (EN ✅ · BN ✅)

| Domain | Part | EN sims (non-fail/fail) | BN sims | BN task file |
|---|---|---|---|---|
| airline | 100 | 25 (25/0) | 25 | tasks_bn.json=25 |
| retail | 100 | 25 (18/7) | 25 | tasks_bn.json=25 |
| telecom | 100 | 25 (25/0) | 25 | tasks_bn.json=25 |
| banking | 100 | 15 (15/0) | 15 | tasks_bn.json=15 |
| mock | 100 | 10 (10/0) | 10 | tasks_bn.json=10 |
| airline | inc | 25 (25/0) | 25 | tasks_inc_bn.json=25 |
| retail | inc | 40 (23/17) | 40 | tasks_inc_bn.json=40 |
| telecom | inc | 45 (45/0) | 45 | tasks_inc_bn.json=45 |
| banking | inc | 40 (40/0) | 40 | tasks_inc_bn.json=40 |
| telecom | add | 24 (20/4) | 24 | tasks_add_bn.json=24 |
| **Total** | | **274** | **274** | |

- [x] EN run complete
- [x] BN translated
- [x] BN run complete

---

## Set 3 — 2nd trial of Set 1's 250  (EN ✅ · BN translated ✅ · BN run ⬜)

| Domain | Part | EN sims (non-fail/fail) | BN run dir | BN task file (ready) |
|---|---|---|---|---|
| airline | 100 | 25 (25/0) | ⬜ s3_bn100_airline | tasks_bn.json=25 |
| retail | 100 | 25 (18/7) | ⬜ s3_bn100_retail | tasks_bn.json=25 |
| telecom | 100 | 25 (25/0) | ⬜ s3_bn100_telecom | tasks_bn.json=25 |
| banking | 100 | 15 (15/0) | ⬜ s3_bn100_banking | tasks_bn.json=15 |
| mock | 100 | 10 (10/0) | ⬜ s3_bn100_mock | tasks_bn.json=10 |
| airline | inc | 25 (25/0) | ⬜ s3_bn_inc_airline | tasks_inc_bn.json=25 |
| retail | inc | 40 (23/17) | ⬜ s3_bn_inc_retail | tasks_inc_bn.json=40 |
| telecom | inc | 36 (36/0) ⚠️ 9 skipped | ⬜ s3_bn_inc_telecom | tasks_inc_bn.json=45 |
| banking | inc | 40 (40/0) | ⬜ s3_bn_inc_banking | tasks_inc_bn.json=40 |
| telecom | add | 24 (12/12) ⚠️ 12 quota-fail | ⬜ s3_bn_add_telecom | tasks_add_bn.json=24 |
| **Total** | | **265 ran** (254 non-fail) | 0 run | 284 translated |

- [x] EN run complete (265/274 sims)
- [x] BN translated (reuses Set 1 files — 0 missing for all non-fail tasks)
- [ ] BN run — **blocked on Ollama monthly-quota 429**; use `bash run_set3.sh bn` once a working key is set. `--auto-resume` already added.

### Set 3 EN known gaps (not translation issues)
- `s3_en_inc_telecom`: 9 tasks never ran (resume prompt had no TTY). `--auto-resume` fix added; rerun fills them.
- `s3_en_add_telecom`: 12 tasks failed on `monthly usage limit` (quota). Rerun on a fresh key.
- retail `100`/`inc`: 7+17 saved as infra error because the nl-judge calls `gpt-4.1-2025-04-14` (not on Ollama). Dropped on both EN and BN per methodology — do **not** rerun.

---

## Teammate 250 — new non-overlapping  (NOT translated, NOT run)

IDs tracked in `bn_work/teammate_250_ids.json` (retail 49 / banking 57 / telecom 144).

- [ ] Select task files (`select_new250.py` → `tasks_new.json` + telecom `split_new.json`)
- [ ] EN run (`run_en_new.sh` → `tm_en_*`)
- [ ] **Translate to Bangla** (`bn_new/bn_<domain>_new.json`; telecom via `gen_bn_telecom_new.py`) — _per `docs/teammate_instructions/TEAMMATE_HANDOFF.md` §4_
- [ ] Build BN task files (`build_bn_new.py` → `tasks_new_bn.json`)
- [ ] BN run (`run_bn_new.sh` → `tm_bn_*`)

---

## Immediate next actions
1. Get an Ollama key with remaining quota (different account — same-account new key does NOT reset the monthly cap).
2. `bash run_set3.sh bn` → produces `s3_bn_*` (reuses existing Bangla translations). This brings Bangla up to ~2 × 250.
3. (Optional) Rerun `run_set3.sh en` to backfill the 9 skipped telecom + 12 quota-failed add_telecom.
4. Teammate 250 is a separate workstream — only that set still needs Bangla translation.
