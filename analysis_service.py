import json
from database import (
    get_all_transactions,
    add_transaction as save_transaction,
    update_transaction as save_changes,
)
from models.anomaly_detector import analyze_transaction
from models.explainer import explain_result
from models.ml_detector import ml_second_opinion
from models.comparison import compare_opinions


def gather_history(exclude_id=None):
    """
    Collect the past transactions to learn "normal" from.
    - A flagged transaction (Review or Anomalous) is left out,
      unless the user confirmed that it was legitimate.
    - exclude_id lets us leave out one transaction, for example the one
      being edited, so it is never compared with itself.
    """
    history = []
    for old_transaction in get_all_transactions():
        # Skip the transaction we are currently editing
        if old_transaction["id"] == exclude_id:
            continue

        was_flagged = old_transaction["status"] in ("Review", "Anomalous")
        was_confirmed = (old_transaction["confirmed_legitimate"] == 1)
        if (not was_flagged) or was_confirmed:
            history.append(old_transaction)
    return history


def run_analysis(new_transaction, history):
    """
    Run the rule-based detection, the explanation and the machine-learning
    opinion. Returns the score, the status and the explanation as JSON text.
    """
    # 1. Rule-based detection, then the written explanation
    analysis_result = analyze_transaction(new_transaction, history)
    explanation = explain_result(analysis_result)

    # 2. Machine-learning second opinion
    ml_opinion = ml_second_opinion(new_transaction, history)
    if ml_opinion["enough_data"] and analysis_result["enough_data"]:
        # Add a sentence about whether the two methods agree
        ml_opinion["comparison"] = compare_opinions(
            analysis_result["status"], ml_opinion["verdict"]
        )
    explanation["ml"] = ml_opinion    # saved together with the other reasons

    # 3. Pick out the score and status (empty if there is too little history)
    if analysis_result["enough_data"]:
        score = analysis_result["anomaly_score"]
        status = analysis_result["status"]
    else:
        score = None
        status = None

    return score, status, json.dumps(explanation)   # dictionary -> JSON text


def analyze_and_save(amount, date, time, category, payment_method, location):
    """
    Analyze one NEW transaction, save it together with its result,
    and return its new ID.
    """
    history = gather_history()

    new_transaction = {
        "amount": amount,
        "date": date,
        "time": time,
        "category": category,
        "payment_method": payment_method,
        "location": location,
    }
    score, status, reasons = run_analysis(new_transaction, history)

    return save_transaction(
        amount, date, time, category, payment_method, location,
        anomaly_score=score,
        status=status,
        reasons=reasons,
    )


def analyze_and_update(transaction_id, amount, date, time, category,
                       payment_method, location):
    """
    Analyze an EDITED transaction again and save the changes together
    with the new result. The transaction is not compared with itself.
    """
    history = gather_history(exclude_id=transaction_id)

    new_transaction = {
        "amount": amount,
        "date": date,
        "time": time,
        "category": category,
        "payment_method": payment_method,
        "location": location,
    }
    score, status, reasons = run_analysis(new_transaction, history)

    save_changes(
        transaction_id, amount, date, time, category,
        payment_method, location, score, status, reasons,
    )