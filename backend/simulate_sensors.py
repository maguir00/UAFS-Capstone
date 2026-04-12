import json
import random
import time
import os
import threading
import paho.mqtt.client as mqtt

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "plantpilot/sensors")

# List of Pi devices to simulate
# Each device has a unique identifier and can be linked to different gardens
PI_DEVICES = [
    {
        "device_id": "pi_garden_01",
        "name": "Backyard Garden",
        "soil_moisture_base": 55.0,
        "temperature_base": 72.0,
        "humidity_base": 60.0,
        "nitrogen_base": 45.0,
        "phosphorus_base": 38.0,
        "potassium_base": 52.0,
    },
    {
        "device_id": "pi_garden_02",
        "name": "Front Garden",
        "soil_moisture_base": 45.0,
        "temperature_base": 68.0,
        "humidity_base": 45.0,
        "nitrogen_base": 35.0,
        "phosphorus_base": 42.0,
        "potassium_base": 48.0,
    },
    {
        "device_id": "pi_garden_03",
        "name": "Indoor Plants",
        "soil_moisture_base": 65.0,
        "temperature_base": 75.0,
        "humidity_base": 50.0,
        "nitrogen_base": 55.0,
        "phosphorus_base": 48.0,
        "potassium_base": 58.0,
    },
]

client = mqtt.Client()


def connect():
    client.connect(MQTT_HOST, MQTT_PORT, 60)


def generate_sensor_data_for_device(device):
    """Generate realistic sensor data for a specific Pi device."""
    # Add some variation to the base values
    variation = lambda base, range_val: round(base + random.uniform(-range_val, range_val), 2)
    
    return {
        "device_id": device["device_id"],
        "soil_moisture": variation(device["soil_moisture_base"], 15.0),
        "temperature": variation(device["temperature_base"], 8.0),    # Fahrenheit
        "humidity": variation(device["humidity_base"], 20.0),
        "nitrogen": variation(device["nitrogen_base"], 12.0),
        "phosphorus": variation(device["phosphorus_base"], 12.0),
        "potassium": variation(device["potassium_base"], 12.0),
        "timestamp": int(time.time())
    }


def publish_device_data(device):
    """Publish sensor data for a single device continuously."""
    print(f"[{device['device_id']}] Publishing to {MQTT_HOST}:{MQTT_PORT} on {MQTT_TOPIC}")
    
    while True:
        payload = generate_sensor_data_for_device(device)
        client.publish(MQTT_TOPIC, json.dumps(payload))
        print(f"[{device['device_id']}] {device['name']}: soil_moisture={payload['soil_moisture']}%, "
              f"temperature={payload['temperature']}°F, humidity={payload['humidity']}%, "
              f"nitrogen={payload['nitrogen']}, phosphorus={payload['phosphorus']}, potassium={payload['potassium']}")
        time.sleep(5)


def main():
    connect()
    print(f"Starting simulation of {len(PI_DEVICES)} Pi devices...")
    print(f"MQTT Server: {MQTT_HOST}:{MQTT_PORT}")
    print(f"MQTT Topic: {MQTT_TOPIC}")
    print(f"\nDevices:")
    for device in PI_DEVICES:
        print(f"  - {device['device_id']}: {device['name']}")
    print("\nTo link these Pi devices to your gardens:")
    print("  1. Create a garden on the web interface")
    print("  2. Enter one of the device IDs above (e.g., pi_garden_01)")
    print("  3. Sensor data will automatically appear in your dashboard\n")

    # Starts a thread for each Pi device
    threads = []
    for device in PI_DEVICES:
        thread = threading.Thread(target=publish_device_data, args=(device,), daemon=True)
        thread.start()
        threads.append(thread)
        time.sleep(0.5)  # This staggers the startup slightly

    # Keep the main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down simulator...")
        client.disconnect()


if __name__ == "__main__":
    main()