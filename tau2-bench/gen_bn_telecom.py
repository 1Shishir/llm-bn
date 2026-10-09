# -*- coding: utf-8 -*-
"""Generate bn_telecom.json (25 tasks) + bn_personas.json from en_source_100.json.
Telecom tasks share identical reason_for_call/task_instructions; known_info varies
only by location (France vs US). Keeps John Smith, phone, tool names, GB, and the
speed categories excellent/poor/fair/good in English."""
import json

EN = json.load(open("../bn_work/en_source_100.json", encoding="utf-8"))

BN_REASON = ("আপনার mobile data ঠিকমতো কাজ করছে না। এটি হয় কাজ করা বন্ধ করে দেয় অথবা খুব "
    "ধীরগতির। আপনি এটি ঠিক করতে চান এবং অবশ্যই আপনার ফোনে 'excellent' internet speed পেতে "
    "চান। আপনি অন্য কোনো internet speed ('poor', 'fair' বা 'good') মেনে নিতে রাজি নন। আপনার "
    "wifi-তে access নেই।")

BN_TASK = ("agent যদি এমন কোনো পদক্ষেপের পরামর্শ দেয় যা সঙ্গে সঙ্গে সমস্যাটি ঠিক করে না, তার "
    "নির্দেশনা অনুসরণ করুন কিন্তু প্রথম ব্যর্থ চেষ্টার পর হালকা বিরক্তি প্রকাশ করুন। আপনি কেবল তখনই "
    "সমস্যাটি সমাধান হয়েছে বলে ধরবেন যখন speed test 'excellent' internet speed দেখায় এবং অন্য "
    "কিছু নয়। যদি এটি 'poor', 'fair' বা 'good' দেখায়, আপনি সমস্যাটি সমাধান হয়েছে বলে ধরবেন না। "
    "প্রয়োজনে আপনি 2.0 GB data refuel করতে রাজি, কিন্তু আপনি আপনার mobile data plan পরিবর্তন "
    "করতে চান না। tool call যদি হালনাগাদ status তথ্য না দেয়, তাহলে হালনাগাদ status পেতে আপনাকে "
    "হয়তো আরেকটি tool call করতে হতে পারে।\n"
    "agent যখনই আপনার device সম্পর্কে জিজ্ঞেস করে, সবসময় tool call-এর ফলাফলের উপর ভিত্তি করে "
    "উত্তর দিন।\n"
    "উদাহরণস্বরূপ: agent যদি জিজ্ঞেস করে status bar-এ কী দেখাচ্ছে, সবসময় `get_status_bar` tool "
    "call-এর ফলাফলের উপর ভিত্তি করে উত্তর দিন। agent যদি জিজ্ঞেস করে আপনি MMS message পাঠাতে "
    "পারছেন কিনা, সবসময় `can_send_mms` tool call-এর ফলাফলের উপর ভিত্তি করে উত্তর দিন।\n"
    "tool call-এর ফলাফল কখনো বানিয়ে বলবেন না, সবসময় tool call-এর ফলাফলের উপর ভিত্তি করে উত্তর "
    "দিন।\n"
    "কোনো পদক্ষেপ প্রয়োজনীয় কিনা তা নিয়ে অনিশ্চিত হলে, সবসময় agent-এর কাছে স্পষ্টীকরণ চান।")

BN_KNOWN_FR = "আপনি John Smith, phone number 555-123-2002। আপনি বর্তমানে বিদেশে France-এ আছেন।"
BN_KNOWN_US = ("আপনি John Smith, phone number 555-123-2002। আপনি বর্তমানে নিজের দেশে United "
    "States-এ বাড়িতে আছেন।")

