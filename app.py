import hmac
import json
import secrets
import time
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    Flask, render_template, redirect, url_for, request, abort, session, flash
)
from config import SECRET_KEY, ADMIN_PASSWORD, IS_PRODUCTION, REQUIRE_LOGIN_TO_VIEW
from database import (
    create_table,
    get_all_transactions,
    get_transaction,
    set_legitimate,
    delete_transaction as remove_transaction,
    delete_all_transactions,
)
from analysis_service import analyze_and_save, analyze_and_update
from demo_data import load_demo_data
from models.dashboard_stats import get_dashboard_stats

# Create our web application
app = Flask(__name__)

# ----- Security settings -----
# The secret key signs the login "session" cookie.
# It comes from the environment, never from the code.
if SECRET_KEY:
    app.config["SECRET_KEY"] = SECRET_KEY
else:
    # No key was provided: use a temporary random one so the app can still run.
    # It changes every time the app restarts, so it is fine for testing only.
    app.config["SECRET_KEY"] = secrets.token_hex(32)
    print("WARNING: SECRET_KEY is not set. Using a temporary key. "
          "Add SECRET_KEY to your .env file.")

app.config["SESSION_COOKIE_HTTPONLY"] = True       # JavaScript cannot read the cookie
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"      # not sent along with other sites' forms
app.config["SESSION_COOKIE_SECURE"] = IS_PRODUCTION   # online (HTTPS): cookie only over HTTPS
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)   # stay logged in for 7 days

# Make sure the database table exists when the app starts
create_table()

# The choices shown in the form's dropdown menus
CATEGORIES = ["Food", "Groceries", "Shopping", "Transport", "Bills",
              "Entertainment", "Health", "Travel", "Other"]
PAYMENT_METHODS = ["UPI", "Card", "Net Banking", "Cash", "Wallet"]

# The filter choices on the Transactions page
FILTER_OPTIONS = ["All", "Normal", "Review", "Anomalous", "Not analyzed"]


# ---------- Login helpers ----------

def login_required(view):
    """
    A decorator. Put @login_required under @app.route(...) to protect a page:
    visitors who are not logged in are sent to the login page instead.
    """
    @wraps(view)
    def protected_view(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to make changes.", "error")
            # After logging in we can only return to pages that are opened
            # normally (GET), not to a form that was submitted (POST).
            next_url = request.path if request.method == "GET" else None
            return redirect(url_for("login", next=next_url))
        return view(*args, **kwargs)
    return protected_view


def is_safe_next(target):
    """Only allow redirects to pages inside this website, like /transactions."""
    return bool(target) and target.startswith("/") and not target.startswith("//")


@app.context_processor
def inject_login_state():
    """Makes the variable 'logged_in' available in every template."""
    return {"logged_in": bool(session.get("logged_in"))}


@app.before_request
def check_private_site():
    """If the whole site is private, send visitors who are not logged in to the login page."""
    if REQUIRE_LOGIN_TO_VIEW and not session.get("logged_in"):
        if request.endpoint not in ("login", "static"):
            next_url = request.path if request.method == "GET" else None
            return redirect(url_for("login", next=next_url))


# ---------- Other helpers ----------

def to_number(text):
    """Turn text like '500' into the number 500.0. Returns None if it is empty or not a number."""
    try:
        return float(text)
    except ValueError:
        return None


def read_and_check_form():
    """
    Read the transaction form that was submitted (used by both the Add
    and the Edit page) and check it.
    Returns: the form values, the amount as a number, and an error message
    (None when everything is fine).
    """
    form = {
        "amount": request.form.get("amount", "").strip(),
        "date": request.form.get("date", "").strip(),
        "time": request.form.get("time", "").strip(),
        "category": request.form.get("category", "").strip(),
        "payment_method": request.form.get("payment_method", "").strip(),
        # .title() makes "mumbai" and "MUMBAI" both become "Mumbai"
        "location": request.form.get("location", "").strip().title(),
    }

    amount = to_number(form["amount"])

    # Check each field. The first problem found becomes the error message.
    error = None
    if amount is None or amount <= 0:
        error = "Please enter a valid amount greater than 0."
    elif form["date"] == "" or form["time"] == "":
        error = "Please enter both date and time."
    elif form["category"] not in CATEGORIES:
        error = "Please choose a category."
    elif form["payment_method"] not in PAYMENT_METHODS:
        error = "Please choose a payment method."
    elif form["location"] == "":
        error = "Please enter a location."

    return form, amount, error


# ---------- Login and logout ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    next_url = request.values.get("next", "")   # where to go after logging in

    if request.method == "POST":
        password = request.form.get("password", "")

        if not ADMIN_PASSWORD:
            error = "No admin password is set on this server (ADMIN_PASSWORD)."
        elif hmac.compare_digest(password.encode("utf-8"),
                                 ADMIN_PASSWORD.encode("utf-8")):
            session.clear()
            session["logged_in"] = True
            session.permanent = True        # keep the login for 7 days
            flash("You are logged in.", "success")
            if is_safe_next(next_url):
                return redirect(next_url)
            return redirect(url_for("dashboard"))
        else:
            time.sleep(1)                   # slows down password guessing
            error = "Incorrect password."

    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("dashboard"))


