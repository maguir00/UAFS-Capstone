# PlantPilot – Smart Irrigation System

## Command to start the project

```bash
chmod +x setup.sh
./setup.sh
```

WE NEED TO PUT A GENERIC DESCRIPTION HERE

---

# System Overview

The Docker stack contains the following components:

| Component | Purpose |
|----------|--------|
| Mosquitto MQTT Broker | Message bus for sensor data |
| Flask API Server | Backend application handling MQTT messages and API endpoints |
| MariaDB | Database storing irrigation and sensor data |
| Prometheus | Scrapes metrics from Flask |
| Grafana | Visualizes metrics in dashboards |
| Docker Compose | Runs the entire stack |

---

# Architecture

```
Sensor Publisher
        │
        ▼
   MQTT Broker (Mosquitto)
        │
        ▼
   Flask Backend
   ├─ stores readings in MariaDB
   ├─ exposes metrics (/metrics)
   └─ serves web dashboard
        │
        ▼
    Prometheus
        │
        ▼
     Grafana
        │
        ▼
 Embedded in Flask Web UI
```

---

# Project Layout

From the project root (`~/Capstone_Project`):

```
Capstone_Project/
│
├── setup.sh                # Main setup & run script
├── docker-compose.yml      # GENERATED – do not edit manually
├── prometheus.yml          # GENERATED – do not edit manually
├── .env                    # Environment variables for services (Use this for things we want to be secured.)
│
├── config/
│   └── stack_config.py     # Central configuration for services (Use this for general configuration.)
│
├── docker/
│   └── make_yaml.py        # Generates docker-compose.yml & prometheus.yml
│
├── mosquitto/
│   ├── config/
│   │   └── mosquitto.conf  # MQTT broker configuration
│   ├── data/               # Persistent MQTT storage
│   └── log/                # MQTT logs
│
├── database/
│   └── init/
│       ├── schema.sql      # Database schema
│       └── setup_db.sh     # Database initialization script
│
├── backend/
│   ├── app.py              # Flask server (This is just the test script)
│   ├── sensor_simulator.py # Generates random sensor data (This is for testing stuff without hardware)
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Don't change this only change requirements.txt
```

---

# Services

## Flask API

Provides:

- Web interface  
- REST API endpoints  
- Prometheus metrics (`/metrics`)  
- MQTT subscriber for receiving sensor data  
- Database interaction  

Default address:

```
http://localhost:5000
http://localhost:5000/metrics
```

Use `/metrics` to view the scraped metrics.

---

## MariaDB

Stores system data including:

- Users  
- Gardens  
- Sensors  
- Sensor readings  
- Irrigation schedules  
- AI agent decisions  
- Irrigation events  

Port:

```
3306
```

---

## Mosquitto MQTT Broker

Handles sensor message delivery to the flask backend.

Port:

```
1883
```

Example topic:

```
plantpilot/sensors
```

---

## Prometheus

Collects metrics exposed by Flask.

Example metrics:

```
soil_moisture_percent
temperature_fahrenheit
humidity_percent
```

Prometheus UI:

```
http://localhost:9090
http://localhost:9090/targets
```

Use `/targets` to view the targets of web scraping.

---

## Grafana

Visualizes metrics collected by Prometheus.

Dashboards include:

- Soil moisture time series  
- Temperature time series  
- Humidity time series  

Grafana UI:

```
http://localhost:3000
```

### Setup

You must add Prometheus as a datasource by going to **Connections** and searching for **Prometheus**.

Make sure to add the Prometheus URL to the datasource:

```
http://prometheus:9090
```

You can then create a dashboard in the dashboards section using the datasource.

Once you finish the dashboard:

1. Click the **three dots**
2. Click **Share**
3. Select **Embed**
4. Copy the iframe
5. Plug it into your HTML

You might need to configure the iframe for things such as:

- refresh rate
- time range

Default login:

```
username: admin
password: admin
```

There is a script that currently creates a dashboard with three panels in the flask server container. to run it you can use: 

```bash
sudo docker exec -it flask-server python create_dashboard.py
```

---

# Sensor Simulation

The `simulate_sensors` script simulates our sensors using random values.

Example data published to MQTT:

```json
{
  "soil_moisture": 47.2,
  "temperature": 78.1,
  "humidity": 55.4
}
```

Published every few seconds to:

```
plantpilot/sensors
```

---

# Prometheus Metrics

Flask exposes metrics at:

```
http://localhost:5000/metrics
```

Example output:

```
soil_moisture_percent 47.2
temperature_fahrenheit 78.1
humidity_percent 55.4
```

Prometheus scrapes these values automatically.

---

# Starting the System

Run:

```bash
chmod +x setup.sh
./setup.sh
```

## Database Schema Updates for Teammates

- Fresh setup: no extra action required. `setup.sh` runs `database/init/setup_db.sh`, which applies `schema.sql`.
- Existing local DB volume: restart `flask-server` and the app applies safe startup migrations (`ALTER TABLE ... IF NOT EXISTS`) for new columns such as `gardens.crop_type` and `irrigation_events.reason`.
- Optional manual migration (if needed):

```bash
docker compose exec -T mariadb mariadb -uroot -p"$DB_ROOT_PASSWORD" -D "$DB_NAME" -e "ALTER TABLE gardens ADD COLUMN IF NOT EXISTS crop_type VARCHAR(100); ALTER TABLE irrigation_events ADD COLUMN IF NOT EXISTS reason TEXT;"
```

The setup script will:

- Install Docker (if needed)
- Install Python dependencies onto the flask-server container
- Generate `docker-compose.yml`
- Generate `prometheus.yml`
- Create default configuration files if missing
- Start all containers
- Initialize the database

---

# Stopping the System

To stop all services:

```bash
sudo docker compose -f docker-compose.yml down
```

To remove volumes (the data that is stored on the containers) as well:

```bash
sudo docker compose -f docker-compose.yml down -v
```

---

# Starting Sensor Simulator

To start the sensor simulator you either have to download all of the necessary packages or run it in the flask container.
The second option is a lot easier as it already has all of the dependancies in it.

This is the command to run it in the flask container:

```bash
sudo docker exec -it flask-server python simulate_sensors.py
```

---

# Development Notes

## Regenerating configuration

If the configuration changes:

```bash
python3 docker/make_yaml.py
```

or bring down the services and rerun the setup script.

---

## Viewing container logs

```bash
docker logs flask-server
docker logs mariadb
docker logs mqtt-broker
docker logs prometheus
docker logs grafana
```

---

## Viewing running containers

```bash
docker ps -a
```

---

## Checking DB inside container as an admin/root

```bash
sudo docker exec -it mariadb mariadb -u root -p
```

It will prompt for a password. It needs to match DB_ROOT_PASSWORD in .env.

---

## Checking DB inside container as a normal user

```bash
sudo docker exec -it mariadb mariadb -u student -p smart_irrigation
```
This is the command I used. change student to match your DB_USER environment variable in .env and smart_irrigation to match the DB_NAME in the same place.
It will prompt for a password. It needs to match DB_PASSWORD in .env.

---

# Technologies Used

- Python  
- Flask  
- MariaDB  
- Docker  
- Mosquitto MQTT  
- Prometheus  
- Grafana  
- OpenAI API (for decision agent)