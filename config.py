import os
from dotenv import load_dotenv

# The folder this project lives in
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))

# Read the .env file (if there is one) and turn its lines into
# environment variables. On a live server there is usually no .env file:
# the host provides the same settings directly, and this line simply does nothing.
load_dotenv(os.path.join(BASE_FOLDER, ".env"))

# "development" on your laptop, "production" on the live website
APP_ENV = os.environ.get("APP_ENV", "development")
IS_PRODUCTION = (APP_ENV == "production")

# Secrets. They come from the environment and are never written in the code.
SECRET_KEY = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# False: anyone can look at the pages, but only the admin can make changes.
# True:  the whole site is hidden behind the login.
REQUIRE_LOGIN_TO_VIEW = (os.environ.get("REQUIRE_LOGIN_TO_VIEW", "0") == "1")

# Where the database file is kept.
# "or" is used so an EMPTY setting also falls back to the default.
DATABASE_PATH = os.environ.get("DATABASE_PATH") or os.path.join(BASE_FOLDER, "database.db")


# A safe self-check. Run it with: python config.py
# It shows whether each setting exists, but never prints the secrets themselves.
if __name__ == "__main__":
    print("Settings loaded")
    print("  Environment    :", APP_ENV)
    print("  Debug mode     :", "off" if IS_PRODUCTION else "on")
    print("  SECRET_KEY set :", "yes (" + str(len(SECRET_KEY)) + " characters)" if SECRET_KEY else "NO")
    print("  ADMIN_PASSWORD :", "set" if ADMIN_PASSWORD else "NOT SET")
    print("  Who can view   :", "only the logged-in admin" if REQUIRE_LOGIN_TO_VIEW
          else "everyone (changes need the admin login)")
    print("  Database file  :", DATABASE_PATH)