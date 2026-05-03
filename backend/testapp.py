from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import os
import time
from datetime import datetime, timedelta

app = Flask(
    __name__,
    static_folder="styles",
    static_url_path="/styles",
    template_folder="views"
)

app.secret_key = os.getenv("FLASK_SECRET_KEY", "super-secret-key")

# LOCAL TEST MODE
LOCAL_TESTING = True


def login_required(view_func):
    from functools import wraps

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if LOCAL_TESTING:
            session.setdefault("user_id", 1)
            session.setdefault("user_name", "Test User")
            session.setdefault("user_email", "test@example.com")
            return view_func(*args, **kwargs)

        if "user_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))

        return view_func(*args, **kwargs)

    return wrapped_view


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        flash("Signup is disabled in local testing mode.", "info")
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        session["user_id"] = 1
        session["user_name"] = "Test User"
        session["user_email"] = "test@example.com"

        flash("Logged in as test user.", "success")
        return redirect(url_for("profile"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/profile")
@login_required
def profile():
    user_data = {
        "user_id": 1,
        "name": "Test User",
        "email": "test@example.com",
        "created_at": datetime.now(),
        "preferred_units": "imperial",
        "plant_type_profile": "Tomatoes, herbs, and peppers",
        "watering_sensitivity": "normal",
        "email_alerts": True,
        "sms_alerts": False,
    }

    return render_template("profile.html", user_data=user_data)


@app.route("/profile/update", methods=["POST"])
@login_required
def profile_update():
    flash("Profile update simulated. No database was used.", "success")
    return redirect(url_for("profile"))


@app.route("/create_garden", methods=["GET", "POST"])
@login_required
def create_garden():
    if request.method == "POST":
        flash("Garden creation simulated. No database was used.", "success")
        return redirect(url_for("dashboard"))

    return render_template("create_garden.html")


@app.route("/dashboard")
@login_required
def dashboard():
    gardens = [
        {
            "garden_id": 1,
            "garden_name": "Demo Garden",
            "dashboard_uid": "local-demo",
        }
    ]

    selected_garden = gardens[0]

    panels = [
        {
            "id": 1,
            "title": "Soil Readings",
            "src": "",
        },
        {
            "id": 2,
            "title": "Temperature",
            "src": "",
        },
        {
            "id": 3,
            "title": "Humidity",
            "src": "",
        },
    ]

    return render_template(
        "dashboard.html",
        panels=panels,
        gardens=gardens,
        selected_garden=selected_garden,
        garden_name="Demo Garden",
        message="Local testing mode: dashboard panels are placeholders."
    )


@app.route("/calendar")
def calendar():
    now = datetime.now()

    calendar_events = [
        {
            "event_id": 1,
            "garden_id": 1,
            "event_type": "watering",
            "water_amount_ml": 500,
            "fertilizer_amount_ml": 0,
            "fertilizer_ratio": 0,
            "duration_seconds": 60,
            "triggered_by": "demo",
            "started_at": now.isoformat(),
            "ended_at": (now + timedelta(minutes=1)).isoformat(),
        },
        {
            "event_id": 2,
            "garden_id": 1,
            "event_type": "fertilizer",
            "water_amount_ml": 300,
            "fertilizer_amount_ml": 25,
            "fertilizer_ratio": 2,
            "duration_seconds": 45,
            "triggered_by": "demo",
            "started_at": (now + timedelta(days=3)).isoformat(),
            "ended_at": (now + timedelta(days=3, minutes=1)).isoformat(),
        },
    ]

    return render_template("calendar.html", calendar_events=calendar_events)


@app.route("/history")
def history():
    return render_template("history.html")


@app.route("/api/latest")
def api_latest():
    latest_data = {
        "soil_moisture": 42.5,
        "temperature": 73.2,
        "humidity": 55.0,
        "nitrogen": 18,
        "phosphorus": 10,
        "potassium": 22,
        "timestamp": int(time.time()),
    }

    return jsonify(latest_data)


@app.route("/api/calendar/generate-schedule", methods=["POST"])
@login_required
def generate_calendar_schedule():
    return jsonify({
        "ok": True,
        "message": "Local testing mode: fake schedule generated.",
        "decision_id": 1,
        "event_count": 2,
        "garden_id": 1,
        "pump_id": 1,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)