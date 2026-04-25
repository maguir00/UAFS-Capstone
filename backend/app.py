from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from prometheus_client import Gauge, generate_latest, CONTENT_TYPE_LATEST
import paho.mqtt.client as mqtt
import mariadb
import argparse
import json
import os
import threading
import time
from datetime import datetime
from create_dashboard import create_garden_dashboard
from openai_watering_advisor import build_sensor_payload, get_watering_schedule, save_schedule_to_db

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

# Mapping of device_id to garden_id for quick lookup
device_to_garden = {}

soil_moisture_gauge = Gauge("soil_moisture_percent", "Soil moisture percentage", ["garden_id"])
soil_nitrogen_gauge = Gauge("soil_nitrogen_ppm", "Soil nitrogen in PPM", ["garden_id"])
soil_phosphorus_gauge = Gauge("soil_phosphorus_ppm", "Soil phosphorus in PPM", ["garden_id"])
soil_potassium_gauge = Gauge("soil_potassium_ppm", "Soil potassium in PPM", ["garden_id"])
temperature_gauge = Gauge("temperature_fahrenheit", "Temperature in Fahrenheit", ["garden_id"])
humidity_gauge = Gauge("humidity_percent", "Humidity percentage", ["garden_id"])


def get_db_connection():
    return mariadb.connect(**DB_CONFIG)


