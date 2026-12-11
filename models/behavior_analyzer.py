import pandas as pd

# We need at least this many past transactions to say what "normal" is
MIN_TRANSACTIONS = 5

# The four parts of the day, in order
TIME_BUCKETS = ["Morning", "Afternoon", "Evening", "Night"]


def get_time_bucket(hour):
    """Turn an hour (0 to 23) into a part of the day."""
    if hour < 6:
        return "Night"        # 12 am - 5:59 am
    elif hour < 12:
        return "Morning"      # 6 am - 11:59 am
    elif hour < 18:
        return "Afternoon"    # 12 pm - 5:59 pm
    else:
        return "Evening"      # 6 pm - 11:59 pm


def get_amount_stats(amounts):
    """
    Take a pandas Series of amounts (a column of numbers) and
    return a dictionary of useful statistics about them.
    """
    count = len(amounts)
    mean = amounts.mean()                 # the average
    median = amounts.median()             # the middle value
    # Standard deviation = how spread out the amounts are.
    # With only 1 amount there is no spread, so we use 0.
    std = amounts.std() if count > 1 else 0.0

    q1 = amounts.quantile(0.25)           # 25% of amounts are below this
    q3 = amounts.quantile(0.75)           # 75% of amounts are below this
    iqr = q3 - q1

    # Amounts outside these "fences" are unusual
    lower_fence = max(0, q1 - 1.5 * iqr)  # an amount cannot be below 0
    upper_fence = q3 + 1.5 * iqr

    return {
        "count": int(count),
        "mean": round(float(mean), 2),
        "median": round(float(median), 2),
        "std": round(float(std), 2),
        "min": round(float(amounts.min()), 2),
        "max": round(float(amounts.max()), 2),
        "q1": round(float(q1), 2),
        "q3": round(float(q3), 2),
        "lower_fence": round(float(lower_fence), 2),
        "upper_fence": round(float(upper_fence), 2),
    }


def get_share(column):
    """
    Return what percentage of the rows each value makes up.
    Example: {"Food": 50.0, "Shopping": 30.0, "Transport": 20.0}
    """
    counts = column.value_counts()
    total = len(column)
    share = {}
    for name, count in counts.items():
        share[name] = round(float(count) / total * 100, 1)
    return share


def build_profile(transactions):
    """
    Look at a list of past transactions (each one a dictionary)
    and build a summary of the user's normal behavior.
    """
    # Not enough history? Say so instead of guessing.
    if len(transactions) < MIN_TRANSACTIONS:
        return {
            "enough_data": False,
            "transaction_count": len(transactions),
            "message": f"At least {MIN_TRANSACTIONS} transactions are needed "
                       f"to learn normal behavior.",
        }

    # Put the list of dictionaries into a pandas table (DataFrame)
    df = pd.DataFrame(transactions)
    total = len(df)

    # Get the hour from the time text: "18:30" -> 18
    df["hour"] = df["time"].str[:2].astype(int)

    # ----- Amount statistics (overall and for each category) -----
    overall_amount = get_amount_stats(df["amount"])

    category_amounts = {}
    for category_name, group in df.groupby("category"):
        category_amounts[category_name] = get_amount_stats(group["amount"])

    # ----- Category, payment method and location shares -----
    category_share = get_share(df["category"])
    payment_share = get_share(df["payment_method"])
    location_share = get_share(df["location"])

    # ----- Time of day -----
    bucket_counts = df["hour"].apply(get_time_bucket).value_counts()
    time_bucket_share = {}
    for bucket in TIME_BUCKETS:
        count = bucket_counts.get(bucket, 0)   # 0 if this bucket never occurs
        time_bucket_share[bucket] = round(float(count) / total * 100, 1)

    hour_counts = {}
    for hour, count in df["hour"].value_counts().sort_index().items():
        hour_counts[int(hour)] = int(count)

    # ----- Frequency: how many transactions per day? -----
    daily_counts = df.groupby("date").size()   # transactions on each date
    daily_std = daily_counts.std() if len(daily_counts) > 1 else 0.0
    frequency = {
        "active_days": int(len(daily_counts)),
        "avg_per_day": round(float(daily_counts.mean()), 2),
        "std_per_day": round(float(daily_std), 2),
        "max_per_day": int(daily_counts.max()),
    }

    # ----- Put everything together -----
    return {
        "enough_data": True,
        "transaction_count": int(total),
        "total_spending": round(float(df["amount"].sum()), 2),
        "first_date": str(df["date"].min()),
        "last_date": str(df["date"].max()),
        "overall_amount": overall_amount,
        "category_amounts": category_amounts,
        "category_share": category_share,
        "most_common_category": df["category"].value_counts().idxmax(),
        "payment_share": payment_share,
        "location_share": location_share,
        "most_common_location": df["location"].value_counts().idxmax(),
        "time_bucket_share": time_bucket_share,
        "hour_counts": hour_counts,
        "frequency": frequency,
    }