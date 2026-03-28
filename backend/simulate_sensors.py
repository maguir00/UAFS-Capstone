import json
import random
import time
import os
import paho.mqtt.client as mqtt

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "plantpilot/sensors")

client = mqtt.Client()

def connect():
    client.connect(MQTT_HOST, MQTT_PORT, 60)

def generate_sensor_data():
    return {
        "soil_moisture": round(random.uniform(25.0, 80.0), 2),
        "temperature": round(random.uniform(60.0, 95.0), 2),   # Fahrenheit
        "humidity": round(random.uniform(30.0, 90.0), 2),
        "nitrogen": round(random.uniform(10.0, 80.0), 2),
        "phosphorus": round(random.uniform(10.0, 80.0), 2),
        "potassium": round(random.uniform(10.0, 80.0), 2),
        "timestamp": int(time.time())
    }

def main():
    connect()
    print(f"Publishing simulated sensor data to {MQTT_HOST}:{MQTT_PORT} on {MQTT_TOPIC}")

    while True:
        payload = generate_sensor_data()
        client.publish(MQTT_TOPIC, json.dumps(payload))
        print("Published:", payload)
        time.sleep(5)

if __name__ == "__main__":
    main()