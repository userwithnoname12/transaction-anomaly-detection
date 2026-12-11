from database import add_transaction as save_transaction, delete_all_transactions
from analysis_service import analyze_and_save

# The first 20 transactions are the user's "starting history":
# they are saved without analysis. Everything after them is analyzed.
BASELINE_COUNT = 20

# Each row is: (date, time, amount, category, payment method, location)
DEMO_TRANSACTIONS = [
    # ----- 1 to 10 Sept: the starting history -----
    ("2026-09-01", "08:40", 120,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-01", "19:15", 180,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-02", "13:10", 260,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-03", "09:05", 140,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-03", "14:30", 650,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-03", "20:10", 480,  "Food",          "Card", "Mumbai"),
    ("2026-09-04", "12:45", 320,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-04", "18:30", 450,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-05", "10:15", 520,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-05", "16:20", 1200, "Shopping",      "Card", "Mumbai"),
    ("2026-09-06", "19:00", 380,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-07", "08:55", 160,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-07", "13:40", 240,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-08", "15:10", 900,  "Shopping",      "Card", "Mumbai"),
    ("2026-09-08", "17:30", 220,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-08", "21:00", 600,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-09", "11:30", 480,  "Groceries",     "Cash", "Mumbai"),
    ("2026-09-09", "18:45", 410,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-10", "14:00", 700,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-10", "20:30", 1500, "Shopping",      "Card", "Mumbai"),

    # ----- 11 to 20 Sept: normal spending -----
    ("2026-09-11", "08:50", 260,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-11", "19:25", 140,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-12", "13:20", 480,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-13", "09:15", 160,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-13", "14:40", 520,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-13", "20:20", 320,  "Food",          "Card", "Mumbai"),
    ("2026-09-14", "12:55", 240,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-14", "18:40", 380,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-15", "10:25", 480,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-15", "16:30", 900,  "Shopping",      "Card", "Mumbai"),
    ("2026-09-16", "19:10", 600,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-17", "09:05", 220,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-17", "13:50", 410,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-18", "15:20", 1500, "Shopping",      "Card", "Mumbai"),
    ("2026-09-18", "17:40", 180,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-18", "21:10", 450,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-19", "11:40", 700,  "Groceries",     "Cash", "Mumbai"),
    ("2026-09-19", "18:55", 120,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-20", "14:10", 650,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-20", "20:40", 1200, "Shopping",      "Card", "Mumbai"),

    # ----- 21 to 30 Sept: normal spending -----
    ("2026-09-21", "09:00", 480,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-21", "19:35", 160,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-22", "13:30", 320,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-23", "09:25", 220,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-23", "14:50", 480,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-23", "20:30", 240,  "Food",          "Card", "Mumbai"),
    ("2026-09-24", "13:05", 410,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-24", "18:50", 600,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-25", "10:35", 700,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-25", "16:40", 1500, "Shopping",      "Card", "Mumbai"),
    ("2026-09-26", "19:20", 450,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-27", "09:15", 180,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-27", "14:00", 120,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-28", "15:30", 1200, "Shopping",      "Card", "Mumbai"),
    ("2026-09-28", "17:50", 140,  "Transport",     "UPI",  "Mumbai"),
    ("2026-09-28", "21:20", 380,  "Entertainment", "Card", "Mumbai"),
    ("2026-09-29", "11:50", 650,  "Groceries",     "Cash", "Mumbai"),
    ("2026-09-29", "19:05", 260,  "Food",          "UPI",  "Mumbai"),
    ("2026-09-30", "14:20", 520,  "Groceries",     "UPI",  "Mumbai"),
    ("2026-09-30", "20:50", 900,  "Shopping",      "Card", "Mumbai"),

    # ----- The 5 deliberately unusual transactions -----
    ("2026-09-16", "03:12", 18500, "Shopping",      "Card", "Delhi"),    # high amount + new city + 3 AM
    ("2026-09-22", "15:00", 800,   "Health",        "UPI",  "Mumbai"),   # category never used before
    ("2026-09-24", "14:00", 6500,  "Food",          "UPI",  "Mumbai"),   # amount far above usual food spending
    ("2026-09-27", "22:30", 9800,  "Travel",        "Card", "Goa"),      # high amount + new category + new city
    ("2026-09-29", "04:15", 150,   "Transport",     "UPI",  "Mumbai"),   # small amount, but at 4 AM
]


def load_demo_data():
    """Replace everything in the database with the demo transactions."""
    delete_all_transactions()

    # sorted() puts the rows in date and time order, oldest first,
    # so each transaction is analyzed using only what came before it.
    all_rows = sorted(DEMO_TRANSACTIONS)

    # enumerate gives us a counter (index) together with each row
    for index, row in enumerate(all_rows):
        # Unpack the 6 values of the row into 6 separate variables
        date, time, amount, category, payment_method, location = row

        if index < BASELINE_COUNT:
            # Starting history: save it without analysis
            save_transaction(amount, date, time, category, payment_method, location)
        else:
            # Everything else is analyzed by our Python detector
            analyze_and_save(amount, date, time, category, payment_method, location)

    return len(all_rows)