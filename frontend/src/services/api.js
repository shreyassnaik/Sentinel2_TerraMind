const API_BASE = import.meta.env.VITE_API_BASE || '/api';

class ApiClient {
  async request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    
    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(error.detail || `HTTP ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error(`API Error [${endpoint}]:`, error);
      throw error;
    }
  }

  // Health and Info
  async getHealth() {
    return this.request('/health');
  }

  async getClasses() {
    return this.request('/classes');
  }

  // Alerts
  async listAlerts(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/alerts${query ? `?${query}` : ''}`);
  }

  async getAlert(alertId) {
    return this.request(`/alerts/${alertId}`);
  }

  async getAlertHistory(alertId) {
    return this.request(`/alerts/${alertId}/history`);
  }

  async updateAlertStatus(alertId, data) {
    return this.request(`/alerts/${alertId}/status`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  async addAlertNote(alertId, data) {
    return this.request(`/alerts/${alertId}/notes`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getAlertStatistics() {
    return this.request('/alerts/statistics/summary');
  }

  async createAlert(data) {
    return this.request('/alerts', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Data endpoints
  async getGeoJSON(filename) {
    const response = await fetch(`${API_BASE}/data/geojson/${filename}`);
    if (!response.ok) {
      throw new Error(`Failed to load GeoJSON: ${response.statusText}`);
    }
    return response.json();
  }

  async getMonitoringSummary() {
    return this.request('/data/monitoring-summary');
  }

  async getTransitionMatrix() {
    return this.request('/data/transition-matrix');
  }

  getVisualizationUrl(filename) {
    return `${API_BASE}/data/visualizations/${filename}`;
  }

  getComparisonUrl(filename) {
    return `${API_BASE}/data/comparison/${filename}`;
  }
}

export const api = new ApiClient();
export default api;
