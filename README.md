# Intelligent Transaction Anomaly Detection Platform

A web application that learns a user's normal transaction behavior and flags
transactions that are unusual. It never claims a transaction is fraudulent:
it only says the transaction is unusual and deserves attention.

## Technologies
Python, Flask, SQLite, pandas, HTML, CSS, JavaScript, Chart.js

## How to run
1. Open the project folder in VS Code and open a terminal.
2. Create a virtual environment (first time only):

        py -m venv venv

3. Activate it:

        .\venv\Scripts\Activate.ps1

4. Install the libraries (first time only):

        pip install -r requirements.txt

5. Start the app:

        python app.py

6. Open http://127.0.0.1:5000 in your browser and click "Load Demo Data".

## How it works
1. Learns normal behavior from past transactions (amount ranges per category,
   category, time-of-day and location shares, transactions per day).
2. Checks a new transaction on five factors: amount, frequency, category,
   time and location. Each factor gets a risk score from 0 to 100.
3. Combines them: the strongest signal sets the base score and other unusual
   signals add extra points. Final score 0 to 100.
4. Status: 0-39 Normal, 40-69 Review, 70-100 Anomalous.
5. Writes plain-English reasons for every flagged factor.

## Notes
- At least 5 past transactions are needed before a transaction can be analyzed.
- Flagged (Review or Anomalous) transactions are not used to learn "normal".
- All thresholds and weights are constants at the top of models/anomaly_detector.py.
Admin login protects changes.
Live site: https://khushii1212.pythonanywhere.com