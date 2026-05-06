
const today = new Date();
let currentMonth = today.getMonth();
let currentYear = today.getFullYear();

function parseCalendarEvents() {
  const payloadEl = document.getElementById('calendarEventsData');
  if (!payloadEl) return [];

  try {
    const parsed = JSON.parse(payloadEl.textContent || '[]');
    return Array.isArray(parsed) ? parsed : [];
  } catch (_err) {
    return [];
  }
}

function eventDateKey(rawDate) {
  if (!rawDate) return null;
  return String(rawDate).split('T')[0].split(' ')[0] || null;
}

function eventType(event) {
  const fertilizerAmount = Number(event.fertilizer_amount_ml || 0);
  const fertilizerRatio = Number(event.fertilizer_ratio || 0);
  return fertilizerAmount > 0 || fertilizerRatio > 0 ? 'feed' : 'water';
}

function eventLabel(event) {
  const base = event.event_type ? String(event.event_type).replaceAll('_', ' ') : 'Watering';
  return base
    .split(' ')
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}

function eventSummary(event) {
  const duration = Number(event.duration_seconds || 0);
  const water = Number(event.water_amount_ml || 0);
  const fertilizer = Number(event.fertilizer_amount_ml || 0);
  const by = event.triggered_by ? String(event.triggered_by).replaceAll('_', ' ') : 'system';
  const reason = event.reason ? String(event.reason).trim() : '';
  const parts = [];

  if (duration > 0) parts.push(`Duration ${duration}s`);
  if (water > 0) parts.push(`Water ${water} ml`);
  if (fertilizer > 0) parts.push(`Fertilizer ${fertilizer} ml`);
  parts.push(`Triggered by ${by}`);
  if (reason) parts.push(`Reason: ${reason}`);

  return parts.join(' • ');
}

const rawEvents = parseCalendarEvents();
const eventsByDate = rawEvents.reduce((acc, event) => {
  const key = eventDateKey(event.started_at);
  if (!key) return acc;

  if (!acc[key]) acc[key] = [];
  acc[key].push(event);
  return acc;
}, {});

Object.values(eventsByDate).forEach((items) => {
  items.sort((a, b) => String(a.started_at).localeCompare(String(b.started_at)));
});

function getDayData(year, month, day) {
  const key = formatKey(year, month, day);
  const events = eventsByDate[key] || [];
  if (!events.length) {
    return {
      type: 'task',
      label: 'No Task',
      text: 'No garden task is scheduled for this day yet.',
      events: []
    };
  }

  const first = events[0];
  const type = eventType(first);
  const label = events.length === 1 ? eventLabel(first) : `${events.length} Events`;
  const text = events.length === 1
    ? eventSummary(first)
    : events.map((event) => {
      const time = new Date(event.started_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
      const reason = event.reason ? ` (${event.reason})` : '';
      return `${eventLabel(event)} at ${time}${reason}`;
    }).join(' • ');

  return { type, label, text, events };
}

function renderUpcomingTasks() {
  const list = document.getElementById('upcomingTasksList');
  if (!list) return;

  const now = new Date();
  const upcoming = rawEvents
    .filter((event) => event.started_at && new Date(event.started_at) >= now)
    .sort((a, b) => String(a.started_at).localeCompare(String(b.started_at)))
    .slice(0, 5);

  if (!upcoming.length) {
    list.innerHTML = '<p class="muted-text mb-0">No upcoming watering events found.</p>';
    return;
  }

  list.innerHTML = upcoming
    .map((event, index) => {
      const when = new Date(event.started_at).toLocaleString('en-US', {
        month: 'long',
        day: 'numeric',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit'
      });
      const trailingClass = index === upcoming.length - 1 ? ' mb-0' : '';
      const reasonMarkup = event.reason
        ? `<span class="reason-pill">Reason: ${event.reason}</span>`
        : '';
      return `
        <div class="timeline-item${trailingClass}">
          <h6>${eventLabel(event)}</h6>
          <small>${when}</small>
          <p>${eventSummary(event)}</p>
          ${reasonMarkup}
        </div>
      `;
    })
    .join('');
}

function formatKey(year, month, day) {
  const m = String(month + 1).padStart(2, '0');
  const d = String(day).padStart(2, '0');
  return `${year}-${m}-${d}`;
}

function renderCalendar(month, year) {
  const grid = document.getElementById('calendarGrid');
  const label = document.getElementById('calendarMonthLabel');
  if (!grid || !label) return;

  const monthName = new Date(year, month).toLocaleString('en-US', { month: 'long', year: 'numeric' });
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
    const event = getDayData(year, month, day);
    const cell = document.createElement('button');
    cell.type = 'button';
    cell.className = 'calendar-day';

    if (event.events.length && event.type === 'water') cell.classList.add('water');
    if (event.events.length && event.type === 'feed') cell.classList.add('feed');
    if (year === today.getFullYear() && month === today.getMonth() && day === today.getDate()) cell.classList.add('today');
    if (new Date(year, month, day) < new Date(today.getFullYear(), today.getMonth(), today.getDate())) cell.classList.add('past');

    cell.innerHTML = `<span>${day}</span><small>${event.label}</small>`;
    cell.addEventListener('click', () => showDayDetails(year, month, day));
    grid.appendChild(cell);
  }
}

