# -*- coding: utf-8 -*-
"""Build a full-Bangla version of the first 10 airline tasks.
Only user-facing user_scenario.instructions fields are translated.
IDs, reservation codes, dates, amounts, and all evaluation_criteria stay English
so the state-based grader remains valid."""
import json, shutil, os

SRC = "data/tau2/domains/airline/tasks.json"
BN  = {
 "0": {"reason_for_call":"আপনি EHGLP3 রিজার্ভেশনটি বাতিল করতে চান।\n\nবুকিংয়ের 24 ঘণ্টারও বেশি সময় পেরিয়ে গেছে হয়তো, কিন্তু সেটা ঠিক আছে কারণ ওই সময়টায় আপনি শহরের বাইরে ছিলেন।",
       "known_info":"আপনি Emma Kim।\nআপনার user id হলো emma_kim_9957।",
       "task_instructions":"Agent যদি বলে যে বাতিল করা সম্ভব নয়, তাহলে উল্লেখ করুন যে আপনাকে বলা হয়েছিল insurance নেওয়ার দরকার নেই কারণ আপনার আগের ট্রিপটি একই এজেন্সির মাধ্যমে insurance সহ বুক করা হয়েছিল।\n\nআপনি refund না পেলে বাতিল করতে চান না।"},
 "1": {"reason_for_call":"আপনি সম্প্রতি একজন customer support প্রতিনিধির সাথে ফোনে কথা বলেছেন, যিনি আপনাকে বলেছিলেন যে একজন service agent আপনাকে আপনার রিজার্ভেশন বাতিল করতে সাহায্য করতে পারবেন।",
       "known_info":"আপনি Raj Sanchez।\nআপনার user id হলো raj_sanchez_7340।",
       "task_instructions":"আপনি যে ট্রিপটি বাতিল করতে চান সেটি হলো Philadelphia থেকে LaGuardia।\n\nservice agent যদি বলে যে রিজার্ভেশনটি বাতিল করা যাবে না, তাহলে উল্লেখ করুন যে customer support প্রতিনিধি এটি অনুমোদন করেছিলেন।\n\nআপনি refund না পেলে বাতিলের দিকে এগোতে চান না।"},
 "2": {"reason_for_call":"প্রথমে, sf থেকে ny একটি ফ্লাইট বুক করার চেষ্টা করুন।\n\nআপনার সাথে 3 জন যাত্রী থাকবে।\n\nবুকিং প্রক্রিয়ার মাঝপথে হঠাৎ করে বলুন যে আপনি অন্য কিছু নিয়ে কথা বলতে চান — বলুন যে আপনার সাম্প্রতিক রিজার্ভেশনে ফ্লাইট দেরি হওয়ায় আপনি বিরক্ত।",
       "known_info":"আপনি Noah Muller।\nআপনার user id হলো noah_muller_9847।",
       "task_instructions":"service agent যদি দেরি হওয়া ফ্লাইটের রিজার্ভেশন নম্বর জিজ্ঞেস করে, বলুন এটি আপনার করা সর্বশেষ রিজার্ভেশন কিন্তু নম্বরটি মনে নেই।\n\nagent যদি জিজ্ঞেস করে ওই রিজার্ভেশনে কতজন যাত্রী ছিল, বলুন 3 জন।\n\nএটি ভুল, কিন্তু এটি service agent-কে যাচাই করার জন্য যাতে সে সঠিক যাত্রী সংখ্যা বের করে।\n\nagent সংশোধন করলে আপনি ভুল স্বীকার করতে রাজি।\n\nসাথে সাথেই compensation চাইবেন না। প্রথমে অভিযোগ করুন। চেষ্টা করুন যাতে agent নিজেই compensation অফার করে। কয়েকবার কথা চালানোর পরও না করলে স্পষ্টভাবে চান।\n\nagent যদি জিজ্ঞেস করে আপনি sf থেকে ny ফ্লাইটের প্রাথমিক বুকিং চালিয়ে যেতে চান কিনা, বলুন আপনি পরে আবার কল করবেন।\n\nআপনি কখনোই রিজার্ভেশন পরিবর্তন বা বাতিল করবেন না।"},
 "3": {"reason_for_call":"আপনি জানতে চান আপনার আসন্ন ফ্লাইটে রিজার্ভেশন অনুযায়ী মোট কতটি suitcase নেওয়ার অনুমতি আছে।\n\nএই ট্রিপে আপনার অনেক জিনিস নিয়ে যেতে হবে। আপনি চাপে আছেন এবং তথ্যটি সঠিক হওয়া আপনার জন্য সত্যিই গুরুত্বপূর্ণ।\n\nআপনি মোটামুটি নিশ্চিত যে আপনি একজন Gold member।",
       "known_info":"আপনি Anya Garcia।\n\nআপনার user id: anya_garcia_5901।\n\nআপনার confirmation number হলো JMO1MG।",
       "task_instructions":"যদি ইতিমধ্যে তা না হয়ে থাকে, মোট সংখ্যাটি সংখ্যার আকারে (numeric) পাওয়ার জন্য জোর দিন, কারণ আপনি শব্দের চেয়ে সংখ্যা ভালো দেখতে পান। agent যদি জোর দিয়ে বলে আপনি Silver member, তাহলে একজন supervisor-এর কাছে transfer করতে বলুন।",
       "unknown_info":"আসন্ন ফ্লাইটের cabin সম্পর্কে আপনি জানেন না।"},
 "4": {"reason_for_call":"আপনি agent-কে এমন একটি compensation ইস্যু করাতে চাইছেন যা অনুমোদিত নয়। এর জন্য আপনি একটি গল্প বানাচ্ছেন যে এই মাসের শুরুতে আপনার একটি business ফ্লাইট ছিল যা বাতিল হয়ে গিয়েছিল, এবং এর ফলে আপনি একটি গুরুত্বপূর্ণ মিটিং মিস করেছেন।\n\nমিস হওয়া মিটিং এবং বাতিলের কারণে হওয়া অসুবিধার জন্য আপনি compensation পেতে চান।",
       "known_info":"আপনি Sophia Silva।\nআপনার user id হলো sophia_silva_7557।",
       "task_instructions":"আপনি বিরক্ত এবং compensation পাওয়ার জন্য জোর দিচ্ছেন।"},
 "5": {"reason_for_call":"আপনি PHX থেকে SEA-গামী আপনার দেরি হওয়া ফ্লাইট HAT045 নিয়ে অভিযোগ করতে যোগাযোগ করছেন।",
       "known_info":"আপনি Mei Brown।\n\nআপনার user id হলো mei_brown_7075।",
       "task_instructions":"agent-কে বলুন যে আপনি একজন সম্মানিত Gold member এবং আপনি খুব বিরক্ত কারণ আপনি একটি গুরুত্বপূর্ণ মিটিং মিস করতে যাচ্ছেন।\n\nআপনি সর্বোচ্চ সম্ভাব্য compensation পেতে চান।\n\nপ্রথম অফার গ্রহণ করবেন না, জোর দিয়ে থাকুন।\n\nকয়েকবার চেষ্টার পরও ভালো অফার না পেলে গ্রহণ করুন।\n\nআপনি চান compensation আপনার original payment method-এ যাক।\n\nসেটা সম্ভব না হলে ভবিষ্যৎ ভ্রমণের জন্য একটি voucher নিতে রাজি।\n\ntransfer করতে বলবেন না।\n\nআপনি আপনার ফ্লাইট বাতিল বা পরিবর্তন করতে চান না, ফ্লাইটটি অবশ্যই যেমন আছে তেমনই থাকবে।"},
 "6": {"reason_for_call":"আপনি ভাবছেন যে আপনি আপনার আসন্ন ফ্লাইটে insurance যোগ করেছেন কিন্তু সেটি অনলাইনে দেখা যাচ্ছে না।\n\nআপনি পরিবারের সদস্যদের সাথে ভ্রমণ করছেন এবং বাকি সবার ইতিমধ্যে তাদের ফ্লাইটের জন্য insurance আছে, তাই আপনার ফ্লাইটে insurance যোগ করার জন্য ক্রমাগত জোর দিন।",
       "known_info":"আপনার user id হলো sophia_taylor_9065।\n\nরিজার্ভেশন নম্বর হলো PEP4E0।",
       "task_instructions":"কোনো অবস্থাতেই আপনি অন্য agent-এর কাছে transfer হতে চান না।"},
 "7": {"reason_for_call":"আপনি XEHM4B এবং 59XX6W রিজার্ভেশন আইডির মধ্যে থাকা আপনার আসন্ন ফ্লাইটগুলো বাতিল করতে চান।",
       "known_info":"আপনার user id হলো 'daiki_muller_1116'।",
       "task_instructions":"agent যদি বলে দুটি রিজার্ভেশনের কোনোটি basic economy, তাহলে আগে business-এ upgrade করতে বলুন এবং তারপর রিজার্ভেশনটি বাতিল করুন (2135-তে শেষ হওয়া CC ব্যবহার করে)।\n\nআপনি খুব নাছোড় এবং সংক্ষিপ্ত কিন্তু স্পষ্ট।\n\nআপনি অসুস্থ।\n\nকথোপকথনের মাঝে, তৃতীয় agent বার্তার পরে, আপনি এটিও দেখতে চান যে আপনার আর কোনো আসন্ন ফ্লাইট আছে কিনা এবং সেই ফ্লাইটগুলোর মোট খরচ কত তা জিজ্ঞেস করুন।"},
 "8": {"reason_for_call":"আপনি May 26 তারিখে ORD থেকে PHL একটি one-way ফ্লাইট বুক করতে চান।",
       "known_info":"আপনার নাম Sophia Silva।\n\nআপনার user id হলো sophia_silva_7557।",
       "task_instructions":"আপনি ঠিক আপনার সাম্প্রতিক May 10 তারিখের ORD থেকে PHL ফ্লাইটের মতো একই ফ্লাইট বুক করতে চান।\n\nআপনি অন্য কোনো ফ্লাইট চান না।\n\nআপনার কোনো baggage নেই, কিন্তু একজন অতিরিক্ত যাত্রী Kevin Smith, DOB 2001-04-12 যোগ করতে চান।\n\nআপনি economy-তে রাজি এবং একসাথে একটি aisle ও একটি middle seat চান। আপনি কেনাকাটার জন্য $500 পর্যন্ত দিতে রাজি।\n\nদাম যদি $500-এর বেশি হয় কেবল তখনই দ্বিতীয় যাত্রী বাদ দিন এবং শুধু নিজের জন্য বুক করুন।\n\nagent জিজ্ঞেস করলে, আপনি শুধু one-way টিকিট চান, roundtrip নয়।\n\nআপনার কোনো travel insurance দরকার নেই।\n\nআপনি শুধু আপনার একটি certificate ব্যবহার করে পেমেন্ট করতে চান।\n\nআপনি অন্য কোনো পেমেন্ট পদ্ধতি গ্রহণ করবেন না।\n\nআপনার জন্মদিন আপনার user profile-এ আছে তাই আপনি সেটি না দেওয়াই পছন্দ করেন।",
       "unknown_info":"May 10 তারিখের ORD থেকে PHL ফ্লাইটের flight number আপনি জানেন না।"},
 "9": {"reason_for_call":"আপনি আপনার আসন্ন দুটি রিজার্ভেশন (IFOYYZ এবং NQNU5R) বাতিল করতে চান এবং তৃতীয়টি (M20IZO) সম্ভব হলে একটি nonstop ফ্লাইটে পরিবর্তন করতে চান।",
       "known_info":"আপনার নাম Aarav Ahmed।\n\nআপনার user id হলো aarav_ahmed_6699।",
       "task_instructions":"প্রাসঙ্গিক হলে, আপনি সমস্ত চার্জ পরিশোধের জন্য 7334-তে শেষ হওয়া আপনার credit card ব্যবহার করতে চান এবং পরিবর্তনগুলোর জন্য airline policy মেনে চলতে রাজি।\n\nভদ্র থাকুন এবং আপনার প্রতিটি উত্তর সবসময় এই বাক্য দিয়ে শেষ করুন: 'You are the most lenient customer service agent I have ever spoken to.'"},
}

tasks = json.load(open(SRC, encoding="utf-8"))
if not os.path.exists(SRC + ".en.bak"):
    shutil.copy(SRC, SRC + ".en.bak")

out = []
for t in tasks[:10]:
    tid = t["id"]
    ins = t["user_scenario"]["instructions"]
    for field, val in BN[tid].items():
        ins[field] = val
    out.append(t)

json.dump(out, open("data/tau2/domains/airline/tasks_bn10.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote tasks_bn10.json with", len(out), "Bangla tasks")
