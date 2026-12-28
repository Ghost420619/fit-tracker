"""Bangla / English text. tr() returns the input unchanged when there is no translation."""
import re

import data as db

LANG = db.peek("lang", "en")

_PAIRS = """
Today|আজ
History|ইতিহাস
Foods|খাবার
Workouts|ব্যায়াম
BMI|বিএমআই
More|আরও
Cancel|বাতিল
Save|সংরক্ষণ
Add|যোগ করুন
Close|বন্ধ করুন
OK|ঠিক আছে
Delete|মুছুন
Import|ইম্পোর্ট
Edit|সম্পাদনা
Keep it|রেখে দিন
Edit day|দিন সম্পাদনা
Save ticks|টিক সংরক্ষণ
Time to work out.|ব্যায়ামের সময় হয়েছে।
Time to eat and log your food.|খাওয়ার ও খাবার লিখে রাখার সময় হয়েছে।
Good morning.|সুপ্রভাত।
Good afternoon.|শুভ অপরাহ্ন।
Good evening.|শুভ সন্ধ্যা।
Small wins add up. Let's make today count.|ছোট সাফল্য জমে বড় হয়। আজকের দিনটি কাজে লাগান।
Small wins, every day.|প্রতিদিন ছোট সাফল্য।
A fresh start today|আজ নতুন শুরু
Local only|শুধু এই ডিভাইসে
YOUR SPACE|আপনার জায়গা
LAST 7 DAYS|গত ৭ দিন
food|খাবার
training|ব্যায়াম
Water|পানি
Calories|ক্যালোরি
TODAY'S FUEL|আজকের খাবার
Tick what you ate|যা খেয়েছেন টিক দিন
Tick a food to update your day.|খাবারে টিক দিলে হিসাব বদলাবে।
All|সব
None|কিছু না
Add one-off food|বাড়তি খাবার যোগ করুন
Save foods|খাবার সংরক্ষণ
Unsaved changes|সংরক্ষণ করা হয়নি
TRAINING|ব্যায়াম
Move today|আজ শরীরচর্চা
Rest|বিশ্রাম
Save workout|ব্যায়াম সংরক্ষণ
Foods saved to today|আজকের খাবার সংরক্ষিত
Workout saved to today|আজকের ব্যায়াম সংরক্ষিত
LOOK BACK|ফিরে দেখা
Tap a day to see what you ate and did.|কোনো দিনে চাপ দিয়ে খাবার ও ব্যায়াম দেখুন।
Weekly summary|সাপ্তাহিক সারাংশ
Workout days|ব্যায়ামের দিন
Full food days|পূর্ণ খাবারের দিন
Days logged|লেখা দিন
HOW TO READ IT|কীভাবে পড়বেন
YOUR PLAN|আপনার পরিকল্পনা
Add food|খাবার যোগ করুন
Edit food|খাবার সম্পাদনা
Food name|খাবারের নাম
Protein (g)|প্রোটিন (গ্রাম)
Your foods|আপনার খাবার
Save changes|পরিবর্তন সংরক্ষণ
YOUR SPLIT|আপনার রুটিন
Four days, built around you.|আপনার জন্য চার দিনের রুটিন।
Add workout|ব্যায়াম যোগ করুন
Sets|সেট
Reps|রেপ
Weight|ওজন
Notes (optional)|নোট (ঐচ্ছিক)
Move up|উপরে নিন
Move down|নিচে নিন
Progress|অগ্রগতি
HOW YOU'RE DOING|কেমন চলছে
YOUR BMI|আপনার বিএমআই
Today's check-in|আজকের ওজন
Save weigh-in|ওজন সংরক্ষণ
Height (cm)|উচ্চতা (সেমি)
Weight (kg)|ওজন (কেজি)
Underweight|কম ওজন
Normal|স্বাভাবিক
Overweight|বেশি ওজন
Obese|স্থূল
SETTINGS|সেটিংস
Backups and privacy, kept simple.|ব্যাকআপ ও গোপনীয়তা, সহজভাবে।
Reminders and display|রিমাইন্ডার ও প্রদর্শন
Reminders only appear while the app is open.|অ্যাপ খোলা থাকলেই কেবল রিমাইন্ডার আসবে।
Workout reminder (HH:MM)|ব্যায়ামের রিমাইন্ডার (HH:MM)
Meal reminder (HH:MM)|খাবারের রিমাইন্ডার (HH:MM)
Light theme|হালকা থিম
Save settings|সেটিংস সংরক্ষণ
Saved. Close and reopen the app to apply theme or language.|সংরক্ষিত। থিম বা ভাষা বদলাতে অ্যাপটি বন্ধ করে আবার খুলুন।
Daily goals|দৈনিক লক্ষ্য
Calorie goal (kcal)|ক্যালোরি লক্ষ্য (kcal)
Protein goal (g)|প্রোটিন লক্ষ্য (গ্রাম)
Save goals|লক্ষ্য সংরক্ষণ
Backup|ব্যাকআপ
Export backup|ব্যাকআপ রপ্তানি
Import backup|ব্যাকআপ ইম্পোর্ট
Reset|রিসেট
Delete all data|সব তথ্য মুছুন
"""
BN = dict(line.split("|", 1) for line in _PAIRS.strip().splitlines())

_PATTERNS = [(re.compile(p), r) for p, r in (
    (r"^Day (\d)\b", r"দিন \1"),
    (r"^(\d+) of (\d+) foods eaten$", r"\2টির মধ্যে \1টি খাবার খাওয়া হয়েছে"),
    (r"^(\d+) of (\d+) done$", r"\2টির মধ্যে \1টি শেষ"),
    (r"^(\d+) of 8 glasses$", r"৮ গ্লাসের মধ্যে \1"),
    (r"^of (\d+) kcal (goal|planned)$", r"লক্ষ্য \1 kcal"),
    (r"^Protein (.+)$", r"প্রোটিন \1"),
    (r"^(\d+)-day streak$", r"টানা \1 দিন"),
    (r"^Workout days: (\d+)$", r"ব্যায়ামের দিন: \1"),
    (r"^Full food days: (\d+)$", r"পূর্ণ খাবারের দিন: \1"),
    (r"^Sets logged: (\d+)$", r"মোট সেট: \1"),
    (r"^Average food: (\d+) kcal, (.+) g protein$", r"গড় খাবার: \1 kcal, \2 গ্রাম প্রোটিন"),
    (r"^Average water: (\d+) glasses$", r"গড় পানি: \1 গ্লাস"),
    (r"^(\d+) (?:foods|items|moves|entries)$", r"\1টি"),
)]


def tr(text):
    if LANG != "bn" or not isinstance(text, str):
        return text
    if text in BN:
        return BN[text]
    for pattern, repl in _PATTERNS:
        text, n = pattern.subn(repl, text)
        if n:
            break
    return text
