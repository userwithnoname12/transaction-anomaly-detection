from models.behavior_analyzer import build_profile, get_time_bucket

# ---------- Settings you can adjust ----------

# A category needs at least this many past transactions
# before we trust its own amount range
MIN_CATEGORY_TRANSACTIONS = 3

# If something makes up at least this % of the history, it is "common"
COMMON_SHARE_PERCENT = 15

# Payment methods use a lower threshold: people often use only a few
# methods, and some of them only now and then
PAYMENT_COMMON_SHARE_PERCENT = 5

# The highest risk score for a "never seen before" item
MAX_CATEGORY_SCORE = 70
MAX_TIME_SCORE = 70
MAX_LOCATION_SCORE = 85
MAX_PAYMENT_SCORE = 60

# How many "spreads" outside the typical amount range gives a score of 100
SPREADS_FOR_FULL_SCORE = 4.5

# How important is each factor when building the final score?
FACTOR_WEIGHTS = {
    "amount": 0.85,
    "location": 0.80,
    "category": 0.70,
    "time": 0.60,
    "frequency": 0.60,
    "payment": 0.50,
}

# A factor counts as "flagged" when its own score is at least this high
FLAGGED_SCORE = 30

# Each extra flagged factor adds this share of its impact
EXTRA_SIGNAL_SHARE = 0.30

# Status thresholds for the final score
NORMAL_BELOW = 40       # below 40  -> Normal
ANOMALOUS_FROM = 70     # 70 or more -> Anomalous  (40 to 69 -> Review)


# ---------- Small helper functions ----------

def get_level(score):
    """Turn a factor score (0-100) into LOW, MEDIUM or HIGH."""
    if score < 30:
        return "LOW"
    elif score < 60:
        return "MEDIUM"
    else:
        return "HIGH"


def get_status(final_score):
    """Turn the final score (0-100) into Normal, Review or Anomalous."""
    if final_score < NORMAL_BELOW:
        return "Normal"
    elif final_score < ANOMALOUS_FROM:
        return "Review"
    else:
        return "Anomalous"


def rarity_score(share_percent, max_score, common_share=COMMON_SHARE_PERCENT):
    """
    Score how rare something is.
    share_percent = how much of the user's history it makes up (0-100).
    Common (at or above common_share) -> 0.  Never seen (0%) -> max_score.
    """
    if share_percent >= common_share:
        return 0.0
    return max_score * (common_share - share_percent) / common_share


def make_factor(score, facts):
    """Package one factor's result into a dictionary."""
    score = round(score, 1)
    return {
        "score": score,
        "level": get_level(score),
        "facts": facts,   # raw details we use for the explanations
    }


# ---------- The six checks ----------

def check_amount(new_transaction, profile):
    """Is the amount unusually high or low?"""
    amount = float(new_transaction["amount"])
    category = new_transaction["category"]

    # Use this category's own history if we have enough of it,
    # otherwise fall back to the user's overall spending
    category_stats = profile["category_amounts"].get(category)
    if category_stats is not None and category_stats["count"] >= MIN_CATEGORY_TRANSACTIONS:
        stats = category_stats
        compared_with = category
    else:
        stats = profile["overall_amount"]
        compared_with = "all categories"

    q1 = stats["q1"]
    q3 = stats["q3"]

    # "Spread" = width of the typical range. We never let it get
    # too small, otherwise tiny differences would look huge.
    spread = max(q3 - q1, 0.2 * stats["median"], 1)

    # How far outside the typical range is this amount?
    if amount > q3:
        distance = (amount - q3) / spread
        direction = "higher"
    elif amount < q1:
        distance = (q1 - amount) / spread
        direction = "lower"
    else:
        distance = 0
        direction = "within"

    # Convert distance into a 0-100 score (never above 100)
    score = min(100, distance / SPREADS_FOR_FULL_SCORE * 100)

    facts = {
        "amount": amount,
        "compared_with": compared_with,
        "typical_low": q1,
        "typical_high": q3,
        "direction": direction,
    }
    return make_factor(score, facts)


def check_frequency(new_transaction, history, profile):
    """Is the user making unusually many transactions on this day?"""
    # Count the transactions already saved on the same date, plus this one
    same_day_count = 0
    for old_transaction in history:
        if old_transaction["date"] == new_transaction["date"]:
            same_day_count += 1
    count_today = same_day_count + 1

    average = profile["frequency"]["avg_per_day"]
    busiest = profile["frequency"]["max_per_day"]

    if count_today <= average:
        score = 0
    elif count_today <= busiest:
        # Above average but not a record: score between 0 and 25
        score = 25 * (count_today - average) / (busiest - average)
    else:
        # A new record for this user: 35 plus 20 for each extra transaction
        extra = count_today - busiest
        score = min(100, 35 + 20 * extra)

    facts = {
        "transactions_that_day": count_today,
        "usual_per_day": average,
        "busiest_day_so_far": busiest,
    }
    return make_factor(score, facts)


