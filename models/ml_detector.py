import math
import random
from models.behavior_analyzer import build_profile, get_time_bucket

# ---------- Settings you can adjust ----------

# The forest needs more data than the simple rules do
MIN_ML_TRANSACTIONS = 20

# How many random trees to build
NUMBER_OF_TREES = 100

# Each tree learns from at most this many transactions
MAX_SAMPLE_SIZE = 256

# A fixed number makes the "random" trees the same every time we run it
RANDOM_SEED = 42

# The raw score runs from about 0.3 (very typical) to 0.8 (very isolated).
#   below 0.50  -> Typical
#   0.50 - 0.60 -> Somewhat isolated
#   0.60 or more -> Isolated
TYPICAL_BELOW = 0.50
ISOLATED_FROM = 0.60

# We stretch the raw score onto a 0-100 scale for display:
# raw 0.40 -> 0 and raw 0.70 -> 100
RAW_SCORE_FOR_ZERO = 0.40
RAW_SCORE_FOR_HUNDRED = 0.70

# Each transaction becomes 4 numbers (see build_features)
NUMBER_OF_FEATURES = 4

# A well-known constant used in the formula below
EULER_CONSTANT = 0.5772156649


# ---------- Turning a transaction into numbers ----------

def build_features(transaction, profile):
    """
    Turn one transaction into a list of 4 numbers:
    amount, category share, time-of-day share and location share.
    """
    hour = int(transaction["time"][:2])    # "18:30" -> 18
    time_of_day = get_time_bucket(hour)    # for example "Evening"

    # .get(key, 0.0) gives 0.0 when this value was never seen in the history
    category_share = profile["category_share"].get(transaction["category"], 0.0)
    time_share = profile["time_bucket_share"].get(time_of_day, 0.0)
    location_share = profile["location_share"].get(transaction["location"], 0.0)

    return [float(transaction["amount"]), category_share, time_share, location_share]


# ---------- The Isolation Forest, written from scratch ----------

def average_path_length(n):
    """
    The typical number of questions needed to isolate one point
    among n points. We use it to judge whether a depth is short or long.
    """
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (math.log(n - 1) + EULER_CONSTANT) - 2.0 * (n - 1) / n


def build_tree(rows, depth, max_depth, rng):
    """
    Build one random tree. 'rows' is a list of transactions,
    each one a list of 4 numbers. The tree is made of dictionaries.
    """
    # Stop when only one row is left, or the tree is deep enough
    if len(rows) <= 1 or depth >= max_depth:
        return {"leaf": True, "size": len(rows)}

    # Find the features that still have different values in these rows.
    # A feature with the same value everywhere cannot be used for a question.
    usable_features = []
    for feature in range(NUMBER_OF_FEATURES):
        values = []
        for row in rows:
            values.append(row[feature])
        if min(values) < max(values):
            usable_features.append(feature)

    # If every row is identical, we cannot split any further
    if len(usable_features) == 0:
        return {"leaf": True, "size": len(rows)}

    # Ask a random question: pick a random feature and a random cut-off
    feature = rng.choice(usable_features)
    values = []
    for row in rows:
        values.append(row[feature])
    split_value = rng.uniform(min(values), max(values))

    # Divide the rows into "below the cut-off" and "at or above it"
    left_rows = []
    right_rows = []
    for row in rows:
        if row[feature] < split_value:
            left_rows.append(row)
        else:
            right_rows.append(row)

    # In the rare case where one side is empty, stop here
    if len(left_rows) == 0 or len(right_rows) == 0:
        return {"leaf": True, "size": len(rows)}

    # Build a smaller tree on each side (the function calls itself)
    return {
        "leaf": False,
        "feature": feature,
        "split": split_value,
        "left": build_tree(left_rows, depth + 1, max_depth, rng),
        "right": build_tree(right_rows, depth + 1, max_depth, rng),
    }


def path_length(point, node, depth):
    """
    Follow one transaction down a tree and count the questions it takes
    to end up in a leaf. Leaves that still hold several rows get a small
    extra amount, because those rows could have been separated further.
    """
    if node["leaf"]:
        return depth + average_path_length(node["size"])

    # Answer this node's question and go down the matching side
    if point[node["feature"]] < node["split"]:
        return path_length(point, node["left"], depth + 1)
    return path_length(point, node["right"], depth + 1)


def build_forest(rows, rng):
    """Build many random trees. Returns the trees and the sample size used."""
    sample_size = min(MAX_SAMPLE_SIZE, len(rows))
    max_depth = math.ceil(math.log2(sample_size))

    trees = []
    for _ in range(NUMBER_OF_TREES):
        # Each tree learns from its own random sample of the rows
        sample = rng.sample(rows, sample_size)
        trees.append(build_tree(sample, 0, max_depth, rng))
    return trees, sample_size


def isolation_score(point, trees, sample_size):
    """
    Average the depth over all trees and turn it into a score.
    Around 0.5 = ordinary. Higher = easier to isolate = more unusual.
    """
    total_depth = 0
    for tree in trees:
        total_depth += path_length(point, tree, 0)
    average_depth = total_depth / len(trees)

    return 2 ** (-average_depth / average_path_length(sample_size))


# ---------- Turning the score into something readable ----------

def to_ml_score(raw_score):
    """Stretch the raw score onto a 0-100 scale."""
    score = (raw_score - RAW_SCORE_FOR_ZERO) / (RAW_SCORE_FOR_HUNDRED - RAW_SCORE_FOR_ZERO) * 100
    # Keep it between 0 and 100
    return max(0, min(100, score))


def get_ml_verdict(raw_score):
    """Describe the raw score in words."""
    if raw_score < TYPICAL_BELOW:
        return "Typical"
    elif raw_score < ISOLATED_FROM:
        return "Somewhat isolated"
    else:
        return "Isolated"


# ---------- The main function ----------

def ml_second_opinion(new_transaction, history):
    """
    Build an Isolation Forest from the user's history and ask how easily
    the new transaction can be isolated.
    """
    if len(history) < MIN_ML_TRANSACTIONS:
        return {
            "enough_data": False,
            "message": f"At least {MIN_ML_TRANSACTIONS} transactions are needed "
                       f"for the machine-learning check.",
        }

    # Learn the user's normal behavior (this also gives us the shares)
    profile = build_profile(history)

    # Turn every past transaction into 4 numbers
    training_rows = []
    for old_transaction in history:
        training_rows.append(build_features(old_transaction, profile))

    # A random number generator with a fixed seed: same results every run
    rng = random.Random(RANDOM_SEED)

    # Build the forest
    trees, sample_size = build_forest(training_rows, rng)

    # Describe the new transaction in the same 4 numbers and score it
    features = build_features(new_transaction, profile)
    raw_score = isolation_score(features, trees, sample_size)

    return {
        "enough_data": True,
        "raw_score": round(raw_score, 3),
        "ml_score": round(to_ml_score(raw_score), 1),
        "verdict": get_ml_verdict(raw_score),
    }