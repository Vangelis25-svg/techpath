from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("home.html", name="Issaka")

@app.route("/about")
def about():
    return "TechPath tracks my learning."

@app.route("/hello")
def hello():
    return "Hello, Issaka!"

if __name__ == "__main__":
    app.run(debug=True)