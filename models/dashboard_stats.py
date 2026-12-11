import json


def get_score(transaction):
    """Used for sorting: returns the anomaly score of a transaction."""
    return transaction["anomaly_score"]


def add_ml_info(transaction):
    """
    Copy the machine-learning verdict and score out of the saved JSON text
    and store them directly on the transaction, so the page can show them.
    """
    ml_verdict = None
    ml_score = None

    if transaction["reasons"]:
        saved = json.loads(transaction["reasons"])    # JSON text -> dictionary
        ml = saved.get("ml")                          # None if there is no "ml" entry
        if ml and ml.get("enough_data"):
            ml_verdict = ml["verdict"]
            ml_score = ml["ml_score"]

    transaction["ml_verdict"] = ml_verdict
    transaction["ml_score"] = ml_score


def get_dashboard_stats(transactions):
    """
    Take the list of all transactions (newest first) and calculate
    everything the dashboard needs.
    """
    total = len(transactions)

    # Counters that we will fill in while looping
    status_counts = {"Normal": 0, "Review": 0, "Anomalous": 0, "Not analyzed": 0}
    category_counts = {}      # how many transactions per category
    category_spending = {}    # how much money per category
    daily_spending = {}       # how much money per date
    total_spending = 0
    unusual = []              # transactions that are Anomalous or Review

    for t in transactions:
        total_spending += t["amount"]

        # Count by status (no status means it was not analyzed)
        if t["status"]:
            status_counts[t["status"]] += 1
        else:
            status_counts["Not analyzed"] += 1

        # Count and add up by category
        category = t["category"]
        category_counts[category] = category_counts.get(category, 0) + 1
        category_spending[category] = category_spending.get(category, 0) + t["amount"]

        # Add up by date
        date = t["date"]
        daily_spending[date] = daily_spending.get(date, 0) + t["amount"]

        # Collect the unusual ones
        if t["status"] in ("Anomalous", "Review"):
            unusual.append(t)

    # Average amount (avoid dividing by zero when there are no transactions)
    if total > 0:
        average_amount = total_spending / total
    else:
        average_amount = 0

    # The category with the highest count
    if category_counts:
        most_common_category = max(category_counts, key=category_counts.get)
    else:
        most_common_category = "-"

    # Highest score first, and keep only the top 10
    unusual = sorted(unusual, key=get_score, reverse=True)[:10]

    # Attach the machine-learning opinion to each unusual transaction
    for t in unusual:
        add_ml_info(t)

    # Dates in order, for the line chart
    sorted_dates = sorted(daily_spending.keys())
    daily_values = []
    for date in sorted_dates:
        daily_values.append(round(daily_spending[date], 2))

    category_names = list(category_spending.keys())
    category_values = []
    for name in category_names:
        category_values.append(round(category_spending[name], 2))

    # This part is sent to JavaScript to draw the charts
    chart_data = {
        "status_labels": ["Normal", "Review", "Anomalous", "Not analyzed"],
        "status_values": [
            status_counts["Normal"],
            status_counts["Review"],
            status_counts["Anomalous"],
            status_counts["Not analyzed"],
        ],
        "category_labels": category_names,
        "category_values": category_values,
        "daily_labels": sorted_dates,
        "daily_values": daily_values,
    }

    return {
        "total": total,
        "normal": status_counts["Normal"],
        "review": status_counts["Review"],
        "anomalous": status_counts["Anomalous"],
        "not_analyzed": status_counts["Not analyzed"],
        "total_spending": round(total_spending, 2),
        "average_amount": round(average_amount, 2),
        "most_common_category": most_common_category,
        "recent": transactions[:5],     # the list is already newest first
        "unusual": unusual,
        "chart_data": chart_data,
    }