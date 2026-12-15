# Intelligent Transaction Anomaly Detection Platform

**Live site:** https://khushii1212.pythonanywhere.com
(Anyone can browse it. Adding, editing and deleting need the admin login.)

A web application that learns a user's normal transaction behavior and flags
transactions that are unusual. It never claims that a transaction is fraudulent:
it only says the transaction is unusual and deserves attention, and explains why.

## What it does
- Stores transactions (amount, date, time, category, payment method, location) in SQLite
- Learns normal behavior from past transactions
- Scores each new transaction from 0 to 100 and labels it Normal, Review or Anomalous
- Explains the result in plain English, factor by factor
- Shows a dashboard with statistics, charts, recent and unusual transactions
- Lets the admin add, edit, delete, search and filter transactions
- Lets the admin confirm that a flagged transaction was legitimate, so the system learns from it
- Loads realistic demo data, including deliberately unusual transactions
- Works on phones, tablets and laptops

## How the detection works
Six factors are checked, each with its own risk score from 0 to 100:

| Factor | Question | Weight |
|---|---|---|
| Amount | Is it much higher or lower than usual (for this category)? | 0.85 |
| Location | Is this a rare location? | 0.80 |
| Category | Is this a rare category? | 0.70 |
| Time | Is this an unusual part of the day? | 0.60 |
| Frequency | Are there more transactions today than ever before? | 0.60 |
| Payment method | Is this a rarely used payment method? | 0.50 |

- Each factor's score is multiplied by its weight. The strongest result sets the base score.
- Every other factor that is itself flagged (score 30 or more) adds 30% of its weight-adjusted score.
- Final score: 0-39 Normal, 40-69 Review, 70-100 Anomalous.
- A second, independent opinion comes from an Isolation Forest written from scratch
  in `models/ml_detector.py`. It is shown next to the rule-based result but does not change it.
- Transactions that were flagged are not used to learn "normal", unless the admin confirms them.
- At least 5 past transactions are needed for the rules, and 20 for the Isolation Forest.

## Technologies
Python, Flask, SQLite, pandas, numpy, HTML, CSS, JavaScript, Chart.js

## Run it on your own computer
1. Create and activate a virtual environment:

        py -m venv venv
        .\venv\Scripts\Activate.ps1

2. Install the libraries:

        pip install -r requirements.txt

3. Copy `.env.example` to a new file named `.env` and fill in your own values
   (a long random SECRET_KEY and an ADMIN_PASSWORD). The `.env` file must never be uploaded.
4. Start the app:

        python app.py

5. Open http://127.0.0.1:5000, log in, and click "Load Demo Data".

## Settings (environment variables)
| Name | Meaning |
|---|---|
| APP_ENV | `development` (debug on) or `production` (debug off) |
| SECRET_KEY | Long random text that signs the login cookie |
| ADMIN_PASSWORD | Password for the admin login |
| REQUIRE_LOGIN_TO_VIEW | `0` = anyone can view, `1` = everything needs the login |
| DATABASE_PATH | Where the SQLite file is kept (empty = `database.db` in the project folder) |

## Deployment
The live site runs on PythonAnywhere (free plan) with Flask configured manually.
The database lives outside the code folder (`~/data/database.db`), so updating the code never touches it.

To update the live site: change the code on your computer, then
`git add .`, `git commit -m "message"`, `git push`; on the server run `git pull`
in the project folder, and click Reload on the Web tab. A free web app must be renewed
once a month from the Web tab.

## Project structure
- `app.py` - the web pages and the login
- `config.py` - reads the settings
- `database.py` - SQLite functions
- `analysis_service.py` - analyzes a transaction and saves the result
- `demo_data.py` - the demo transactions
- `models/` - the learning and detection code (profile, detector, explainer, Isolation Forest, dashboard numbers)
- `templates/` and `static/` - the pages, styling and charts

## Notes
- This is a learning project. Scores are statistical signals, not proof of fraud.
- The demo data is fictional.