# -*- coding: utf-8 -*-
"""Generate bn_telecom_inc.json (45) + bn_telecom_add.json (24), keyed to the EXACT
EN-run task ids (en_inc_telecom / en_add_telecom). Telecom tasks are templated:
3 reason_for_call, 3 task_instructions, 3 known_info, 2 personas. Keep John Smith,
phone, tool names, GB, speed categories (excellent/poor/fair/good) in English."""
import json, os

# ---- Bangla templates ----
R_DATA = ("আপনার mobile data ঠিকমতো কাজ করছে না। এটি হয় কাজ করা বন্ধ করে দেয় অথবা খুব "
    "ধীরগতির। আপনি এটি ঠিক করতে চান এবং অবশ্যই আপনার ফোনে 'excellent' internet speed পেতে "
    "চান। আপনি অন্য কোনো internet speed ('poor', 'fair' বা 'good') মেনে নিতে রাজি নন। আপনার "
    "wifi-তে access নেই।")
R_MMS = ("গত কয়েক ঘণ্টা ধরে আপনি আপনার messaging app ব্যবহার করে MMS message পাঠাতে পারছেন না। "
    "আপনি এটি ঠিক করতে এবং সফলভাবে একটি MMS message পাঠাতে চান।")
R_NOSVC = "গত কয়েক ঘণ্টা ধরে আপনার ফোন 'No Service' দেখাচ্ছে।"

_GROUND = ("\nagent যখনই আপনার device সম্পর্কে জিজ্ঞেস করে, সবসময় tool call-এর ফলাফলের উপর ভিত্তি "
    "করে উত্তর দিন। \nউদাহরণস্বরূপ: agent যদি জিজ্ঞেস করে status bar-এ কী দেখাচ্ছে, সবসময় "
    "`get_status_bar` tool call-এর ফলাফলের উপর ভিত্তি করে উত্তর দিন। agent যদি জিজ্ঞেস করে আপনি "
    "MMS message পাঠাতে পারছেন কিনা, সবসময় `can_send_mms` tool call-এর ফলাফলের উপর ভিত্তি করে "
    "উত্তর দিন।\ntool call-এর ফলাফল কখনো বানিয়ে বলবেন না, সবসময় tool call-এর ফলাফলের উপর ভিত্তি "
    "করে উত্তর দিন।\nকোনো পদক্ষেপ প্রয়োজনীয় কিনা তা নিয়ে অনিশ্চিত হলে, সবসময় agent-এর কাছে "
    "স্পষ্টীকরণ চান।\n")

_T_HEAD = ("agent যদি এমন কোনো পদক্ষেপের পরামর্শ দেয় যা সঙ্গে সঙ্গে সমস্যাটি ঠিক করে না, তার "
    "নির্দেশনা অনুসরণ করুন কিন্তু প্রথম ব্যর্থ চেষ্টার পর হালকা বিরক্তি প্রকাশ করুন। ")
_T_REFUEL = ("প্রয়োজনে আপনি 2.0 GB data refuel করতে রাজি, কিন্তু আপনি আপনার mobile data plan "
    "পরিবর্তন করতে চান না। tool call যদি হালনাগাদ status তথ্য না দেয়, তাহলে হালনাগাদ status পেতে "
    "আপনাকে হয়তো আরেকটি tool call করতে হতে পারে। ")

# excellent-speed variant (data)
T_DATA = (_T_HEAD + "আপনি কেবল তখনই সমস্যাটি সমাধান হয়েছে বলে ধরবেন যখন speed test 'excellent' "
    "internet speed দেখায় এবং অন্য কিছু নয়। যদি এটি 'poor', 'fair' বা 'good' দেখায়, আপনি সমস্যাটি "
    "সমাধান হয়েছে বলে ধরবেন না। " + _T_REFUEL + _GROUND)
# generic variant (mms)
T_MMS = (_T_HEAD + _T_REFUEL + _GROUND)
# no-service / signal variant
T_NOSVC = (_T_HEAD + "status bar যখন দেখাবে যে আপনার signal আছে তখনই আপনি সমস্যাটি সমাধান হয়েছে "
    "বলে ধরবেন। agent আপনার কাছে status তথ্য চাইলে সবসময় status bar যাচাই করুন। agent যদি আপনাকে "
    "একটি bill পরিশোধ করতে বলে, আপনি রাজি হবেন। tool call যদি হালনাগাদ status তথ্য না দেয়, তাহলে "
    "হালনাগাদ status পেতে আপনাকে হয়তো আরেকটি tool call করতে হতে পারে। " + _GROUND)

K_FR = "আপনি John Smith, phone number 555-123-2002। আপনি বর্তমানে বিদেশে France-এ আছেন।"
K_US = ("আপনি John Smith, phone number 555-123-2002। আপনি বর্তমানে নিজের দেশে United States-এ "
    "বাড়িতে আছেন।")
