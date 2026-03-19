INSERT INTO calendar_events (date, event_type, label, text) VALUES
('2026-03-17', 'water', 'Watering', 'Scheduled watering for raised beds and herb section.'),
('2026-03-19', 'feed', 'Fertilizer', 'Add a balanced fertilizer mix to support crop growth.'),
('2026-03-20', 'weather', 'Weather Log', 'Record rainfall, temperature, and humidity for the week.'),
('2026-03-21', 'soil', 'Soil Check', 'Check moisture, pH, and nutrient levels.'),
('2026-03-26', 'task', 'Inspection', 'Review overall garden health and inspect leaves.'),
('2026-04-02', 'water', 'Watering', 'Start the month with a regular watering cycle.'),
('2026-04-05', 'feed', 'Fertilizer', 'Apply compost and nutrients to the beds.');

INSERT INTO calendar_history (date, soil_moisture, soil_ph, soil_nutrients, watering_notes, weather_high, weather_low, weather_humidity) VALUES
('2026-03-17', 31, 6.4, 'Moderate', 'Scheduled watering planned for 7:00 AM.', 74, 56, 50),
('2026-03-19', 39, 6.5, 'Good', 'No watering scheduled this day.', 75, 57, 48),
('2026-03-20', 37, 6.6, 'Good', 'Light irrigation the previous evening.', 72, 54, 61),
('2026-03-21', 35, 6.5, 'Moderate', 'No watering recorded yet.', 71, 53, 55);
