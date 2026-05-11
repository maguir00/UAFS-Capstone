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
from datetime import datetime, timedelta
from create_dashboard import create_garden_dashboard
from openai_watering_advisor import build_sensor_payload, get_watering_schedule, save_schedule_to_db
from apscheduler.schedulers.background import BackgroundScheduler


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


def run_startup_migrations():
    """Apply lightweight, backward-compatible schema migrations on boot."""
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("ALTER TABLE gardens ADD COLUMN IF NOT EXISTS dashboard_uid VARCHAR(50)")
        cur.execute("ALTER TABLE gardens ADD COLUMN IF NOT EXISTS crop_type VARCHAR(100)")
        cur.execute("ALTER TABLE irrigation_events ADD COLUMN IF NOT EXISTS reason TEXT")
        conn.commit()
        print("Startup migrations complete")
    except mariadb.Error as e:
        print(f"Warning: Startup migrations failed: {e}")
    finally:
        if conn:
            conn.close()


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
        return render_template("calendar.html", calendar_events=[], gardens=[], selected_garden_id=None)

    conn = None
    calendar_events = []
    gardens = []
    selected_garden_id = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT garden_id, garden_name
            FROM gardens
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (session["user_id"],),
        )
        gardens = cur.fetchall()

        requested_garden_id = request.args.get("garden_id", type=int)
        garden_ids = {g["garden_id"] for g in gardens}
        if requested_garden_id and requested_garden_id in garden_ids:
            selected_garden_id = requested_garden_id
        elif requested_garden_id and requested_garden_id not in garden_ids:
            flash("Invalid garden selected.", "error")
            selected_garden_id = gardens[0]["garden_id"] if gardens else None
        else:
            selected_garden_id = gardens[0]["garden_id"] if gardens else None

        event_query = """
            SELECT
                ie.event_id,
                ie.garden_id,
                ie.event_type,
                ie.reason,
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
        """
        event_params = [session["user_id"]]
        if selected_garden_id:
            event_query += " AND ie.garden_id = %s"
            event_params.append(selected_garden_id)
        event_query += " ORDER BY ie.started_at ASC"

        cur.execute(
            event_query,
            tuple(event_params),
        )
        rows = cur.fetchall()

        for row in rows:
            calendar_events.append(
                {
                    "event_id": row["event_id"],
                    "garden_id": row["garden_id"],
                    "event_type": row["event_type"],
                    "reason": row["reason"],
                    "water_amount_ml": float(row["water_amount_ml"] or 0),
                    "fertilizer_amount_ml": float(row["fertilizer_amount_ml"] or 0),
                    "fertilizer_ratio": float(row["fertilizer_ratio"] or 0),
                    "duration_seconds": int(row["duration_seconds"] or 0),
                    "triggered_by": row["triggered_by"],
                    "started_at": row["started_at"].isoformat() if row["started_at"] else None,
                    "ended_at": row["ended_at"].isoformat() if row["ended_at"] else None,
                }
            )

        schedule_query = """
            SELECT s.schedule_id, s.garden_id, s.mode, s.start_time, s.frequency, s.fertilizer_ratio, s.enabled
            FROM schedules s
            INNER JOIN gardens g ON g.garden_id = s.garden_id
            WHERE g.user_id = %s AND s.enabled = TRUE
        """
        schedule_params = [session["user_id"]]
        if selected_garden_id:
            schedule_query += " AND s.garden_id = %s"
            schedule_params.append(selected_garden_id)

        cur.execute(schedule_query, tuple(schedule_params))
        schedule_rows = cur.fetchall()

        today = datetime.now().date()
        now_time = datetime.now().time()
        end_date = today + timedelta(days=30)

        for schedule in schedule_rows:
            current_date = today
            while current_date <= end_date:
                schedule_time = schedule["start_time"]
                if isinstance(schedule_time, timedelta):
                    schedule_time = (datetime.min + schedule_time).time()
                if current_date == today and schedule_time < now_time:
                    current_date += timedelta(days=1)
                    continue

                if schedule["frequency"] == "daily":
                    pass
                elif schedule["frequency"] == "every_2_days":
                    day_offset = (current_date - today).days
                    if day_offset % 2 != 0:
                        current_date += timedelta(days=1)
                        continue
                elif schedule["frequency"] == "every_3_days":
                    day_offset = (current_date - today).days
                    if day_offset % 3 != 0:
                        current_date += timedelta(days=1)
                        continue
                elif schedule["frequency"] == "weekly":
                    day_offset = (current_date - today).days
                    if day_offset % 7 != 0:
                        current_date += timedelta(days=1)
                        continue
                elif schedule["frequency"] == "twice_weekly":
                    day_offset = (current_date - today).days
                    if day_offset % 3 != 0:
                        current_date += timedelta(days=1)
                        continue
                elif schedule["frequency"] == "monthly":
                    day_offset = (current_date - today).days
                    if day_offset % 30 != 0:
                        current_date += timedelta(days=1)
                        continue

                calendar_events.append(
                    {
                        "event_id": f"schedule-{schedule['schedule_id']}-{current_date.isoformat()}",
                        "garden_id": schedule["garden_id"],
                        "event_type": "scheduled",
                        "water_amount_ml": 0.0,
                        "fertilizer_amount_ml": float(schedule["fertilizer_ratio"] or 0),
                        "fertilizer_ratio": float(schedule["fertilizer_ratio"] or 0),
                        "duration_seconds": 0,
                        "triggered_by": "schedule",
                        "started_at": datetime.combine(current_date, schedule_time).isoformat(),
                        "ended_at": None,
                    }
                )
                current_date += timedelta(days=1)
    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
    finally:
        if conn:
            conn.close()

    return render_template(
        "calendar.html",
        calendar_events=calendar_events,
        gardens=gardens,
        selected_garden_id=selected_garden_id,
    )


