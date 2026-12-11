# Tests the written explanations using made-up history.
# It does NOT use the database.
from models.anomaly_detector import analyze_transaction
from models.explainer import explain_result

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
    ("CASE A: Rs 18,000 shopping in Delhi",
     {"amount": 18000, "date": "2026-09-09", "time": "17:00", "category": "Shopping", "payment_method": "Card", "location": "Delhi"}),

    ("CASE B: Normal food purchase",
     {"amount": 400, "date": "2026-09-09", "time": "13:00", "category": "Food", "payment_method": "UPI", "location": "Mumbai"}),

    ("CASE C: Rs 600 in a category never used before (Health)",
     {"amount": 600, "date": "2026-09-09", "time": "14:00", "category": "Health", "payment_method": "UPI", "location": "Mumbai"}),
]

for title, new_transaction in test_cases:
    # Step 1: analyze (Steps 8 and 9)
    result = analyze_transaction(new_transaction, history)
    # Step 2: turn the numbers into sentences (this step)
    explanation = explain_result(result)

    print(title)
    print(f"ANOMALY SCORE: {result['anomaly_score']}/100  ->  {result['status']}")
    print()
    print("Summary:", explanation["summary"])
    print()
    print("Factor breakdown:")
    for row in explanation["factor_rows"]:
        print(f"  {row['name']} anomaly: {row['level']} ({row['score']})")
        print(f"      {row['message']}")
    print()
    print("Reasons:")
    if explanation["reasons"]:
        for reason in explanation["reasons"]:
            print(" -", reason)
    else:
        print(" - None. This looks like normal behavior.")
    print("=" * 70)
    print()