function showDayDetails(year, month, day) {
  const event = getDayData(year, month, day);
  const selectedDate = new Date(year, month, day).toLocaleDateString('en-US', {
    month: 'long',
    day: 'numeric',
    year: 'numeric'
  });

  const dateLabel = document.getElementById('selectedDateLabel');
  const typeLabel = document.getElementById('selectedTypeLabel');
  const taskText = document.getElementById('selectedTaskText');

  if (dateLabel) dateLabel.textContent = selectedDate;
  if (typeLabel) typeLabel.textContent = event.label;
  if (taskText) taskText.textContent = event.text;
}

document.addEventListener('DOMContentLoaded', () => {
  const prevBtn = document.getElementById('prevMonthBtn');
  const nextBtn = document.getElementById('nextMonthBtn');
  const todayBtn = document.getElementById('todayBtn');
  const generateBtn = document.getElementById('generateScheduleBtn');
  const gardenSelect = document.getElementById('gardenSelect');
  const generatorStatus = document.getElementById('generatorStatus');

  function selectedGardenId() {
    if (!gardenSelect || !gardenSelect.value) return null;
    const parsed = Number(gardenSelect.value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  if (gardenSelect) {
    const handleGardenSelect = () => {
      const gardenId = selectedGardenId();
      const target = gardenId ? `/calendar?garden_id=${gardenId}` : '/calendar';
      window.location.href = target;
    };

    gardenSelect.addEventListener('change', handleGardenSelect);
    gardenSelect.addEventListener('input', handleGardenSelect);
  }

  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      currentMonth--;
      if (currentMonth < 0) {
        currentMonth = 11;
        currentYear--;
      }
      renderCalendar(currentMonth, currentYear);
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      currentMonth++;
      if (currentMonth > 11) {
        currentMonth = 0;
        currentYear++;
      }
      renderCalendar(currentMonth, currentYear);
    });
  }

  if (todayBtn) {
    todayBtn.addEventListener('click', () => {
      currentMonth = today.getMonth();
      currentYear = today.getFullYear();
      renderCalendar(currentMonth, currentYear);
      showDayDetails(today.getFullYear(), today.getMonth(), today.getDate());
    });
  }

  if (generateBtn) {
    generateBtn.addEventListener('click', async () => {
      const originalLabel = generateBtn.textContent;
      generateBtn.disabled = true;
      generateBtn.textContent = 'Generating...';
      if (generatorStatus) generatorStatus.textContent = 'Running smart generator...';

      try {
        const response = await fetch('/api/calendar/generate-schedule', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ garden_id: selectedGardenId() }),
          credentials: 'same-origin'
        });

        const payload = await response.json();
        if (!response.ok || !payload.ok) {
          const message = payload && payload.error ? payload.error : 'Failed to generate schedule.';
          throw new Error(message);
        }

        if (generatorStatus) {
          generatorStatus.textContent = `Generated ${payload.event_count} events for garden ${payload.garden_id}. Refreshing calendar...`;
        }
        window.location.reload();
      } catch (error) {
        if (generatorStatus) {
          generatorStatus.textContent = error instanceof Error ? error.message : 'Generator failed.';
        }
      } finally {
        generateBtn.disabled = false;
        generateBtn.textContent = originalLabel;
      }
    });
  }

  renderCalendar(currentMonth, currentYear);
  renderUpcomingTasks();
  showDayDetails(today.getFullYear(), today.getMonth(), today.getDate());
});
