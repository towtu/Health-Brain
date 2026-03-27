import React, { useState, useEffect } from 'react'
import { api } from '../utils/api'
import { scoreToColor, healthStatusLabel } from '../utils/colors'
import HistoryChart from '../components/HistoryChart'

export default function History() {
  const [services, setServices] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [history, setHistory] = useState([])
  const [minutes, setMinutes] = useState(60)

  useEffect(() => {
    api.getServices().then(svcs => {
      setServices(svcs)
      if (svcs.length > 0 && !selectedId) setSelectedId(svcs[0].id)
    }).catch(console.error)
  }, [])

  useEffect(() => {
    if (!selectedId) return
    api.getServiceHistory(selectedId, minutes)
      .then(setHistory)
      .catch(console.error)
  }, [selectedId, minutes])

  const selected = services.find(s => s.id === selectedId)

  return (
    <div style={styles.container}>
      <div style={styles.sidebar}>
        <h3 style={styles.title}>Services</h3>
        {services.map(svc => (
          <button
            key={svc.id}
            onClick={() => setSelectedId(svc.id)}
            style={{
              ...styles.svcBtn,
              background: svc.id === selectedId ? '#1f2937' : 'transparent',
              borderLeft: `3px solid ${scoreToColor(svc.current_anomaly_score)}`,
            }}
          >
            <span>{svc.display_name}</span>
            <span style={{ fontSize: 11, color: '#6b7280' }}>
              {healthStatusLabel(svc.health_status)}
            </span>
          </button>
        ))}
      </div>

      <div style={styles.main}>
        {selected && (
          <>
            <div style={styles.header}>
              <h2 style={{ margin: 0 }}>{selected.display_name}</h2>
              <div style={styles.timeButtons}>
                {[15, 30, 60, 120, 360].map(m => (
                  <button
                    key={m}
                    onClick={() => setMinutes(m)}
                    style={{
                      ...styles.timeBtn,
                      background: minutes === m ? '#1D9E75' : '#1f2937',
                    }}
                  >
                    {m < 60 ? `${m}m` : `${m / 60}h`}
                  </button>
                ))}
              </div>
            </div>

            <div style={styles.chartContainer}>
              <h3 style={styles.sectionTitle}>Anomaly Score Over Time</h3>
              {history.length > 0 ? (
                <HistoryChart data={history} threshold={selected.anomaly_threshold} />
              ) : (
                <div style={{ color: '#6b7280', textAlign: 'center', padding: 40 }}>
                  No data available for this time range
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

const styles = {
  container: { display: 'flex', height: 'calc(100vh - 56px)' },
  sidebar: {
    width: 260, background: '#111827', borderRight: '1px solid #1f2937',
    padding: 16, overflowY: 'auto',
  },
  title: {
    fontSize: 13, textTransform: 'uppercase', letterSpacing: 1,
    color: '#9ca3af', marginBottom: 12,
  },
  svcBtn: {
    width: '100%', padding: '10px 12px', border: 'none', color: '#e5e7eb',
    cursor: 'pointer', display: 'flex', justifyContent: 'space-between',
    alignItems: 'center', borderRadius: 6, marginBottom: 4, fontSize: 13,
  },
  main: { flex: 1, padding: 24, overflowY: 'auto' },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    marginBottom: 24,
  },
  timeButtons: { display: 'flex', gap: 4 },
  timeBtn: {
    border: 'none', color: '#e5e7eb', padding: '6px 12px', borderRadius: 6,
    cursor: 'pointer', fontSize: 12,
  },
  chartContainer: {
    background: '#111827', borderRadius: 12, padding: 20,
    border: '1px solid #1f2937',
  },
  sectionTitle: {
    fontSize: 13, textTransform: 'uppercase', letterSpacing: 1,
    color: '#9ca3af', marginBottom: 16,
  },
}
