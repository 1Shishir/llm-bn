1. **Overall MELR** → all datasets + both models → EN vs BN.
2. **McNemar + Holm** → each Dataset × Model pair.
3. **Effect size + 95% CI** → overall and each pair.
4. **Failure analysis** → where BN fails compared with EN.
5. **Confound analysis** → simulator/tool/environment issues.
6. **Then strengthen with 3 runs** if compute allows.

## **4. Failure analysis**

1. **Create a row for every task**
Dataset, Model, Task Id, EN, BN (Pass/Fail)
2. **Save the full trajectory**
    - User instruction
    - Agent reasoning/trajectory if available
    - Tool calls
    - Tool arguments
    - Tool results
    - Final answer
    - Environment state (The relevant state of the benchmark/system before and after the agent acts)
    - Error messages
    - Number of steps
3. **Create failure taxonomy**
    1. Understanding failure (The agent misunderstood what the Bangla user requested)
    2. Planning/reasoning failure (The agent understood the request but planned the wrong sequence of actions)
    3. Wrong tool/action (The agent understood the task but selected the wrong tool/action)
    4. Wrong tool argument (Correct tool, incorrect parameter)
    5. Execution/environment failure (Agent requested the correct action, but the environment/tool failed)
    6. Verification failure (The agent performed an action but failed to check whether it actually succeeded)
    7. Premature abandonment (The agent gives up before completing the task even though the task could still be completed)
    8. Unclear
4. **Label EN and BN independently**
BN failure, EN failure
5. **Focus on paired regressions**
EN PASS → BN FAIL, EN FAIL → BN PASS
6. **Compare with English failures**
EN PASS → BN FAIL, EN FAIL → BN FAIL
Failure type, EN→BN regression, Both fail
7. **Final failure figure**
Failure distribution for English–Bangla regressions
Failure type, EN→BN regression, Both fail

****

## 5. Confound analysis — IS IT REALLY BECAUSE OF BANGLA?

1. **Start with every EN PASS → BN FAIL**
2. **Use a confound taxonomy**
    1. Genuine language-related
        1. The Bangla instruction caused a problem in:
        - understanding
        - interpretation
        - entity identification
        - semantic reasoning
        - language-to-action conversion
    2. User-simulator error
    3. Tool/environment failure
    4. Benchmark/task ambiguity
    5. Model/system issue (Failure happens in both languages)
3. The most important distinction
    1. Was the user's Bangla instruction understood correctly?
    2. Did the agent choose the correct action/tool?
    3. Were the tool arguments correct?
    4. Did the environment execute it correctly?
    5. **Did the Bangla user simulator provide correct information?**
4. Create confound table
Dataset, Model, Task, EN, BN, Failure type, Cause
5. Report the numbers