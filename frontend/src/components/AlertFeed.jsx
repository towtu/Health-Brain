import React, { useState, useEffect } from 'react'
import { scoreToColor } from '../utils/colors'
import { api } from '../utils/api'

export default function AlertFeed({ wsAlerts, inline }) {
  const [alerts, setAlerts] = useState([])

  useEffect(() => {
    api.getAlerts({ resolved: false, limit: 20 })
      .then(setAlerts)
      .catch(console.error)
  }, [])

  // Merge WS alerts
  useEffect(() => {
    if (wsAlerts.length > 0) {
      setAlerts(prev => {
        const ids = new Set(prev.map(a => a.id))
        const newAlerts = wsAlerts.filter(a => !ids.has(a.id))
        return [...newAlerts, ...prev].slice(0, 50)
      })
    }
  }, [wsAlerts])

  return (
    <div style={inline ? styles.inlineContainer : styles.container}>
      <h3 style={styles.title}>
        Alerts
        {alerts.length > 0 && <span style={styles.count}>{alerts.length}</span>}
      </h3>
      <div style={styles.list}>
        {alerts.length === 0 ? (
          <div style={styles.empty}>No active alerts</div>
        ) : (
          alerts.map(alert => (
            <div key={alert.id} style={styles.alert}>
              <div style={styles.alertHeader}>
                <span style={{
                  ...styles.severity,
                  background: alert.severity === 'critical' ? '#dc2626' : '#f59e0b',
                }}>
                  {alert.severity}
                </span>
                <span style={styles.time}>
                  {new Date(alert.created_at).toLocaleTimeString()}
                </span>
              </div>
              <div style={styles.message}>{alert.message}</div>
              <div style={styles.score}>
                Score: <span style={{ color: scoreToColor(alert.anomaly_score) }}>
                  {alert.anomaly_score.toFixed(1)}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

const styles = {
  container: {
    position: 'absolute', left: 0, top: 60, bottom: 0,
    width: 300, background: '#111827ee', borderRight: '1px solid #1f2937',
    padding: 16, overflowY: 'auto', zIndex: 10,
  },
  inlineContainer: {
    background: '#1a1f2e', borderRadius: 8, padding: 12,
  },
  title: {
    fontSize: 14, textTransform: 'uppercase', letterSpacing: 1,
    color: '#9ca3af', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8,
  },
  count: {
    background: '#dc2626', color: '#fff', borderRadius: '50%',
    width: 20, height: 20, display: 'inline-flex', alignItems: 'center',
    justifyContent: 'center', fontSize: 11,
  },
  list: { display: 'flex', flexDirection: 'column', gap: 8 },
  empty: { color: '#6b7280', fontSize: 13, textAlign: 'center', padding: 20 },
  alert: {
    background: '#1a1f2e', borderRadius: 8, padding: 12,
    borderLeft: '3px solid #dc2626',
  },
  alertHeader: { display: 'flex', justifyContent: 'space-between', marginBottom: 6 },
  severity: {
    fontSize: 10, fontWeight: 700, textTransform: 'uppercase',
    padding: '2px 8px', borderRadius: 4, color: '#fff',
  },
  time: { fontSize: 11, color: '#6b7280' },
  message: { fontSize: 12, lineHeight: 1.4, color: '#d1d5db' },
  score: { fontSize: 11, color: '#9ca3af', marginTop: 4 },
}
