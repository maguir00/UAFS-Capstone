// js/history.js - History page data loading and rendering from Flask API

class HistoryManager {
    constructor() {
        this.soilData = [];
        this.wateringData = [];
        this.weatherData = [];
    }

    async loadData() {
        try {
            // Load history records from Flask API
            const historyRecords = await apiService.getHistory();
            
            if (!historyRecords || historyRecords.length === 0) {
                this.showNoData();
                return;
            }

            // Sort by date descending (newest first)
            historyRecords.sort((a, b) => new Date(b.date) - new Date(a.date));

            // Process and organize data
            this.soilData = historyRecords
                .filter(r => r.soil_moisture !== null)
                .map(record => ({
                    date: record.date,
                    moisture: record.soil_moisture,
                    ph: record.soil_ph,
                    nutrients: record.soil_nutrients,
                    condition: this.getCondition(record.soil_moisture)
                }));

            this.wateringData = historyRecords
                .filter(r => r.watering_notes)
                .map(record => ({
                    date: record.date,
                    notes: record.watering_notes
                }));

            this.weatherData = historyRecords
                .filter(r => r.weather_high !== null)
                .map(record => ({
                    date: record.date,
                    high: record.weather_high,
                    low: record.weather_low,
                    humidity: record.weather_humidity,
                    notes: `Sunny conditions`
                }));

            this.renderSoilData();
            this.renderWateringData();
            this.renderWeatherData();
            this.updateStats();
        } catch (error) {
            console.error('Error loading history data:', error);
            this.showError();
        }
    }

    getCondition(moisture) {
        if (moisture < 20) return 'Needs Care';
        if (moisture < 35) return 'Drying';
        if (moisture > 70) return 'Wet';
        return 'Healthy';
    }

    getConditionBadgeClass(condition) {
        const classes = {
            'Needs Care': 'text-bg-danger',
            'Drying': 'text-bg-warning',
            'Wet': 'text-bg-info',
            'Healthy': 'text-bg-success'
        };
        return classes[condition] || 'text-bg-secondary';
    }

    formatDate(dateString) {
        const date = new Date(dateString + 'T00:00:00');
        return date.toLocaleDateString('en-US', {
            month: 'long',
            day: 'numeric',
            year: 'numeric'
        });
    }

    formatTime(dateString) {
        const date = new Date(dateString + 'T00:00:00');
        return date.toLocaleTimeString('en-US', {
            hour: 'numeric',
            minute: '2-digit',
            hour12: true
        });
    }

    renderSoilData() {
        const tbody = document.querySelector('#soilDataTable tbody');
        if (!tbody) return;

        if (this.soilData.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No soil data available</td></tr>';
            return;
        }

        tbody.innerHTML = this.soilData.slice(0, 7).map(data => `
            <tr>
                <td>${this.formatDate(data.date)}</td>
                <td>${data.moisture || '—'}%</td>
                <td>${data.ph || '—'}</td>
                <td>${data.nutrients || '—'}</td>
                <td><span class="badge ${this.getConditionBadgeClass(data.condition)}">${data.condition}</span></td>
            </tr>
        `).join('');
    }

    renderWateringData() {
        const container = document.querySelector('#wateringTimeline');
        if (!container) return;

        if (this.wateringData.length === 0) {
            container.innerHTML = `
                <div class="timeline-item">
                    <h6>No watering records yet</h6>
                    <p class="text-muted">Watering activities will appear here as they are logged.</p>
                </div>
            `;
            return;
        }

        container.innerHTML = this.wateringData.slice(0, 5).map((data, index) => `
            <div class="timeline-item ${index === this.wateringData.length - 1 ? 'mb-0' : ''}">
                <h6>Watering Activity</h6>
                <small>${this.formatDate(data.date)}</small>
                <p>${data.notes}</p>
            </div>
        `).join('');
    }

    renderWeatherData() {
        const tbody = document.querySelector('#weatherDataTable tbody');
        if (!tbody) return;

        if (this.weatherData.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No weather data available</td></tr>';
            return;
        }

        tbody.innerHTML = this.weatherData.slice(0, 5).map(data => `
            <tr>
                <td>${this.formatDate(data.date)}</td>
                <td>${data.high || '—'}°F / ${data.low || '—'}°F</td>
                <td>—</td>
                <td>${data.humidity || '—'}%</td>
                <td>${data.notes}</td>
            </tr>
        `).join('');
    }

    updateStats() {
        // Update stat boxes with current data from database
        const latestSoil = this.soilData[0];
        const latestWeather = this.weatherData[0];

        document.getElementById('moistureStat').textContent = 
            latestSoil ? latestSoil.moisture + '%' : '—';
        
        document.getElementById('tempStat').textContent = 
            latestWeather ? latestWeather.high + '°F' : '—';
        
        document.getElementById('wateringCountStat').textContent = 
            this.wateringData.length;
        
        document.getElementById('totalDaysStat').textContent = 
            this.soilData.length;
    }

    showNoData() {
        const soilTbody = document.querySelector('#soilDataTable tbody');
        const weatherTbody = document.querySelector('#weatherDataTable tbody');
        const wateringContainer = document.querySelector('#wateringTimeline');

        if (soilTbody) {
            soilTbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No soil data in database</td></tr>';
        }
        if (weatherTbody) {
            weatherTbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No weather data in database</td></tr>';
        }
        if (wateringContainer) {
            wateringContainer.innerHTML = '<div class="timeline-item"><p class="text-muted">No watering records found</p></div>';
        }
    }

    showError() {
        const soilTbody = document.querySelector('#soilDataTable tbody');
        const weatherTbody = document.querySelector('#weatherDataTable tbody');

        if (soilTbody) {
            soilTbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Error loading data</td></tr>';
        }
        if (weatherTbody) {
            weatherTbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Error loading data</td></tr>';
        }
    }
}

const historyManager = new HistoryManager();

document.addEventListener('DOMContentLoaded', () => {
    historyManager.loadData();
});