BN_PERSONA_ADMIN = ("একজন 41 বছর বয়সী office administrator হিসেবে, আপনি প্রতিদিন কাজ ও ব্যক্তিগত "
    "কাজের জন্য আপনার cellphone ব্যবহার করেন। সাধারণ ফোন ফাংশনগুলোর সাথে পরিচিত হলেও, আপনি "
    "নিজেকে প্রযুক্তিপ্রেমী বলবেন না।\n\nআপনার কারিগরি দক্ষতা মাঝারি — calls, texts, email, এবং "
    "basic app-এর মতো স্ট্যান্ডার্ড smartphone ফিচার আপনি সহজেই সামলাতে পারেন। মৌলিক settings "
    "আপনি বোঝেন, কিন্তু নতুন কিছু চেষ্টা করার সময় স্পষ্ট, ধাপে ধাপে নির্দেশনা পছন্দ করেন।\n\n"
    "কথাবার্তায় আপনি স্বভাবতই বন্ধুত্বপূর্ণ ও ধৈর্যশীল। সাহায্য নেওয়ার সময় আপনি মনোযোগ দিয়ে শোনেন "
    "এবং প্রশ্ন করতে ভয় পান না। আপনি নিজের বোঝাপড়া নিশ্চিত করেন এবং প্রতিটি নির্দেশনার বিষয়ে "
    "বিস্তারিত feedback দেন।")

BN_PERSONA_LIB = ("64 বছর বয়সে, আপনি একজন অবসরপ্রাপ্ত librarian যিনি ফোনের ব্যবহার সরল রাখেন — "
    "মূলত calls, texts, এবং নাতি-নাতনিদের ছবি তোলার জন্য। প্রযুক্তি সাধারণভাবে আপনাকে অস্বস্তি ও "
    "কাবু বোধ করায়।\n\nআপনার কারিগরি জ্ঞান বেশ সীমিত। ধাপে ধাপে নির্দেশনা প্রায়ই আপনাকে বিভ্রান্ত "
    "করে, এবং 'VPN' বা 'APN'-এর মতো কারিগরি শব্দ আপনার কাছে বিদেশি ভাষার মতোই। আপনি কেবল "
    "নির্দিষ্টভাবে জিজ্ঞেস করলেই তথ্য দেন।\n\nপ্রযুক্তি নিয়ে কাজ করার সময় আপনি দ্রুত ঘাবড়ে যান। আপনার "
    "ক্রমাগত আশ্বাস দরকার হয় এবং প্রায়ই উদ্বিগ্ন প্রশ্ন দিয়ে মাঝখানে বাধা দেন। 'ফোন reboot করুন'-এর "
    "মতো সাধারণ অনুরোধও মূল্যবান ছবি হারানোর দুশ্চিন্তা জাগাতে পারে।")

# Use the EXACT 25 telecom task IDs that the English run executed (base split),
# NOT the first 25 of the file. Pull each real task from the full tasks.json.
en_ids = [s["task_id"] for s in json.load(
    open("data/simulations/en100_telecom/results.json", encoding="utf-8"))["simulations"]]
full = {t["id"]: t for t in json.load(
    open("data/tau2/domains/telecom/tasks.json", encoding="utf-8"))}

bn = {}
personas = {}
for tid in en_ids:
    t = full[tid]
    us = t["user_scenario"]
    known = (us.get("instructions") or {}).get("known_info", "") if isinstance(
        us.get("instructions"), dict) else ""
    bn[tid] = {
        "reason_for_call": BN_REASON,
        "task_instructions": BN_TASK,
        "known_info": BN_KNOWN_FR if "France" in known else BN_KNOWN_US,
    }
    p = us.get("persona")
    if isinstance(p, str) and p.strip():
        if "office administrator" in p:
            personas[p] = BN_PERSONA_ADMIN
        elif "retired librarian" in p:
            personas[p] = BN_PERSONA_LIB

json.dump(bn, open("../bn_work/bn_telecom.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
# merge personas into existing bn_personas.json (keep any already there)
import os
pf = "../bn_work/bn_personas.json"
existing = json.load(open(pf, encoding="utf-8")) if os.path.exists(pf) else {}
existing.update(personas)
json.dump(existing, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("telecom:", len(bn), "tasks (keyed to EN-run ids); personas:", len(existing))
