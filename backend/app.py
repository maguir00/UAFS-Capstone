from flask import Flask, render_template_string, jsonify
from prometheus_client import Gauge, generate_latest, CONTENT_TYPE_LATEST
import paho.mqtt.client as mqtt
import json
import os
import threading
import time

app = Flask(__name__)

MQTT_HOST = os.getenv("MQTT_HOST", "mqtt-broker")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "plantpilot/sensors")

latest_data = {
    "soil_moisture": 0.0,
    "temperature": 0.0,
    "humidity": 0.0,
    "timestamp": 0
}

soil_moisture_gauge = Gauge("soil_moisture_percent", "Soil moisture percentage")
temperature_gauge = Gauge("temperature_fahrenheit", "Temperature in Fahrenheit")
humidity_gauge = Gauge("humidity_percent", "Humidity percentage")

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

@app.route("/")
def home():
    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>PlantPilot Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 2rem; }
            .card { border: 1px solid #ccc; padding: 1rem; margin-bottom: 1rem; border-radius: 8px; }
            iframe { width: 100%; height: 600px; border: none; }
        </style>
    </head>
    <body>
        <h1>PlantPilot Dashboard</h1>

        <div class="card">
            <h2>Latest Sensor Data</h2>
            <pre id="sensor-data">Loading...</pre>
        </div>

        <div class="card">
            <h2>Grafana Dashboard</h2>
            <iframe 
                src="http://localhost:3000/d-solo/ad6t8ll/capstone?orgId=1&panelId=1&from=now-5m&to=now&refresh=5s&timezone=browser&cb={{ timestamp }}"
                width="100%" 
                height="400" 
                frameborder="0">
            </iframe>
        </div>

        <script>
            async function loadData() {
                const res = await fetch('/api/latest');
                const data = await res.json();
                document.getElementById('sensor-data').textContent =
                    JSON.stringify(data, null, 2);
            }

            loadData();
            setInterval(loadData, 5000);
        </script>
    </body>
    </html>
    """, timestamp=int(time.time()))

@app.route("/api/latest")
def api_latest():
    return jsonify(latest_data)

@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

if __name__ == "__main__":
    threading.Thread(target=mqtt_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=True)