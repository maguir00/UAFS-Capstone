CREATE DATABASE IF NOT EXISTS smart_irrigation;
USE smart_irrigation;

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'user',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_settings (
    setting_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    preferred_units VARCHAR(20) DEFAULT 'imperial',
    plant_type_profile VARCHAR(100),
    watering_sensitivity VARCHAR(50),
    email_alerts BOOLEAN DEFAULT TRUE,
    sms_alerts BOOLEAN DEFAULT FALSE,
    CONSTRAINT fk_user_settings_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS gardens (
    garden_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    garden_name VARCHAR(100) NOT NULL,
    crop_type VARCHAR(100),
    location VARCHAR(150),
    pi_device_id VARCHAR(100),
    dashboard_uid VARCHAR(50),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_gardens_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sensors (
    sensor_id INT AUTO_INCREMENT PRIMARY KEY,
    garden_id INT NOT NULL,
    sensor_type VARCHAR(50) NOT NULL,
    unit VARCHAR(20),
    status VARCHAR(30) DEFAULT 'active',
    CONSTRAINT fk_sensors_garden
        FOREIGN KEY (garden_id) REFERENCES gardens(garden_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sensor_readings (
    reading_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    sensor_id INT NOT NULL,
    dashboard_id INT,
    panel_id INT,
    value DECIMAL(10,2) NOT NULL,
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_sensor_readings_sensor
        FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pumps (
    pump_id INT AUTO_INCREMENT PRIMARY KEY,
    garden_id INT NOT NULL,
    pump_name VARCHAR(100) NOT NULL,
    liquid_type VARCHAR(50) NOT NULL,
    status VARCHAR(30) DEFAULT 'active',
    CONSTRAINT fk_pumps_garden
        FOREIGN KEY (garden_id) REFERENCES gardens(garden_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schedules (
    schedule_id INT AUTO_INCREMENT PRIMARY KEY,
    garden_id INT NOT NULL,
    mode VARCHAR(30) NOT NULL,
    start_time TIME NOT NULL,
    frequency VARCHAR(50) NOT NULL,
    fertilizer_ratio DECIMAL(5,2) DEFAULT 0.00,
    enabled BOOLEAN DEFAULT TRUE,
    CONSTRAINT fk_schedules_garden
        FOREIGN KEY (garden_id) REFERENCES gardens(garden_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_decisions (
    decision_id INT AUTO_INCREMENT PRIMARY KEY,
    garden_id INT NOT NULL,
    input_data JSON,
    output_data JSON,
    reasoning TEXT,
    confidence DECIMAL(5,2),
    decided_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_agent_decisions_garden
        FOREIGN KEY (garden_id) REFERENCES gardens(garden_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS irrigation_events (
    event_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    garden_id INT NOT NULL,
    pump_id INT NOT NULL,
    schedule_id INT NULL,
    agent_decision_id INT NULL,
    event_type VARCHAR(50) NOT NULL,
    reason TEXT,
    water_amount_ml DECIMAL(10,2) DEFAULT 0.00,
    fertilizer_amount_ml DECIMAL(10,2) DEFAULT 0.00,
    fertilizer_ratio DECIMAL(5,2) DEFAULT 0.00,
    duration_seconds INT NOT NULL,
    triggered_by VARCHAR(30) NOT NULL,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ended_at DATETIME NULL,
    CONSTRAINT fk_irrigation_events_garden
        FOREIGN KEY (garden_id) REFERENCES gardens(garden_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_irrigation_events_pump
        FOREIGN KEY (pump_id) REFERENCES pumps(pump_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_irrigation_events_schedule
        FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_irrigation_events_decision
        FOREIGN KEY (agent_decision_id) REFERENCES agent_decisions(decision_id)
        ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_sensor_time
    ON sensor_readings(sensor_id, recorded_at);

CREATE INDEX IF NOT EXISTS idx_irrigation_events_garden_time
    ON irrigation_events(garden_id, started_at);

CREATE INDEX IF NOT EXISTS idx_agent_decisions_garden_time
    ON agent_decisions(garden_id, decided_at);

-- Add pi_device_id column if it doesn't exist (for existing databases)
ALTER TABLE gardens ADD COLUMN IF NOT EXISTS pi_device_id VARCHAR(100);

-- Add crop_type column if it doesn't exist (for existing databases)
ALTER TABLE gardens ADD COLUMN IF NOT EXISTS crop_type VARCHAR(100);

-- Add dashboard_uid column if it doesn't exist (for existing databases)
ALTER TABLE gardens ADD COLUMN IF NOT EXISTS dashboard_uid VARCHAR(50);

-- Add reason column if it doesn't exist (for existing databases)
ALTER TABLE irrigation_events ADD COLUMN IF NOT EXISTS reason TEXT;