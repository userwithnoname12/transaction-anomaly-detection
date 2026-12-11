# Tests the final anomaly score using made-up history.
# It does NOT use the database.
from models.anomaly_detector import analyze_transaction

# The same 10 past transactions as before
history = [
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

test_cases = [
    ("1. Normal food purchase",
     {"amount": 400, "date": "2026-09-09", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("2. Very high amount (Rs 18,000 shopping)",
     {"amount": 18000, "date": "2026-09-09", "time": "17:00", "category": "Shopping", "payment_method": "Card", "location": "Mumbai"}),

    ("3. Moderately high amount (Rs 1,000 food)",
     {"amount": 1000, "date": "2026-09-09", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("4. Rare category (Health, never used)",
     {"amount": 600, "date": "2026-09-09", "time": "14:00", "category": "Health", "payment_method": "UPI", "location": "Mumbai"}),

    ("5. Unusual time (3 AM)",
     {"amount": 300, "date": "2026-09-09", "time": "03:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("6. Unusual location (Delhi)",
     {"amount": 400, "date": "2026-09-09", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Delhi"}),

    ("7. Busy day (3rd transaction on 5 Sept)",
     {"amount": 300, "date": "2026-09-05", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("8. Many unusual things at once",
     {"amount": 18000, "date": "2026-09-05", "time": "03:00", "category": "Shopping", "payment_method": "Card", "location": "Delhi"}),

    ("9. Two medium signals together (Rs 1,000 food in Delhi)",
     {"amount": 1000, "date": "2026-09-09", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Delhi"}),
]

for title, new_transaction in test_cases:
    result = analyze_transaction(new_transaction, history)

    print(title)
    print(f"   Score {result['anomaly_score']}/100 -> {result['status']}"
          f" (strongest: {result['strongest_factor']}, extra: {result['extra_points']})")
    print()

# What happens with too little history?
print("10. Only 3 past transactions:")
print("  ", analyze_transaction(test_cases[0][1], history[:3]))