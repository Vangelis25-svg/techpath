# TechPath

A personal learning tracker I'm building to stay consistent while I study cybersecurity, networking, typing, Python and web development.
![TechPath dashboard](docs/dashboard.png)

## What it does

- Log study sessions by hand, or time them with a one-click session timer
- Earn XP and level up as your study minutes grow
- See your week at a glance, with a chart of minutes per skill
- Get a suggested next step: the skill that needs the most attention
- Track typing speed and accuracy over time

## Built with

- Python and Flask
- SQLite
- HTML, CSS and JavaScript
- Chart.js

## Run it

```
python -m venv venv
venv\Scripts\activate
pip install flask
python init_db.py
python app.py
```

Then open http://127.0.0.1:5000/

## Why I built it

I wanted a tool that shows what I've done, what needs attention, and my next practical step, without streak pressure. It's also my first full app, built step by step while learning how every piece works.