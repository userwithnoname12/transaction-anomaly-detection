# Compares the machine-learning opinion with the rule-based score.
# It does NOT touch the database: it uses the 60 normal demo transactions.
from demo_data import DEMO_TRANSACTIONS
from models.anomaly_detector import analyze_transaction
from models.ml_detector import ml_second_opinion

# The first 60 demo rows are the normal spending. Turn them into dictionaries.
history = []
for row in DEMO_TRANSACTIONS[:60]:
    date, time, amount, category, payment_method, location = row
    history.append({
        "amount": amount, "date": date, "time": time, "category": category,
        "payment_method": payment_method, "location": location,
    })

test_cases = [
    ("1. Normal food purchase",
     {"amount": 300, "date": "2026-10-01", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("2. Normal shopping purchase",
     {"amount": 1200, "date": "2026-10-01", "time": "16:30", "category": "Shopping", "payment_method": "Card", "location": "Mumbai"}),

    ("3. Very high amount (Rs 18,000 shopping)",
     {"amount": 18000, "date": "2026-10-02", "time": "17:00", "category": "Shopping", "payment_method": "Card", "location": "Mumbai"}),

    ("4. Rare category (Bills, never used)",
     {"amount": 500, "date": "2026-10-03", "time": "14:00", "category": "Bills", "payment_method": "UPI", "location": "Mumbai"}),

    ("5. Unusual time (3 AM)",
     {"amount": 300, "date": "2026-10-04", "time": "03:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("6. Unusual location (Delhi)",
     {"amount": 400, "date": "2026-10-05", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Delhi"}),

    ("7. Everything unusual at once",
     {"amount": 18000, "date": "2026-10-05", "time": "03:00", "category": "Shopping", "payment_method": "Card", "location": "Delhi"}),
]

for title, new_transaction in test_cases:
    ml = ml_second_opinion(new_transaction, history)
    rules = analyze_transaction(new_transaction, history)

    print(title)
    print(f"   ML second opinion : {ml['ml_score']}/100 ({ml['verdict']})   raw score {ml['raw_score']}")
    print(f"   Rule-based score  : {rules['anomaly_score']}/100 ({rules['status']})")
    print()

# What happens with too little history?
print("8. Only 10 past transactions:")
print("  ", ml_second_opinion(test_cases[0][1], history[:10]))