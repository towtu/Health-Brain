const API_BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  getServices: () => request('/services'),
  getService: (id) => request(`/services/${id}`),
  getServiceHealth: (id) => request(`/services/${id}/health`),
  getServiceHistory: (id, minutes = 60) => request(`/services/${id}/history?minutes=${minutes}`),
  getGraph: () => request('/graph'),
  getAlerts: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return request(`/alerts${qs ? '?' + qs : ''}`)
  },
  acknowledgeAlert: (id, by) => request(`/alerts/${id}/acknowledge`, {
    method: 'POST', body: JSON.stringify({ acknowledged_by: by }),
  }),
  resolveAlert: (id) => request(`/alerts/${id}/resolve`, { method: 'POST' }),
  injectAnomaly: (data) => fetch('/inject', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }),
}