def check_category(new_transaction, profile):
    """Is this category rare for the user?"""
    category = new_transaction["category"]
    share = profile["category_share"].get(category, 0.0)   # 0 if never used

    score = rarity_score(share, MAX_CATEGORY_SCORE)
    facts = {"category": category, "usual_share_percent": share}
    return make_factor(score, facts)


def check_time(new_transaction, profile):
    """Is this an unusual part of the day for the user?"""
    hour = int(new_transaction["time"][:2])   # "18:30" -> 18
    bucket = get_time_bucket(hour)            # for example "Evening"
    share = profile["time_bucket_share"].get(bucket, 0.0)

    score = rarity_score(share, MAX_TIME_SCORE)
    facts = {
        "time": new_transaction["time"],
        "time_of_day": bucket,
        "usual_share_percent": share,
    }
    return make_factor(score, facts)


def check_payment(new_transaction, profile):
    """Is this a payment method the user rarely or never uses?"""
    method = new_transaction["payment_method"]
    share = profile["payment_share"].get(method, 0.0)   # 0 if never used

    # The method with the biggest share is the user's usual one
    usual_method = max(profile["payment_share"], key=profile["payment_share"].get)

    score = rarity_score(share, MAX_PAYMENT_SCORE, PAYMENT_COMMON_SHARE_PERCENT)
    facts = {
        "payment_method": method,
        "usual_share_percent": share,
        "usual_method": usual_method,
    }
    return make_factor(score, facts)


def check_location(new_transaction, profile):
    """Is this a rare location for the user?"""
    location = new_transaction["location"]
    share = profile["location_share"].get(location, 0.0)

    score = rarity_score(share, MAX_LOCATION_SCORE)
    facts = {
        "location": location,
        "usual_share_percent": share,
        "usual_location": profile["most_common_location"],
    }
    return make_factor(score, facts)


# ---------- Combine the factors into one score ----------

def calculate_final_score(factors):
    """
    Combine the factor results into one score from 0 to 100.
    Rule: the strongest signal sets the base score, and every other
    flagged signal adds extra points.
    """
    # 1. Impact of each factor = its score x its weight
    impacts = {}
    for name, factor in factors.items():
        impacts[name] = factor["score"] * FACTOR_WEIGHTS[name]

    # 2. Find the factor with the biggest impact
    strongest = max(impacts, key=impacts.get)
    base_score = impacts[strongest]

    # 3. Other flagged factors add a share of their impact
    extra_points = 0
    for name, impact in impacts.items():
        is_other_factor = (name != strongest)
        is_flagged = (factors[name]["score"] >= FLAGGED_SCORE)
        if is_other_factor and is_flagged:
            extra_points += EXTRA_SIGNAL_SHARE * impact

    # 4. Add them up, but never go above 100
    final_score = min(100, base_score + extra_points)

    # If nothing was unusual at all, there is no "strongest" factor to report
    if base_score == 0:
        strongest = None

    # Round the impacts to 1 decimal for display
    rounded_impacts = {}
    for name, impact in impacts.items():
        rounded_impacts[name] = round(impact, 1)

    return {
        "score": round(final_score, 1),
        "status": get_status(final_score),
        "strongest_factor": strongest,
        "extra_points": round(extra_points, 1),
        "impacts": rounded_impacts,
    }


# ---------- The main function ----------

def analyze_transaction(new_transaction, history):
    """
    new_transaction = a dictionary describing the new transaction
    history         = a list of the user's PAST transactions (not including the new one)
    Returns the factor results, the final anomaly score and the status.
    """
    # First, learn the user's normal behavior from the history
    profile = build_profile(history)

    # Without enough history we cannot say what "normal" is
    if not profile["enough_data"]:
        return {"enough_data": False, "message": profile["message"]}

    factors = {
        "amount": check_amount(new_transaction, profile),
        "frequency": check_frequency(new_transaction, history, profile),
        "category": check_category(new_transaction, profile),
        "time": check_time(new_transaction, profile),
        "payment": check_payment(new_transaction, profile),
        "location": check_location(new_transaction, profile),
    }

    summary = calculate_final_score(factors)

    return {
        "enough_data": True,
        "anomaly_score": summary["score"],
        "status": summary["status"],
        "strongest_factor": summary["strongest_factor"],
        "extra_points": summary["extra_points"],
        "impacts": summary["impacts"],
        "factors": factors,
    }