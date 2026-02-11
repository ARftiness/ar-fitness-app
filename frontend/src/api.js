const API_BASE = import.meta.env.VITE_API_URL || '';

async function fetchJSON(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export const api = {
  // Dashboard
  getDashboard: () => fetchJSON('/api/v1/dashboard'),

  // Events
  getEvents: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return fetchJSON(`/api/v1/events${qs ? `?${qs}` : ''}`);
  },
  getEvent: (id) => fetchJSON(`/api/v1/events/${id}`),
  getEventPredictions: (id) => fetchJSON(`/api/v1/events/${id}/predictions`),

  // Contracts
  getContracts: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return fetchJSON(`/api/v1/contracts${qs ? `?${qs}` : ''}`);
  },
  getContract: (id) => fetchJSON(`/api/v1/contracts/${id}`),
  searchContracts: (q) => fetchJSON(`/api/v1/contracts/search?q=${encodeURIComponent(q)}`),

  // Predictions
  getPredictions: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return fetchJSON(`/api/v1/predictions${qs ? `?${qs}` : ''}`);
  },

  // Intelligence
  getMobilizationIndex: () => fetchJSON('/api/v1/mobilization-index'),
  getCompetitors: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return fetchJSON(`/api/v1/competitors${qs ? `?${qs}` : ''}`);
  },

  // Alerts
  getAlerts: () => fetchJSON('/api/v1/alerts'),
  createAlert: (data) =>
    fetchJSON('/api/v1/alerts', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
};
