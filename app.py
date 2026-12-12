import sqlite3
from flask import Flask, render_template

app = Flask(__name__)
def get_db_connection():
    connection = sqlite3.connect("instance/techpath.db")
    connection.row_factory = sqlite3.Row
    return connection

@app.route("/")
def home():
    connection = get_db_connection()
    skills = connection.execute("SELECT * FROM skills").fetchall()
    connection.close()
    return render_template("home.html", name="Issaka", skills=skills)

@app.route("/about")
def about():
    return "TechPath tracks my learning."

@app.route("/hello")
def hello():
    return "Hello, Issaka!"

if __name__ == "__main__":
    app.run(debug=True)