@app.route("/api/calendar/generate-schedule", methods=["POST"])
def generate_calendar_schedule():
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "User not authenticated"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        payload = request.get_json(silent=True) or {}
        requested_garden_id = payload.get("garden_id")
        try:
            requested_garden_id = int(requested_garden_id) if requested_garden_id is not None else None
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "Invalid garden_id."}), 400

        if requested_garden_id:
            cur.execute(
                """
                SELECT garden_id, pi_device_id, crop_type
                FROM gardens
                WHERE user_id = %s AND garden_id = %s
                LIMIT 1
                """,
                (session["user_id"], requested_garden_id),
            )
        else:
            cur.execute(
                """
                SELECT garden_id, pi_device_id, crop_type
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
                INSERT INTO gardens (user_id, garden_name, crop_type, location, pi_device_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (session["user_id"], "My Garden", "Unknown", "Auto-created", default_device_id),
            )
            garden_id = int(cur.lastrowid)
            conn.commit()
            device_to_garden[default_device_id] = garden_id
            crop_type = "Unknown"
        else:
            garden_id = int(garden_row["garden_id"])
            crop_type = (garden_row.get("crop_type") or "Unknown").strip()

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
        sensor_payload["crop_type"] = crop_type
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
@login_required
def history():
    conn = None
    gardens = []
    selected_garden = None
    schedule_rows = []
    event_rows = []

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT garden_id, garden_name, location, crop_type, created_at FROM gardens WHERE user_id = %s ORDER BY created_at DESC",
            (session["user_id"],),
        )
        gardens = cur.fetchall()

        selected_garden_id = request.args.get("garden_id", type=int)
        if selected_garden_id:
            selected_garden = next((g for g in gardens if g["garden_id"] == selected_garden_id), None)

        if not selected_garden and gardens:
            selected_garden = gardens[0]
            selected_garden_id = selected_garden["garden_id"]

        if selected_garden:
            cur.execute(
                "SELECT schedule_id, mode, start_time, frequency, fertilizer_ratio, enabled FROM schedules WHERE garden_id = %s ORDER BY schedule_id DESC",
                (selected_garden_id,),
            )
            schedule_rows = cur.fetchall()
            for schedule in schedule_rows:
                start_time = schedule.get("start_time")
                if isinstance(start_time, timedelta):
                    start_time = (datetime.min + start_time).time()
                if start_time is not None:
                    schedule["start_time_str"] = start_time.strftime("%I:%M %p")
                else:
                    schedule["start_time_str"] = "—"

            cur.execute(
                "SELECT event_id, event_type, reason, water_amount_ml, fertilizer_amount_ml, fertilizer_ratio, duration_seconds, triggered_by, started_at FROM irrigation_events WHERE garden_id = %s ORDER BY started_at DESC LIMIT 12",
                (selected_garden_id,),
            )
            event_rows = cur.fetchall()
    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
    finally:
        if conn:
            conn.close()

    return render_template(
        "history.html",
        gardens=gardens,
        selected_garden=selected_garden,
        schedule_rows=schedule_rows,
        event_rows=event_rows,
    )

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
    crop_type = request.form.get("crop_type", "").strip()
    location = request.form.get("location", "").strip()
    pi_device_id = request.form.get("pi_device_id", "").strip()

    if not garden_name:
        flash("Garden name is required.", "error")
        return redirect(url_for("create_garden"))

    if not pi_device_id:
        flash("Pi device ID is required.", "error")
        return redirect(url_for("create_garden"))

    if not crop_type:
        flash("Crop type is required.", "error")
        return redirect(url_for("create_garden"))

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO gardens (user_id, garden_name, crop_type, location, pi_device_id) VALUES (%s, %s, %s, %s, %s)",
            (session["user_id"], garden_name, crop_type, location, pi_device_id),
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


@app.route("/set_schedule", methods=["GET", "POST"])
@login_required
def set_schedule():
    if request.method == "GET":
        conn = None
        gardens = []
        try:
            conn = get_db_connection()
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT garden_id, garden_name FROM gardens WHERE user_id = %s ORDER BY created_at DESC",
                (session["user_id"],),
            )
            gardens = cur.fetchall()
        except mariadb.Error as e:
            flash(f"Database error: {e}", "error")
        finally:
            if conn:
                conn.close()
        
        if not gardens:
            flash("Please create a garden first before setting a schedule.", "error")
            return redirect(url_for("profile"))
        
        return render_template("set_schedule.html", gardens=gardens)
    
    # POST request - create schedule
    garden_id = request.form.get("garden_id", "").strip()
    mode = request.form.get("mode", "").strip()
    start_time = request.form.get("start_time", "").strip()
    frequency = request.form.get("frequency", "").strip()
    fertilizer_ratio = request.form.get("fertilizer_ratio", "0").strip()
    enabled = bool(request.form.get("enabled", ""))

    # Validation
    if not garden_id or not mode or not start_time or not frequency:
        flash("Garden, mode, start time, and frequency are required.", "error")
        return redirect(url_for("set_schedule"))

    # Verify the garden belongs to the user
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT garden_id FROM gardens WHERE garden_id = %s AND user_id = %s",
            (garden_id, session["user_id"]),
        )
        if not cur.fetchone():
            flash("Invalid garden selection.", "error")
            return redirect(url_for("set_schedule"))

        # Convert fertilizer_ratio to float
        try:
            fertilizer_ratio = float(fertilizer_ratio) if fertilizer_ratio else 0.0
        except ValueError:
            flash("Fertilizer ratio must be a valid number.", "error")
            return redirect(url_for("set_schedule"))

        # Insert the schedule into the database
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO schedules (garden_id, mode, start_time, frequency, fertilizer_ratio, enabled) VALUES (%s, %s, %s, %s, %s, %s)",
            (garden_id, mode, start_time, frequency, fertilizer_ratio, enabled),
        )
        conn.commit()
        flash("Schedule created successfully.", "success")
        return redirect(url_for("dashboard", garden_id=garden_id))

    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
        return redirect(url_for("set_schedule"))
    finally:
        if conn:
            conn.close()


@app.route("/water_now", methods=["GET", "POST"])
@login_required
def water_now():
    if request.method == "GET":
        conn = None
        gardens = []
        try:
            conn = get_db_connection()
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT garden_id, garden_name FROM gardens WHERE user_id = %s ORDER BY created_at DESC",
                (session["user_id"],),
            )
            gardens = cur.fetchall()
        except mariadb.Error as e:
            flash(f"Database error: {e}", "error")
        finally:
            if conn:
                conn.close()
        
        if not gardens:
            flash("Please create a garden first before watering.", "error")
            return redirect(url_for("profile"))
        
        return render_template("water_now.html", gardens=gardens)
    
    # POST request - log manual watering
    garden_id = request.form.get("garden_id", "").strip()
    water_amount_ml = request.form.get("water_amount_ml", "").strip()
    fertilizer_ratio = request.form.get("fertilizer_ratio", "0").strip()
    duration_seconds = request.form.get("duration_seconds", "").strip()

    # Validation
    if not garden_id or not water_amount_ml or not duration_seconds:
        flash("Garden, water amount, and duration are required.", "error")
        return redirect(url_for("water_now"))

    # Verify the garden belongs to the user and get pump_id
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT garden_id FROM gardens WHERE garden_id = %s AND user_id = %s",
            (garden_id, session["user_id"]),
        )
        if not cur.fetchone():
            flash("Invalid garden selection.", "error")
            return redirect(url_for("water_now"))

        # Convert to appropriate types
        try:
            water_amount_ml = float(water_amount_ml)
            fertilizer_ratio = float(fertilizer_ratio) if fertilizer_ratio else 0.0
            duration_seconds = int(duration_seconds)
        except ValueError:
            flash("Invalid input values.", "error")
            return redirect(url_for("water_now"))

        # Get an active pump for this garden
        cur.execute(
            "SELECT pump_id FROM pumps WHERE garden_id = %s AND status = 'active' LIMIT 1",
            (garden_id,),
        )
        pump_row = cur.fetchone()
        if not pump_row:
            flash("No active pump found for this garden.", "error")
            return redirect(url_for("water_now"))

        pump_id = pump_row["pump_id"]
        fertilizer_amount_ml = fertilizer_ratio * water_amount_ml

        # Log the irrigation event
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO irrigation_events 
            (garden_id, pump_id, event_type, water_amount_ml, fertilizer_amount_ml, fertilizer_ratio, duration_seconds, triggered_by, started_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (garden_id, pump_id, "manual", water_amount_ml, fertilizer_amount_ml, fertilizer_ratio, duration_seconds, "manual", datetime.now()),
        )
        conn.commit()
        flash("Watering request logged successfully.", "success")
        return redirect(url_for("dashboard", garden_id=garden_id))

    except mariadb.Error as e:
        flash(f"Database error: {e}", "error")
        return redirect(url_for("water_now"))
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
    
def get_schedules_to_run():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    now = datetime.now()
    thirty_min_ago = (now - timedelta(minutes=30)).time()
    current_time = now.time()
    
    query = """
    SELECT s.schedule_id, s.garden_id, s.mode, s.start_time, s.frequency, s.fertilizer_ratio, s.enabled, g.pi_device_id
    FROM schedules s
    JOIN gardens g ON s.garden_id = g.garden_id
    WHERE s.enabled = TRUE AND s.start_time BETWEEN %s AND %s
    """
    cur.execute(query, (thirty_min_ago, current_time))
    schedules = cur.fetchall()
    conn.close()
    return schedules

def calculate_irrigation_details(schedule):
    # Placeholder values that we will need to change by having either the agent, set schedule, or manual schedule choose and put into the DB.
    water_amount_ml = 500.0 
    fertilizer_amount_ml = schedule['fertilizer_ratio'] * water_amount_ml
    return duration_seconds, water_amount_ml, fertilizer_amount_ml

def log_irrigation_event(garden_id, pump_id, schedule_id, event_type, water_amount_ml, fertilizer_amount_ml, fertilizer_ratio, duration_seconds, triggered_by):
    conn = get_db_connection()
    cur = conn.cursor()
    query = """
    INSERT INTO irrigation_events (garden_id, pump_id, schedule_id, event_type, water_amount_ml, fertilizer_amount_ml, fertilizer_ratio, duration_seconds, triggered_by, started_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    started_at = datetime.now()
    cur.execute(query, (garden_id, pump_id, schedule_id, event_type, water_amount_ml, fertilizer_amount_ml, fertilizer_ratio, duration_seconds, triggered_by, started_at))
    conn.commit()
    conn.close()

def check_and_trigger_schedules():
    schedules = get_schedules_to_run()
    for schedule in schedules:
        pi_device_id = schedule['pi_device_id']
        if not pi_device_id:
            continue  # Skips if there is no Pi device ID
        
        # Query pump_id for the garden (assume first active pump)
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT pump_id FROM pumps WHERE garden_id = %s AND status = 'active' LIMIT 1", (schedule['garden_id'],))
        pump_row = cur.fetchone()
        conn.close()
        if not pump_row:
            continue  # No pump available
        pump_id = pump_row['pump_id']
        
        duration_seconds, water_amount_ml, fertilizer_amount_ml = calculate_irrigation_details(schedule)
        
        # Send MQTT signal to Pi to start irrigation
        payload = json.dumps({
            'pi_device_id': pi_device_id,
            'command': 'irrigate',
            'pump_id': pump_id,
            'duration_seconds': duration_seconds,
            'water_amount_ml': water_amount_ml,
            'fertilizer_amount_ml': fertilizer_amount_ml,
            'fertilizer_ratio': schedule['fertilizer_ratio']
        })
        client.publish("plantpilot/commands", payload)
        
        # Log the event (assuming trigger is successful)
        log_irrigation_event(
            schedule['garden_id'], pump_id, schedule['schedule_id'], 'scheduled',
            water_amount_ml, fertilizer_amount_ml, schedule['fertilizer_ratio'], duration_seconds, 'schedule'
        )

if __name__ == "__main__":
    run_startup_migrations()
    load_device_mapping()
    threading.Thread(target=mqtt_loop, daemon=True).start()
    # Scheduler to check and trigger schedules every 30 minutes
    scheduler = BackgroundScheduler()
    scheduler.add_job(check_and_trigger_schedules, 'interval', minutes=30)
    scheduler.start()
    app.run(host="0.0.0.0", port=5000, debug=True)