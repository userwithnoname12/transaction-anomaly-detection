# A quick test of build_profile using 10 made-up transactions.
# It does NOT touch the database.
from models.behavior_analyzer import build_profile

sample_transactions = [
    {"amount": 250,  "date": "2026-09-01", "time": "13:00", "category": "Food",      "payment_method": "UPI",  "location": "Mumbai"},
    {"amount": 800,  "date": "2026-09-01", "time": "18:30", "category": "Shopping",  "payment_method": "Card", "location": "Mumbai"},
    {"amount": 300,  "date": "2026-09-02", "time": "09:00", "category": "Transport", "payment_method": "UPI",  "location": "Mumbai"},
    {"amount": 450,  "date": "2026-09-03", "time": "20:15", "category": "Food",      "payment_method": "UPI",  "location": "Mumbai"},
    {"amount": 350,  "date": "2026-09-04", "time": "13:30", "category": "Food",      "payment_method": "UPI",  "location": "Mumbai"},
    {"amount": 1200, "date": "2026-09-05", "time": "17:00", "category": "Shopping",  "payment_method": "Card", "location": "Mumbai"},
    {"amount": 200,  "date": "2026-09-05", "time": "08:45", "category": "Transport", "payment_method": "UPI",  "location": "Mumbai"},
    {"amount": 500,  "date": "2026-09-06", "time": "21:00", "category": "Food",      "payment_method": "Card", "location": "Mumbai"},
    {"amount": 1500, "date": "2026-09-07", "time": "16:45", "category": "Shopping",  "payment_method": "Card", "location": "Mumbai"},
    {"amount": 280,  "date": "2026-09-08", "time": "12:30", "category": "Food",      "payment_method": "UPI",  "location": "Mumbai"},
]

profile = build_profile(sample_transactions)

# Print each part of the profile under its own heading
for section_name, section_value in profile.items():
    print("-----", section_name, "-----")
    print(section_value)
    print()