// js/calendar.js - Calendar logic and rendering

class Calendar {
    constructor() {
        this.today = new Date();
        this.currentMonth = this.today.getMonth();
        this.currentYear = this.today.getFullYear();
        this.selectedDateKey = this.formatKey(
            this.today.getFullYear(),
            this.today.getMonth(),
            this.today.getDate()
        );
        this.events = {};
        this.historyData = {};
    }

    async loadData() {
        // Load all events from database
        const allEvents = await apiService.getEvents();
        this.events = {};
        allEvents.forEach(event => {
            this.events[event.date] = {
                type: event.event_type,
                label: event.label,
                text: event.text,
                id: event.id
            };
        });

        // Load all history from database
        const allHistory = await apiService.getHistory();
        this.historyData = {};
        allHistory.forEach(history => {
            this.historyData[history.date] = history;
        });
    }

    formatKey(year, month, day) {
        const m = String(month + 1).padStart(2, '0');
        const d = String(day).padStart(2, '0');
        return `${year}-${m}-${d}`;
    }

    formatDateLabel(key) {
        const [year, month, day] = key.split('-').map(Number);
        return new Date(year, month - 1, day).toLocaleDateString('en-US', {
            month: 'long',
            day: 'numeric',
            year: 'numeric'
        });
    }

    async renderCalendar(month, year) {
        const grid = document.getElementById('calendarGrid');
        const label = document.getElementById('calendarMonthLabel');
        const monthName = new Date(year, month).toLocaleString('en-US', {
            month: 'long',
            year: 'numeric'
        });
        label.textContent = monthName;

        grid.innerHTML = `
            <div class="day-name">Sun</div>
            <div class="day-name">Mon</div>
            <div class="day-name">Tue</div>
            <div class="day-name">Wed</div>
            <div class="day-name">Thu</div>
            <div class="day-name">Fri</div>
            <div class="day-name">Sat</div>
        `;

        const firstDay = new Date(year, month, 1).getDay();
        const daysInMonth = new Date(year, month + 1, 0).getDate();

        for (let i = 0; i < firstDay; i++) {
            const blank = document.createElement('div');
            blank.className = 'calendar-day';
            blank.style.visibility = 'hidden';
            grid.appendChild(blank);
        }

        for (let day = 1; day <= daysInMonth; day++) {
            const dateKey = this.formatKey(year, month, day);
            const event = this.events[dateKey];
            const cell = document.createElement('button');
            cell.type = 'button';
            cell.className = 'calendar-day';

            if (event?.type) {
                if (['water', 'feed', 'weather', 'soil'].includes(event.type)) {
                    cell.classList.add(event.type);
                }
            }
            if (dateKey === this.selectedDateKey) cell.classList.add('selected');
            if (year === this.today.getFullYear() &&
                month === this.today.getMonth() &&
                day === this.today.getDate()) {
                cell.classList.add('today');
            }
            if (new Date(year, month, day) < new Date(this.today.getFullYear(), this.today.getMonth(), this.today.getDate())) {
                cell.classList.add('past');
            }

            cell.innerHTML = `<span>${day}</span><small>${event ? event.label : 'No task'}</small>`;
            cell.addEventListener('click', () => {
                this.selectedDateKey = dateKey;
                this.showDayDetails(dateKey);
                this.renderCalendar(this.currentMonth, this.currentYear);
            });
            grid.appendChild(cell);
        }
    }

    async showDayDetails(dateKey) {
        const event = this.events[dateKey] || {
            label: 'No Task',
            text: 'No garden task is scheduled for this day yet.',
            type: 'task'
        };
        document.getElementById('selectedDateLabel').textContent = this.formatDateLabel(dateKey);
        document.getElementById('selectedTypeLabel').textContent = event.label;
        document.getElementById('selectedTaskText').textContent = event.text;
        this.renderHistoryData(dateKey, event);
        document.getElementById('eventDate').value = dateKey;
    }

    renderHistoryData(dateKey, event) {
        const details = this.historyData[dateKey];
        const container = document.getElementById('historyDetailsContainer');

        if (details) {
            const soilText = `Moisture: ${details.soil_moisture}% | pH: ${details.soil_ph} | Nutrients: ${details.soil_nutrients}`;
            const wateringText = details.watering_notes || 'No watering recorded yet.';
            const weatherText = `High: ${details.weather_high}°F | Low: ${details.weather_low}°F | Humidity: ${details.weather_humidity}%`;

            container.innerHTML = `
                <div class="history-box">
                    <h6>Soil Data</h6>
                    <p class="mb-0 muted-text">${soilText}</p>
                </div>
                <div class="history-box">
                    <h6>Watering</h6>
                    <p class="mb-0 muted-text">${wateringText}</p>
                </div>
                <div class="history-box">
                    <h6>Weather</h6>
                    <p class="mb-0 muted-text">${weatherText}</p>
                </div>
            `;
        } else {
            container.innerHTML = `
                <div class="history-box">
                    <h6>Linked History</h6>
                    <p class="mb-0 muted-text">No saved soil, watering, or weather history exists for this day yet. Current event: ${event.label}.</p>
                </div>
            `;
        }
    }

    async renderUpcomingEvents() {
        const list = document.getElementById('upcomingTasksList');
        const upcoming = Object.keys(this.events)
            .sort()
            .filter(key => new Date(key) >= new Date(new Date().toDateString()))
            .slice(0, 5);

        if (upcoming.length === 0) {
            list.innerHTML = '<p class="muted-text mb-0">No upcoming events yet.</p>';
            return;
        }

        list.innerHTML = upcoming.map((key, index) => {
            const item = this.events[key];
            return `
                <div class="timeline-item ${index === upcoming.length - 1 ? 'mb-0' : ''}">
                    <h6>${item.label}</h6>
                    <small>${this.formatDateLabel(key)}</small>
                    <p>${item.text}</p>
                </div>
            `;
        }).join('');
    }
}

const calendar = new Calendar();
