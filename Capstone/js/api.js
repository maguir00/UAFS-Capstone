// js/api.js - API service for database communication (Flask backend)

class ApiService {
    constructor(baseUrl = 'http://localhost:5000/api') {
        this.baseUrl = baseUrl;
    }

    async getEvents(date = null) {
        try {
            const url = date ? `${this.baseUrl}/events?date=${date}` : `${this.baseUrl}/events`;
            const response = await fetch(url);
            const data = await response.json();
            return data.success ? data.data : [];
        } catch (error) {
            console.error('Error fetching events:', error);
            return [];
        }
    }

    async getEvent(id) {
        try {
            const response = await fetch(`${this.baseUrl}/events/${id}`);
            const data = await response.json();
            return data.success ? data.data : null;
        } catch (error) {
            console.error('Error fetching event:', error);
            return null;
        }
    }

    async createEvent(event) {
        try {
            const response = await fetch(`${this.baseUrl}/events`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    date: event.date,
                    event_type: event.type,
                    label: event.label,
                    text: event.text
                })
            });
            const data = await response.json();
            return data.success ? data.data : null;
        } catch (error) {
            console.error('Error creating event:', error);
            return null;
        }
    }

    async updateEvent(id, event) {
        try {
            const response = await fetch(`${this.baseUrl}/events/${id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    date: event.date,
                    event_type: event.type,
                    label: event.label,
                    text: event.text
                })
            });
            const data = await response.json();
            return data.success;
        } catch (error) {
            console.error('Error updating event:', error);
            return false;
        }
    }

    async deleteEvent(id) {
        try {
            const response = await fetch(`${this.baseUrl}/events/${id}`, {
                method: 'DELETE',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();
            return data.success;
        } catch (error) {
            console.error('Error deleting event:', error);
            return false;
        }
    }

    async getHistory(date = null) {
        try {
            const url = date ? `${this.baseUrl}/history?date=${date}` : `${this.baseUrl}/history`;
            const response = await fetch(url);
            const data = await response.json();
            return data.success ? data.data : [];
        } catch (error) {
            console.error('Error fetching history:', error);
            return [];
        }
    }

    async getHistoryRecord(id) {
        try {
            const response = await fetch(`${this.baseUrl}/history/${id}`);
            const data = await response.json();
            return data.success ? data.data : null;
        } catch (error) {
            console.error('Error fetching history record:', error);
            return null;
        }
    }

    async createHistory(history) {
        try {
            const response = await fetch(`${this.baseUrl}/history`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(history)
            });
            const data = await response.json();
            return data.success ? data.data : null;
        } catch (error) {
            console.error('Error creating history:', error);
            return null;
        }
    }

    async updateHistory(id, history) {
        try {
            const response = await fetch(`${this.baseUrl}/history/${id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(history)
            });
            const data = await response.json();
            return data.success;
        } catch (error) {
            console.error('Error updating history:', error);
            return false;
        }
    }

    async deleteHistory(id) {
        try {
            const response = await fetch(`${this.baseUrl}/history/${id}`, {
                method: 'DELETE',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();
            return data.success;
        } catch (error) {
            console.error('Error deleting history:', error);
            return false;
        }
    }
}

const apiService = new ApiService();

