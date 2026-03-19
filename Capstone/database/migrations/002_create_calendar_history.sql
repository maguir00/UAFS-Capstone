CREATE TABLE IF NOT EXISTS calendar_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  date DATE NOT NULL,
  soil_moisture INT,
  soil_ph DECIMAL(3, 1),
  soil_nutrients VARCHAR(100),
  watering_notes TEXT,
  weather_high INT,
  weather_low INT,
  weather_humidity INT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_date (date)
);