def load_device_mapping():
    """Load device_id to garden_id mapping from database at startup."""
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT garden_id, pi_device_id FROM gardens WHERE pi_device_id IS NOT NULL")
        for row in cur.fetchall():
            device_to_garden[row["pi_device_id"]] = row["garden_id"]
        conn.close()
        print(f"Loaded {len(device_to_garden)} device mappings")
    except Exception as e:
        print(f"Warning: Could not load device mappings: {e}", file=sys.stderr)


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
@login_required
def dashboard():
    conn = None
    gardens = []
    selected_garden = None
    
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        # Fetch all gardens for this user
        cur.execute(
            "SELECT garden_id, garden_name, dashboard_uid FROM gardens WHERE user_id = %s ORDER BY created_at DESC",
            (session["user_id"],),
        )
        gardens = cur.fetchall()
    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
        return redirect(url_for("profile"))
    finally:
        if conn:
            conn.close()

    if not gardens:
        return render_template("dashboard.html", panels=None, gardens=[], garden_name="No Garden", message="You haven't created a garden yet. Please go to your profile to create one.")

    # Get garden_id from URL parameter or use first garden
    garden_id = request.args.get("garden_id", type=int)
    if garden_id:
        selected_garden = next((g for g in gardens if g["garden_id"] == garden_id), None)
        # If a garden_id was requested but doesn't belong to this user, then we deny them access to i t
        if not selected_garden:
            flash("You don't have access to that garden.", "error")
            return redirect(url_for("dashboard"))
    
    if not selected_garden:
        selected_garden = gardens[0]

    if not selected_garden["dashboard_uid"]:
        # Try to create the dashboard
        try:
            from create_dashboard import create_garden_dashboard
            dashboard_uid = create_garden_dashboard(selected_garden["garden_id"], selected_garden["garden_name"])
            # Update the database
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                "UPDATE gardens SET dashboard_uid = %s WHERE garden_id = %s",
                (dashboard_uid, selected_garden["garden_id"]),
            )
            conn.commit()
            selected_garden["dashboard_uid"] = dashboard_uid
        except Exception as e:
            return render_template("dashboard.html", panels=None, gardens=gardens, garden_name=selected_garden["garden_name"], message=f"Failed to set up dashboard: {e}. Please try again later.")
        finally:
            if conn:
                conn.close()

    timestamp = int(time.time())
    panels = [
        {
            "id": 1,
            "title": "Soil Readings",
            "src": build_panel_url(selected_garden["dashboard_uid"], 1, timestamp)
        },
        {
            "id": 2,
            "title": "Temperature (°F)",
            "src": build_panel_url(selected_garden["dashboard_uid"], 2, timestamp)
        },
        {
            "id": 3,
            "title": "Humidity (%)",
            "src": build_panel_url(selected_garden["dashboard_uid"], 3, timestamp)
        },
    ]
    return render_template("dashboard.html", panels=panels, gardens=gardens, selected_garden=selected_garden, garden_name=selected_garden["garden_name"])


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
    if "user_id" not in session:
        return render_template("calendar.html", calendar_events=[])

    conn = None
    calendar_events = []
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT
                ie.event_id,
                ie.garden_id,
                ie.event_type,
                ie.water_amount_ml,
                ie.fertilizer_amount_ml,
                ie.fertilizer_ratio,
                ie.duration_seconds,
                ie.triggered_by,
                ie.started_at,
                ie.ended_at
            FROM irrigation_events ie
            INNER JOIN gardens g ON g.garden_id = ie.garden_id
            WHERE g.user_id = %s
              AND ie.started_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
              AND ie.started_at <= DATE_ADD(NOW(), INTERVAL 12 MONTH)
            ORDER BY ie.started_at ASC
            """,
            (session["user_id"],),
        )
        rows = cur.fetchall()

        for row in rows:
            calendar_events.append(
                {
                    "event_id": row["event_id"],
                    "garden_id": row["garden_id"],
                    "event_type": row["event_type"],
                    "water_amount_ml": float(row["water_amount_ml"] or 0),
                    "fertilizer_amount_ml": float(row["fertilizer_amount_ml"] or 0),
                    "fertilizer_ratio": float(row["fertilizer_ratio"] or 0),
                    "duration_seconds": int(row["duration_seconds"] or 0),
                    "triggered_by": row["triggered_by"],
                    "started_at": row["started_at"].isoformat() if row["started_at"] else None,
                    "ended_at": row["ended_at"].isoformat() if row["ended_at"] else None,
                }
            )
    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
    finally:
        if conn:
            conn.close()

    return render_template("calendar.html", calendar_events=calendar_events)


@app.route("/api/calendar/generate-schedule", methods=["POST"])
@login_required
def generate_calendar_schedule():
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT garden_id, pi_device_id
            FROM gardens
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (session["user_id"],),
        )
        garden_row = cur.fetchone()

        if not garden_row:
            default_device_id = f"auto-device-{session['user_id']}-{int(time.time())}"
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO gardens (user_id, garden_name, location, pi_device_id)
                VALUES (%s, %s, %s, %s)
                """,
                (session["user_id"], "My Garden", "Auto-created", default_device_id),
            )
            garden_id = int(cur.lastrowid)
            conn.commit()
            device_to_garden[default_device_id] = garden_id
        else:
            garden_id = int(garden_row["garden_id"])

        cur.execute(
            """
            SELECT pump_id
            FROM pumps
            WHERE garden_id = %s
            ORDER BY pump_id ASC
            LIMIT 1
            """,
            (garden_id,),
        )
        pump_row = cur.fetchone()

        if not pump_row:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO pumps (garden_id, pump_name, liquid_type, status)
                VALUES (%s, %s, %s, %s)
                """,
                (garden_id, "Main Pump", "water", "active"),
            )
            pump_id = int(cur.lastrowid)
            conn.commit()
        else:
            pump_id = int(pump_row["pump_id"])
    except mariadb.Error as e:
        return jsonify({"ok": False, "error": f"Database error: {e}"}), 500
    finally:
        if conn:
            conn.close()

    try:
        args = argparse.Namespace(
            use_simulated=True,
            soil_moisture=None,
            temperature=None,
            humidity=None,
            nitrogen=None,
            phosphorus=None,
            potassium=None,
        )
        sensor_payload = build_sensor_payload(args)
        schedule = get_watering_schedule(
            os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), sensor_payload, datetime.now()
        )
        decision_id = save_schedule_to_db(schedule, sensor_payload, garden_id, pump_id)
    except Exception as e:
        return jsonify({"ok": False, "error": f"Generator error: {e}"}), 500

    return jsonify(
        {
            "ok": True,
            "message": "Smart schedule generated and saved.",
            "decision_id": decision_id,
            "event_count": len(schedule),
            "garden_id": garden_id,
            "pump_id": pump_id,
        }
    )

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


@app.route("/create_garden", methods=["GET", "POST"])
@login_required
def create_garden():
    if request.method == "GET":
        return render_template("create_garden.html")
    
    # POST request - create garden
    garden_name = request.form.get("garden_name", "").strip()
    location = request.form.get("location", "").strip()
    pi_device_id = request.form.get("pi_device_id", "").strip()

    if not garden_name:
        flash("Garden name is required.", "error")
        return redirect(url_for("create_garden"))

    if not pi_device_id:
        flash("Pi device ID is required.", "error")
        return redirect(url_for("create_garden"))

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO gardens (user_id, garden_name, location, pi_device_id) VALUES (%s, %s, %s, %s)",
            (session["user_id"], garden_name, location, pi_device_id),
        )
        garden_id = cur.lastrowid
        conn.commit()

        # Create dashboard
        dashboard_uid = create_garden_dashboard(garden_id, garden_name)

        # Update garden with dashboard_uid
        cur.execute(
            "UPDATE gardens SET dashboard_uid = %s WHERE garden_id = %s",
            (dashboard_uid, garden_id),
        )
        conn.commit()

        # Register device to garden mapping
        device_to_garden[pi_device_id] = garden_id

        flash("Garden created successfully.", "success")
        return redirect(url_for("dashboard", garden_id=garden_id))
    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
        return redirect(url_for("create_garden"))
    except Exception as e:
        flash(f"Error creating dashboard: {e}", "error")
        return redirect(url_for("create_garden"))
    finally:
        if conn:
            conn.close()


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
        
        # Gets the device ID
        device_id = payload.get("device_id")
        
        if device_id and device_id in device_to_garden:
            garden_id = device_to_garden[device_id]
            # Updates metrics for the garden associated with the device
            soil_moisture = payload.get("soil_moisture")
            temperature = payload.get("temperature")
            humidity = payload.get("humidity")
            nitrogen = payload.get("nitrogen")
            phosphorus = payload.get("phosphorus")
            potassium = payload.get("potassium")
            
            if soil_moisture is not None:
                soil_moisture_gauge.labels(garden_id=str(garden_id)).set(float(soil_moisture))
                latest_data["soil_moisture"] = soil_moisture
            if nitrogen is not None:
                soil_nitrogen_gauge.labels(garden_id=str(garden_id)).set(float(nitrogen))
                latest_data["nitrogen"] = nitrogen
            if phosphorus is not None:
                soil_phosphorus_gauge.labels(garden_id=str(garden_id)).set(float(phosphorus))
                latest_data["phosphorus"] = phosphorus
            if potassium is not None:
                soil_potassium_gauge.labels(garden_id=str(garden_id)).set(float(potassium))
                latest_data["potassium"] = potassium
            if temperature is not None:
                temperature_gauge.labels(garden_id=str(garden_id)).set(float(temperature))
                latest_data["temperature"] = temperature
            if humidity is not None:
                humidity_gauge.labels(garden_id=str(garden_id)).set(float(humidity))
                latest_data["humidity"] = humidity
            
            latest_data["timestamp"] = int(time.time())
            print(f"Updated sensors for device {device_id} (garden {garden_id}): {payload}")
        else:
            print(f"Received data from unknown device: {device_id}")
    except Exception as e:
        print("Error handling MQTT message:", e)


def mqtt_loop():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_HOST, MQTT_PORT, 60)
    client.loop_forever()

def build_panel_url(dashboard_uid: str, panel_id: int, cache_buster: int) -> str:
    return (
        f"{GRAFANA_PUBLIC_URL}/d-solo/{dashboard_uid}/plantpilot-live"
        f"?orgId=1"
        f"&panelId={panel_id}"
        f"&from=now-5m"
        f"&to=now"
        f"&refresh=5s"
        f"&timezone=browser"
        f"&cb={cache_buster}"
    )



if __name__ == "__main__":
    load_device_mapping()
    threading.Thread(target=mqtt_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=True)