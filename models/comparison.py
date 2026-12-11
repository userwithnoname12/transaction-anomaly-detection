def compare_opinions(rule_status, ml_verdict):
    """
    Compare the rule-based status (Normal / Review / Anomalous)
    with the machine-learning verdict (Typical / Somewhat isolated / Isolated)
    and return one sentence about whether they agree.
    """
    # Did the rule-based detector flag this transaction?
    rules_flagged = rule_status in ("Review", "Anomalous")

    if rules_flagged and ml_verdict == "Isolated":
        return "Both methods agree: this transaction is unusual."

    if rules_flagged and ml_verdict == "Somewhat isolated":
        return ("Both methods see something unusual, although the "
                "machine-learning model is less certain.")

    if rules_flagged:
        # The rules flagged it, but the model says "Typical"
        return ("The rules flagged this transaction, but the machine-learning "
                "model sees nothing unusual. This can happen when the unusual "
                "detail (for example a new city) never varied in the user's "
                "history, so the model had nothing to compare it with. The "
                "rule-based reasons above explain what is unusual.")

    # From here on, the rules did NOT flag the transaction
    if ml_verdict == "Isolated":
        return ("The rules found nothing unusual, but the machine-learning "
                "model considers this transaction unusual. It may have noticed "
                "a combination of small differences. It is worth a quick look.")

    if ml_verdict == "Somewhat isolated":
        return ("Both methods consider this transaction acceptable, although "
                "the machine-learning model finds it slightly less typical "
                "than most.")

    return "Both methods agree: this transaction looks normal."