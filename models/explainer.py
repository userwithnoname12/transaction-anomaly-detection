from models.anomaly_detector import COMMON_SHARE_PERCENT

# The order in which the factors are shown
FACTOR_ORDER = ["amount", "frequency", "category", "time", "payment", "location"]

# Words that describe how far from normal the amount is
SEVERITY_WORDS = {"LOW": "slightly", "MEDIUM": "somewhat", "HIGH": "much"}

# How to say each part of the day in a sentence
TIME_PHRASES = {
    "Morning": "in the morning",
    "Afternoon": "in the afternoon",
    "Evening": "in the evening",
    "Night": "at night",
}


# ---------- Small helper functions ----------

def format_money(amount):
    """18000.0 -> '₹18,000'   and   250.5 -> '₹250.50'"""
    if amount == int(amount):
        return f"₹{amount:,.0f}"
    return f"₹{amount:,.2f}"


def format_number(value):
    """1.25 -> '1.25'   and   30.0 -> '30'  (drops useless zeros)"""
    return f"{value:g}"


def familiar_word(share_percent):
    """Common if it is at least 15% of the history, otherwise fairly familiar."""
    if share_percent >= COMMON_SHARE_PERCENT:
        return "common"
    return "fairly familiar"


# ---------- One explanation function per factor ----------
# Each one receives a factor dictionary (score, level, facts)
# and returns ONE sentence (or two) as text.

def explain_amount(factor):
    facts = factor["facts"]
    money = format_money(facts["amount"])
    low = format_money(facts["typical_low"])
    high = format_money(facts["typical_high"])

    # Which spending did we compare with?
    if facts["compared_with"] == "all categories":
        subject = "Transactions"
    else:
        subject = f"{facts['compared_with']} transactions"
    range_sentence = f"{subject} usually range between {low} and {high}."

    if facts["direction"] == "within":
        return f"The amount ({money}) is within the user's normal spending. {range_sentence}"

    word = SEVERITY_WORDS[factor["level"]]        # slightly / somewhat / much
    return (f"The amount ({money}) is {word} {facts['direction']} "
            f"than the user's normal spending. {range_sentence}")


def explain_frequency(factor):
    facts = factor["facts"]
    count = facts["transactions_that_day"]
    average = format_number(facts["usual_per_day"])
    busiest = facts["busiest_day_so_far"]

    if factor["level"] == "LOW":
        return (f"This is transaction number {count} on this date, within the "
                f"user's usual pattern of about {average} per day "
                f"(busiest day so far: {busiest}).")
    return (f"This is transaction number {count} on this date, which is more "
            f"than the user's usual {average} per day and above the busiest "
            f"day so far ({busiest}).")


def explain_category(factor):
    facts = factor["facts"]
    category = facts["category"]
    share = facts["usual_share_percent"]

    if factor["level"] == "LOW":
        return (f"{category} is a {familiar_word(share)} category for the user "
                f"({format_number(share)}% of past transactions).")
    if share == 0:
        return f"The user has never used the {category} category before."
    return (f"{category} is a rare category for the user "
            f"(only {format_number(share)}% of past transactions).")


def explain_time(factor):
    facts = factor["facts"]
    phrase = TIME_PHRASES[facts["time_of_day"]]
    share = facts["usual_share_percent"]

    if factor["level"] == "LOW":
        return (f"Transactions {phrase} are {familiar_word(share)} for the user "
                f"({format_number(share)}% of past transactions).")
    if share == 0:
        return (f"The user has never made a transaction {phrase} "
                f"(this one is at {facts['time']}).")
    return (f"Transactions {phrase} are uncommon for the user "
            f"(only {format_number(share)}% of past transactions).")


def explain_payment(factor):
    facts = factor["facts"]
    method = facts["payment_method"]
    share = facts["usual_share_percent"]
    usual = facts["usual_method"]

    if factor["level"] == "LOW":
        return (f"{method} is a {familiar_word(share)} payment method for the user "
                f"({format_number(share)}% of past transactions).")
    if share == 0:
        return (f"The user has never paid with {method} before. "
                f"The usual payment method is {usual}.")
    return (f"{method} is a rarely used payment method for the user "
            f"(only {format_number(share)}% of past transactions). "
            f"The usual payment method is {usual}.")


def explain_location(factor):
    facts = factor["facts"]
    location = facts["location"]
    share = facts["usual_share_percent"]
    usual = facts["usual_location"]

    if factor["level"] == "LOW":
        return (f"{location} is a {familiar_word(share)} location for the user "
                f"({format_number(share)}% of past transactions).")
    if share == 0:
        return (f"The user has never made a transaction in {location}. "
                f"The usual location is {usual}.")
    return (f"{location} is a rare location for the user "
            f"(only {format_number(share)}% of past transactions). "
            f"The usual location is {usual}.")


# A dictionary that connects each factor name to its function
EXPLAIN_FUNCTIONS = {
    "amount": explain_amount,
    "frequency": explain_frequency,
    "category": explain_category,
    "time": explain_time,
    "payment": explain_payment,
    "location": explain_location,
}


# ---------- The main function ----------

def explain_result(result):
    """
    Take the result of analyze_transaction and return:
      summary      - one sentence about the overall result
      factor_rows  - a list with one entry per factor (name, level, score, message)
      reasons      - sentences for the factors that were MEDIUM or HIGH
    """
    # No explanation possible without enough history
    if not result["enough_data"]:
        return {"summary": result["message"], "factor_rows": [], "reasons": []}

    # Build one row per factor and remember which ones were flagged
    factor_rows = []
    messages = {}
    flagged = []
    for name in FACTOR_ORDER:
        factor = result["factors"][name]
        message = EXPLAIN_FUNCTIONS[name](factor)   # call the right function
        messages[name] = message

        factor_rows.append({
            "key": name,
            "name": name.title(),
            "level": factor["level"],
            "score": factor["score"],
            "message": message,
        })
        if factor["level"] != "LOW":
            flagged.append(name)

    # Put the flagged factors in order: biggest impact first
    flagged = sorted(flagged, key=result["impacts"].get, reverse=True)

    reasons = []
    for name in flagged:
        reasons.append(messages[name])
    if len(flagged) >= 2:
        reasons.append("Several unusual factors occurred together, "
                       "which increases the overall score.")

    # One summary sentence that matches the status
    if result["status"] == "Normal":
        if flagged:
            summary = ("Overall this transaction fits the user's usual behavior, "
                       "but some details are worth noting.")
        else:
            summary = "This transaction matches the user's usual behavior."
    elif result["status"] == "Review":
        summary = "This transaction is somewhat unusual and should be reviewed."
    else:
        summary = ("This transaction is significantly different from the user's "
                   "usual behavior and deserves attention. "
                   "This does not mean it is fraudulent.")

    return {"summary": summary, "factor_rows": factor_rows, "reasons": reasons}