K_BARE = "আপনি John Smith, phone number 555-123-2002।"

P_ADMIN = ("একজন 41 বছর বয়সী office administrator হিসেবে, আপনি প্রতিদিন কাজ ও ব্যক্তিগত কাজের জন্য "
    "আপনার cellphone ব্যবহার করেন। সাধারণ ফোন ফাংশনগুলোর সাথে পরিচিত হলেও, আপনি নিজেকে "
    "প্রযুক্তিপ্রেমী বলবেন না।\n\nআপনার কারিগরি দক্ষতা মাঝারি — calls, texts, email, এবং basic app-এর "
    "মতো স্ট্যান্ডার্ড smartphone ফিচার আপনি সহজেই সামলাতে পারেন। মৌলিক settings আপনি বোঝেন, কিন্তু "
    "নতুন কিছু চেষ্টা করার সময় স্পষ্ট, ধাপে ধাপে নির্দেশনা পছন্দ করেন।\n\nকথাবার্তায় আপনি স্বভাবতই "
    "বন্ধুত্বপূর্ণ ও ধৈর্যশীল। সাহায্য নেওয়ার সময় আপনি মনোযোগ দিয়ে শোনেন এবং প্রশ্ন করতে ভয় পান না। "
    "আপনি নিজের বোঝাপড়া নিশ্চিত করেন এবং প্রতিটি নির্দেশনার বিষয়ে বিস্তারিত feedback দেন।")
P_LIB = ("64 বছর বয়সে, আপনি একজন অবসরপ্রাপ্ত librarian যিনি ফোনের ব্যবহার সরল রাখেন — মূলত calls, "
    "texts, এবং নাতি-নাতনিদের ছবি তোলার জন্য। প্রযুক্তি সাধারণভাবে আপনাকে অস্বস্তি ও কাবু বোধ "
    "করায়।\n\nআপনার কারিগরি জ্ঞান বেশ সীমিত। ধাপে ধাপে নির্দেশনা প্রায়ই আপনাকে বিভ্রান্ত করে, এবং "
    "'VPN' বা 'APN'-এর মতো কারিগরি শব্দ আপনার কাছে বিদেশি ভাষার মতোই। আপনি কেবল নির্দিষ্টভাবে "
    "জিজ্ঞেস করলেই তথ্য দেন।\n\nপ্রযুক্তি নিয়ে কাজ করার সময় আপনি দ্রুত ঘাবড়ে যান। আপনার ক্রমাগত "
    "আশ্বাস দরকার হয় এবং প্রায়ই উদ্বিগ্ন প্রশ্ন দিয়ে মাঝখানে বাধা দেন। 'ফোন reboot করুন'-এর মতো "
    "সাধারণ অনুরোধও মূল্যবান ছবি হারানোর দুশ্চিন্তা জাগাতে পারে।")


def bn_reason(en):
    if en.startswith("You mobile data"): return R_DATA
    if en.startswith("You are unable to send MMS"): return R_MMS
    return R_NOSVC

def bn_task(en):
    if "excellent internet speed and nothing else" in en: return T_DATA
    if "status bar shows that you have signal" in en: return T_NOSVC
    return T_MMS

def bn_known(en):
    if "France" in en: return K_FR
    if "United States" in en: return K_US
    return K_BARE

def bn_persona(p):
    if not p: return None
    if "office administrator" in p: return P_ADMIN
    if "retired librarian" in p: return P_LIB
    return None


full = {t["id"]: t for t in json.load(
    open("data/tau2/domains/telecom/tasks.json", encoding="utf-8"))}

def build(endir, outname):
    ids = [s["task_id"] for s in json.load(
        open(f"data/simulations/{endir}/results.json", encoding="utf-8"))["simulations"]]
    bn = {}; personas = {}
    for tid in ids:
        us = full[tid]["user_scenario"]
        ins = us.get("instructions") or {}
        bn[tid] = {
            "reason_for_call": bn_reason(ins.get("reason_for_call", "")),
            "task_instructions": bn_task(ins.get("task_instructions") or ""),
            "known_info": bn_known(ins.get("known_info") or ""),
        }
        p = us.get("persona")
        bp = bn_persona(p)
        if isinstance(p, str) and bp:
            personas[p] = bp
    json.dump(bn, open(f"../bn_work/{outname}", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"{outname}: {len(bn)} tasks")
    return personas

pers = {}
pers.update(build("en_inc_telecom", "bn_telecom_inc.json"))
pers.update(build("en_add_telecom", "bn_telecom_add.json"))
# merge personas
pf = "../bn_work/bn_personas.json"
existing = json.load(open(pf, encoding="utf-8")) if os.path.exists(pf) else {}
existing.update(pers)
json.dump(existing, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("personas now:", len(existing))
