
const today = new Date(2026, 2, 16);
let currentMonth = today.getMonth();
let currentYear = today.getFullYear();

const eventData = {
  '2026-03-02': { type: 'water', label: 'Watering', text: 'Morning watering for the main beds.' },
  '2026-03-03': { type: 'feed', label: 'Fertilizer', text: 'Added nutrients to support early growth.' },
  '2026-03-05': { type: 'water', label: 'Watering', text: 'Automatic watering cycle completed.' },
  '2026-03-08': { type: 'water', label: 'Watering', text: 'Watered herb section and tomatoes.' },
  '2026-03-11': { type: 'water', label: 'Watering', text: 'Scheduled watering for all raised beds.' },
  '2026-03-12': { type: 'task', label: 'Rain Skip', text: 'Watering was skipped because of rainfall overnight.' },
  '2026-03-13': { type: 'water', label: 'Watering', text: 'Morning watering completed successfully.' },
  '2026-03-14': { type: 'water', label: 'Manual Watering', text: 'Extra manual watering added during the evening.' },
  '2026-03-15': { type: 'water', label: 'Auto Water', text: 'System watered plants after low moisture was detected.' },
  '2026-03-16': { type: 'today', label: 'Today', text: 'Review the garden dashboard, check soil readings, and confirm this week’s watering plan.' },
  '2026-03-17': { type: 'water', label: 'Watering Cycle', text: 'Scheduled watering for raised beds and herb section at 7:00 AM.' },
  '2026-03-19': { type: 'feed', label: 'Fertilizer', text: 'Add a balanced fertilizer mix to support crop growth.' },
  '2026-03-20': { type: 'task', label: 'Weather Log', text: 'Record rainfall, temperature, and humidity for the week.' },
  '2026-03-21': { type: 'task', label: 'Harvest Check', text: 'Check crop readiness and inspect leaf health.' },
  '2026-03-26': { type: 'task', label: 'Soil Inspection', text: 'Review moisture, pH, and nutrient levels in all garden zones.' },
  '2026-03-29': { type: 'water', label: 'Watering', text: 'Deep watering day for larger plants.' },
  '2026-03-30': { type: 'task', label: 'Growth Log', text: 'Write down plant height and new growth notes.' },
  '2026-03-31': { type: 'task', label: 'Monthly Review', text: 'Summarize the month and compare changes in soil and watering data.' },
  '2026-04-02': { type: 'water', label: 'Watering', text: 'Start the month with a regular watering cycle.' },
  '2026-04-05': { type: 'feed', label: 'Fertilizer', text: 'Apply compost and nutrients to the beds.' },
  '2026-04-09': { type: 'task', label: 'Soil Test', text: 'Collect updated soil readings for moisture and pH.' }
};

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
    const dateKey = formatKey(year, month, day);
    const event = eventData[dateKey];
    const cell = document.createElement('button');
    cell.type = 'button';
    cell.className = 'calendar-day';

    if (event?.type === 'water') cell.classList.add('water');
    if (event?.type === 'feed') cell.classList.add('feed');
    if (year === today.getFullYear() && month === today.getMonth() && day === today.getDate()) cell.classList.add('today');
    if (new Date(year, month, day) < new Date(today.getFullYear(), today.getMonth(), today.getDate())) cell.classList.add('past');

    cell.innerHTML = `<span>${day}</span><small>${event ? event.label : 'No task'}</small>`;
    cell.addEventListener('click', () => showDayDetails(year, month, day));
    grid.appendChild(cell);
  }
}

function showDayDetails(year, month, day) {
  const key = formatKey(year, month, day);
  const event = eventData[key] || { label: 'No Task', text: 'No garden task is scheduled for this day yet.', type: 'task' };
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

  renderCalendar(currentMonth, currentYear);
  showDayDetails(today.getFullYear(), today.getMonth(), today.getDate());
});
