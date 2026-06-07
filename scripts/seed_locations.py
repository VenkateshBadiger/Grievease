from flask import Flask

from services.db import init_database

app = Flask(__name__)
app.config["DATABASE_URL"] = "sqlite:///grievease.db"

if __name__ == "__main__":
    init_database(app)
    print("Location registry seeded.")

