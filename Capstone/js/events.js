// js/events.js - Event handlers and user interactions

document.addEventListener('DOMContentLoaded', async function() {
    // Initialize calendar with data from database
    await calendar.loadData();
    await calendar.renderCalendar(calendar.currentMonth, calendar.currentYear);
    await calendar.showDayDetails(calendar.selectedDateKey);
    await calendar.renderUpcomingEvents();

    // Setup event listeners
    setupCalendarNavigation();
    setupEventForm();
});

function setupCalendarNavigation() {
    document.getElementById('prevMonthBtn')?.addEventListener('click', () => {
        calendar.currentMonth--;
        if (calendar.currentMonth < 0) {
            calendar.currentMonth = 11;
            calendar.currentYear--;
        }
        calendar.renderCalendar(calendar.currentMonth, calendar.currentYear);
    });

    document.getElementById('nextMonthBtn')?.addEventListener('click', () => {
        calendar.currentMonth++;
        if (calendar.currentMonth > 11) {
            calendar.currentMonth = 0;
            calendar.currentYear++;
        }
        calendar.renderCalendar(calendar.currentMonth, calendar.currentYear);
    });

    document.getElementById('todayBtn')?.addEventListener('click', () => {
        calendar.currentMonth = calendar.today.getMonth();
        calendar.currentYear = calendar.today.getFullYear();
        calendar.selectedDateKey = calendar.formatKey(
            calendar.today.getFullYear(),
            calendar.today.getMonth(),
            calendar.today.getDate()
        );
        calendar.renderCalendar(calendar.currentMonth, calendar.currentYear);
        calendar.showDayDetails(calendar.selectedDateKey);
    });

    document.getElementById('quickAddBtn')?.addEventListener('click', () => {
        document.getElementById('eventDate').value = calendar.selectedDateKey;
        const modal = new bootstrap.Modal(document.getElementById('addEventModal'));
        modal.show();
    });
}

function setupEventForm() {
    document.getElementById('eventForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const date = document.getElementById('eventDate').value;
        const type = document.getElementById('eventType').value;
        const label = document.getElementById('eventLabel').value.trim();
        const text = document.getElementById('eventText').value.trim();

        // Save to database
        const success = await apiService.createEvent({
            date,
            event_type: type,
            label,
            text
        });

        if (success) {
            // Update local calendar
            calendar.events[date] = { type, label, text, id: success.id };
            calendar.selectedDateKey = date;
            
            const chosenDate = new Date(date + 'T00:00:00');
            calendar.currentMonth = chosenDate.getMonth();
            calendar.currentYear = chosenDate.getFullYear();

            await calendar.renderCalendar(calendar.currentMonth, calendar.currentYear);
            await calendar.showDayDetails(calendar.selectedDateKey);
            await calendar.renderUpcomingEvents();

            document.getElementById('eventForm').reset();
            bootstrap.Modal.getInstance(document.getElementById('addEventModal')).hide();
        } else {
            alert('Failed to save event. Please try again.');
        }
    });
}