# ---------- Pages everyone can look at ----------

# Home page: send the visitor straight to the dashboard
@app.route("/")
def home():
    return redirect(url_for("dashboard"))


# Dashboard page: calculate the statistics and show them
@app.route("/dashboard")
def dashboard():
    all_transactions = get_all_transactions()
    stats = get_dashboard_stats(all_transactions)
    return render_template("dashboard.html", stats=stats)


# Page that lists transactions. It can be filtered by status and searched.
# Everything comes from the address, for example:
#   /transactions?status=Review&q=mumbai&min_amount=500
@app.route("/transactions")
def transactions():
    # --- Read what the user asked for ---
    chosen = request.args.get("status", "All")
    if chosen not in FILTER_OPTIONS:
        chosen = "All"      # ignore anything we do not recognize

    q = request.args.get("q", "").strip()
    min_text = request.args.get("min_amount", "").strip()
    max_text = request.args.get("max_amount", "").strip()
    min_amount = to_number(min_text)     # None when empty or invalid
    max_amount = to_number(max_text)

    everything = get_all_transactions()

    # --- Keep only the transactions that match everything ---
    shown = []
    for t in everything:
        # 1. Does the status match the chosen filter?
        if chosen == "All":
            status_ok = True
        elif chosen == "Not analyzed":
            status_ok = not t["status"]      # no status means no result yet
        else:
            status_ok = (t["status"] == chosen)

        # 2. Does the search text appear in the location or category?
        if q == "":
            text_ok = True
        else:
            text_ok = (q.lower() in t["location"].lower()
                       or q.lower() in t["category"].lower())

        # 3. Is the amount inside the range?
        min_ok = (min_amount is None) or (t["amount"] >= min_amount)
        max_ok = (max_amount is None) or (t["amount"] <= max_amount)

        # Keep the transaction only if ALL four checks passed
        if status_ok and text_ok and min_ok and max_ok:
            shown.append(t)

    return render_template(
        "transactions.html",
        transactions=shown,
        total_count=len(everything),
        filters=FILTER_OPTIONS,
        chosen=chosen,
        q=q,
        min_text=min_text,
        max_text=max_text,
    )


# Show the analysis result of one saved transaction
@app.route("/result/<int:transaction_id>")
def show_result(transaction_id):
    transaction = get_transaction(transaction_id)
    if transaction is None:
        abort(404)   # show a "page not found" error

    # The explanation was saved as JSON text. Turn it back into a dictionary.
    analysis = None
    if transaction["reasons"]:
        analysis = json.loads(transaction["reasons"])

    return render_template("result.html",
                           transaction=transaction, analysis=analysis)


