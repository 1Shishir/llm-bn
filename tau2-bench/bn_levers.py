# -*- coding: utf-8 -*-
"""Toggle the 3 full-Bangla levers on/off (idempotent, marker-based).
  python bn_levers.py on    # apply Bangla directives + greeting
  python bn_levers.py off   # restore English
Levers: (1) agent directive in llm_agent.py AGENT_INSTRUCTION,
        (2) user-sim directive appended to simulation_guidelines.md,
        (3) orchestrator opening greeting."""
import sys

AGENT = "src/tau2/agent/llm_agent.py"
USERSIM = "data/tau2/user_simulator/simulation_guidelines.md"
ORCH = "src/tau2/orchestrator/orchestrator.py"

AGENT_ANCHOR = ("Try to be helpful and always follow the policy. "
                "Always make sure you generate valid JSON only.")
AGENT_BN = ("\n\n# >>>BN_LANG\n"
    "ভাষা নির্দেশনা (LANGUAGE): ব্যবহারকারীর উদ্দেশ্যে লেখা প্রতিটি বার্তা এবং আপনার সমস্ত "
    "যুক্তি/চিন্তা অবশ্যই বাংলায় লিখুন। তবে সমস্ত tool call, argument, JSON key/value, id, "
    "reservation code, এবং নম্বর ইংরেজিতে যেমন আছে তেমন রাখুন — অনুবাদ করবেন না।"
    "\n# <<<BN_LANG")

USERSIM_BN = ("\n\n<!-- >>>BN_LANG -->\n"
    "ভাষা নির্দেশনা: ব্যবহারকারী (user) হিসেবে আপনার লেখা প্রতিটি বার্তা অবশ্যই বাংলায় লিখুন। "
    "তবে id, reservation code, confirmation number, নম্বর, email, এবং নিয়ন্ত্রণ টোকেন "
    "(###STOP###, ###TRANSFER###, ###OUT-OF-SCOPE###) ইংরেজিতে যেমন আছে তেমন রাখুন — "
    "অনুবাদ করবেন না।\n<!-- <<<BN_LANG -->")

ORCH_EN = 'content="Hi! How can I help you today?"'
ORCH_BN = 'content="হ্যালো! আমি কীভাবে আপনাকে সাহায্য করতে পারি?"'


def read(p):
    return open(p, encoding="utf-8").read()

def write(p, s):
    open(p, "w", encoding="utf-8").write(s)

def strip_block(text, start, end):
    while start in text and end in text:
        i = text.index(start); j = text.index(end) + len(end)
        text = text[:i] + text[j:]
    return text


def apply(on):
    # (1) agent
    a = read(AGENT)
    a = strip_block(a, "\n\n# >>>BN_LANG", "# <<<BN_LANG")
    if on:
        assert AGENT_ANCHOR in a, "agent anchor missing"
        a = a.replace(AGENT_ANCHOR, AGENT_ANCHOR + AGENT_BN, 1)
    write(AGENT, a)
    # (2) user sim
    u = read(USERSIM)
    u = strip_block(u, "\n\n<!-- >>>BN_LANG -->", "<!-- <<<BN_LANG -->")
    if on:
        u = u.rstrip() + USERSIM_BN + "\n"
    write(USERSIM, u)
    # (3) orchestrator greeting
    o = read(ORCH)
    if on:
        o = o.replace(ORCH_EN, ORCH_BN)
    else:
        o = o.replace(ORCH_BN, ORCH_EN)
    write(ORCH, o)
    # report
    print("LEVERS", "ON (Bangla)" if on else "OFF (English)")
    print("  agent directive:", "BN_LANG" in read(AGENT))
    print("  usersim directive:", "BN_LANG" in read(USERSIM))
    print("  greeting bangla:", ORCH_BN in read(ORCH))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    if mode == "on":
        apply(True)
    elif mode == "off":
        apply(False)
    else:
        print("agent:", "BN_LANG" in read(AGENT),
              "| usersim:", "BN_LANG" in read(USERSIM),
              "| greeting_bn:", ORCH_BN in read(ORCH))
