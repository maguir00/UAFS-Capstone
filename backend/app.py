from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from prometheus_client import Gauge, generate_latest, CONTENT_TYPE_LATEST
import paho.mqtt.client as mqtt
import mariadb
import json
import os
import threading
import time

app = Flask(__name__, static_folder="styles", static_url_path="/styles", template_folder="views")
app.secret_key = os.getenv("FLASK_SECRET_KEY", "super-secret-key")

MQTT_HOST = os.getenv("MQTT_HOST", "mqtt-broker")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "plantpilot/sensors")

GRAFANA_PUBLIC_URL = os.getenv("GRAFANA_PUBLIC_URL", "http://localhost:3000")
GRAFANA_DASHBOARD_UID = os.getenv("GRAFANA_DASHBOARD_UID", "plantpilot-live")

PANEL_CONFIG = [
    {"id": 1, "title": "Soil Moisture"},
    {"id": 2, "title": "Temperature"},
    {"id": 3, "title": "Humidity"},
]

DB_HOST = os.getenv("MARIADB_HOST") or os.getenv("DB_HOST") or os.getenv("HOST") or "127.0.0.1"
DB_PORT = int(os.getenv("MARIADB_PORT") or os.getenv("DB_PORT") or 3306)
DB_USER = os.getenv("MARIADB_USER") or os.getenv("DB_USER") or "root"
DB_PASSWORD = os.getenv("MARIADB_PASSWORD") or os.getenv("DB_PASSWORD") or ""
DB_NAME = os.getenv("MARIADB_DATABASE") or os.getenv("DB_NAME") or os.getenv("DB_DATABASE") or "smart_irrigation"

DB_CONFIG = {
    "host": DB_HOST,
    "port": DB_PORT,
    "user": DB_USER,
    "password": DB_PASSWORD,
    "database": DB_NAME,
    "autocommit": True,
}

latest_data = {
    "soil_moisture": 0.0,
    "temperature": 0.0,
    "humidity": 0.0,
    "timestamp": 0,
}

soil_moisture_gauge = Gauge("soil_moisture_percent", "Soil moisture percentage")
temperature_gauge = Gauge("temperature_fahrenheit", "Temperature in Fahrenheit")
humidity_gauge = Gauge("humidity_percent", "Humidity percentage")


def get_db_connection():
    return mariadb.connect(**DB_CONFIG)


def login_required(view_func):
    from functools import wraps

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped_view


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    timestamp = int(time.time())
    panels = [
        {
            "title": panel["title"],
            "src": build_panel_url(panel["id"], timestamp)
        }
        for panel in PANEL_CONFIG
    ]
    return render_template("dashboard.html", panels=panels)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("signup"))

        password_hash = generate_password_hash(password)

        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                flash("Email already registered.", "error")
                return redirect(url_for("signup"))

            cur.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                (name, email, password_hash),
            )
            user_id = cur.lastrowid
            cur.execute("INSERT INTO user_settings (user_id) VALUES (%s)", (user_id,))
            conn.commit()
            flash("Your account has been created. Please log in.", "success")
            return redirect(url_for("login"))

        except mariadb.Error as e:
            flash(f"Database error: {e}", "error")
            return redirect(url_for("signup"))

        finally:
            if conn:
                conn.close()

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return redirect(url_for("login"))

        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()

            if not user or not check_password_hash(user["password_hash"], password):
                flash("Invalid email or password.", "error")
                return redirect(url_for("login"))

            session["user_id"] = user["user_id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]

            flash("Login successful.", "success")
            return redirect(url_for("profile"))

        except mariadb.Error as e:
            flash(f"Database error: {e}", "error")
            return redirect(url_for("login"))

        finally:
            if conn:
                conn.close()

    return render_template("login.html")

@app.route("/calendar")
def calendar():
    return render_template("calendar.html")

@app.route("/history")
def history():
    return render_template("history.html")

@app.route("/profile")
@login_required
def profile():
    conn = None
    user_data = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT u.user_id, u.name, u.email, u.created_at, s.preferred_units, s.plant_type_profile, "
            "s.watering_sensitivity, s.email_alerts, s.sms_alerts "
            "FROM users u LEFT JOIN user_settings s ON u.user_id = s.user_id WHERE u.user_id = %s",
            (session["user_id"],),
        )
        user_data = cur.fetchone()

    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")

    finally:
        if conn:
            conn.close()

    return render_template("profile.html", user_data=user_data)


@app.route("/profile/update", methods=["POST"])
@login_required
def profile_update():
    preferred_units = request.form.get("preferred_units", "imperial")
    plant_type_profile = request.form.get("plant_type_profile", "")
    watering_sensitivity = request.form.get("watering_sensitivity", "normal")
    email_alerts = bool(request.form.get("email_alerts", ""))
    sms_alerts = bool(request.form.get("sms_alerts", ""))

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE user_settings SET preferred_units = %s, plant_type_profile = %s, watering_sensitivity = %s, email_alerts = %s, sms_alerts = %s WHERE user_id = %s",
            (preferred_units, plant_type_profile, watering_sensitivity, email_alerts, sms_alerts, session["user_id"]),
        )
        conn.commit()
        flash("Profile preferences updated.", "success")
    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
    finally:
        if conn:
            conn.close()

    return redirect(url_for("profile"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/api/latest")
def api_latest():
    return jsonify(latest_data)


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


def on_connect(client, userdata, flags, rc):
    print("Connected to MQTT broker with result code", rc)
    client.subscribe(MQTT_TOPIC)


def on_message(client, userdata, msg):
    global latest_data
    try:
        payload = json.loads(msg.payload.decode())
        latest_data = payload

        soil_moisture_gauge.set(payload.get("soil_moisture", 0.0))
        temperature_gauge.set(payload.get("temperature", 0.0))
        humidity_gauge.set(payload.get("humidity", 0.0))

        print("Received sensor data:", payload)
    except Exception as e:
        print("Error handling MQTT message:", e)


def mqtt_loop():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_HOST, MQTT_PORT, 60)
    client.loop_forever()

def build_panel_url(panel_id: int, cache_buster: int) -> str:
    return (
        f"{GRAFANA_PUBLIC_URL}/d-solo/{GRAFANA_DASHBOARD_UID}/plantpilot-live"
        f"?orgId=1"
        f"&panelId={panel_id}"
        f"&from=now-5m"
        f"&to=now"
        f"&refresh=5s"
        f"&timezone=browser"
        f"&cb={cache_buster}"
    )



if __name__ == "__main__":
    threading.Thread(target=mqtt_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=True)