# ---------- Pages that change data (admin login required) ----------

# Replace all data with the demo transactions, then show the dashboard
@app.route("/load-demo", methods=["POST"])
@login_required
def load_demo():
    load_demo_data()
    return redirect(url_for("dashboard"))


# Delete every transaction, then show the (empty) dashboard
@app.route("/clear-data", methods=["POST"])
@login_required
def clear_data():
    delete_all_transactions()
    return redirect(url_for("dashboard"))


# Delete one transaction, then go back to the list
@app.route("/delete/<int:transaction_id>", methods=["POST"])
@login_required
def delete_row(transaction_id):
    remove_transaction(transaction_id)
    return redirect(url_for("transactions"))


# Confirm (or un-confirm) that a flagged transaction was legitimate
@app.route("/legitimate/<int:transaction_id>", methods=["POST"])
@login_required
def toggle_legitimate(transaction_id):
    transaction = get_transaction(transaction_id)
    if transaction is None:
        abort(404)

    # Only flagged transactions can be confirmed
    if transaction["status"] in ("Review", "Anomalous"):
        if transaction["confirmed_legitimate"] == 1:
            set_legitimate(transaction_id, False)    # undo
        else:
            set_legitimate(transaction_id, True)     # confirm

    return redirect(url_for("show_result", transaction_id=transaction_id))


# Page with the form to add a new transaction
@app.route("/add", methods=["GET", "POST"])
@login_required
def add_transaction():
    error = None   # will hold an error message if something is wrong

    # Default values shown when the form first opens
    now = datetime.now()
    form = {
        "amount": "",
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "category": "",
        "payment_method": "",
        "location": "",
    }

    if request.method == "POST":
        form, amount, error = read_and_check_form()
        if error is None:
            # The data is valid: analyze it with Python and save it
            new_id = analyze_and_save(
                amount, form["date"], form["time"],
                form["category"], form["payment_method"], form["location"]
            )
            # Show the result page
            return redirect(url_for("show_result", transaction_id=new_id))

    return render_template(
        "add_transaction.html",
        form=form,
        error=error,
        categories=CATEGORIES,
        payment_methods=PAYMENT_METHODS,
        page_title="Add Transaction",
        subtitle="Enter a transaction and the system will check it against "
                 "the user's usual behavior.",
        form_action=url_for("add_transaction"),
        button_text="Analyze Transaction",
        cancel_url=None,
    )


# Page with the form to edit an existing transaction
@app.route("/edit/<int:transaction_id>", methods=["GET", "POST"])
@login_required
def edit_transaction(transaction_id):
    transaction = get_transaction(transaction_id)
    if transaction is None:
        abort(404)

    error = None

    # Start with the values saved in the database
    form = {
        "amount": "{:.2f}".format(transaction["amount"]),
        "date": transaction["date"],
        "time": transaction["time"],
        "category": transaction["category"],
        "payment_method": transaction["payment_method"],
        "location": transaction["location"],
    }

    if request.method == "POST":
        form, amount, error = read_and_check_form()
        if error is None:
            # Analyze the edited transaction again and save the changes
            analyze_and_update(
                transaction_id, amount, form["date"], form["time"],
                form["category"], form["payment_method"], form["location"]
            )
            return redirect(url_for("show_result", transaction_id=transaction_id))

    return render_template(
        "add_transaction.html",
        form=form,
        error=error,
        categories=CATEGORIES,
        payment_methods=PAYMENT_METHODS,
        page_title="Edit Transaction #" + str(transaction_id),
        subtitle="Change any detail. The transaction will be analyzed again "
                 "after you save.",
        form_action=url_for("edit_transaction", transaction_id=transaction_id),
        button_text="Save and Re-analyze",
        cancel_url=url_for("transactions"),
    )


if __name__ == "__main__":
    # Debug mode is ON on your laptop and OFF in production.
    app.run(debug=not IS_PRODUCTION)