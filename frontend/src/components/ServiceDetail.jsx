import React, { useState, useEffect } from 'react'
import { scoreToColor, healthStatusLabel } from '../utils/colors'
import { api } from '../utils/api'
import MetricSparkline from './MetricSparkline'

export default function ServiceDetail({ node, onClose }) {
  const [history, setHistory] = useState([])
  const [health, setHealth] = useState(null)

  useEffect(() => {
    if (!node) return
    api.getServiceHealth(node.id).then(setHealth).catch(console.error)
    api.getServiceHistory(node.id, 30).then(setHistory).catch(console.error)
  }, [node])

  if (!node) return null

  const score = node.anomalyScore || 0
  const color = scoreToColor(score)

  return (
    <div style={styles.panel}>
      <div style={styles.header}>
        <div>
          {node.app && <div style={{ fontSize: 11, color: '#9ca3af', marginBottom: 2 }}>{node.app}</div>}
          <h2 style={{ margin: 0, fontSize: 18 }}>{node.name}</h2>
          <span style={{ ...styles.badge, borderColor: color, color }}>
            {healthStatusLabel(node.healthStatus)}
          </span>
          {node.tier === 'critical' && (
            <span style={styles.tierBadge}>PRIORITY</span>
          )}
        </div>
        <button onClick={onClose} style={styles.closeBtn}>&times;</button>
      </div>

      <div style={styles.scoreSection}>
        <div style={styles.scoreCircle}>
          <svg width="80" height="80" viewBox="0 0 80 80">
            <circle cx="40" cy="40" r="35" fill="none" stroke="#1a1f2e" strokeWidth="6" />
            <circle
              cx="40" cy="40" r="35" fill="none" stroke={color} strokeWidth="6"
              strokeDasharray={`${(score / 100) * 220} 220`}
              strokeLinecap="round"
              transform="rotate(-90 40 40)"
            />
          </svg>
          <span style={styles.scoreText}>{score.toFixed(0)}</span>
        </div>
        {health?.predicted_ttf_minutes && (
          <div style={styles.ttf}>
            TTF: {health.predicted_ttf_minutes.toFixed(0)} min
          </div>
        )}
      </div>

      {node.metrics && (
        <div style={styles.metrics}>
          <h3 style={styles.sectionTitle}>Current Metrics</h3>
          {Object.entries(node.metrics).map(([key, val]) => (
            <div key={key} style={styles.metricRow}>
              <span style={styles.metricLabel}>{key.replace(/_/g, ' ')}</span>
              <span style={styles.metricValue}>{typeof val === 'number' ? val.toFixed(2) : val}</span>
            </div>
          ))}
        </div>
      )}

      {history.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <h3 style={styles.sectionTitle}>Anomaly Score (30m)</h3>
          <MetricSparkline
            data={history.map(h => ({ time: h.timestamp, value: h.anomaly_score || 0 }))}
            color={color}
            height={100}
          />
        </div>
      )}
    </div>
  )
}

const styles = {
  panel: {
    position: 'absolute', right: 0, top: 0, bottom: 0,
    width: 360, background: '#111827', borderLeft: '1px solid #1f2937',
    padding: 20, overflowY: 'auto', zIndex: 10,
  },
  header: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start',
    marginBottom: 16,
  },
  badge: {
    display: 'inline-block', border: '1px solid', borderRadius: 12,
    padding: '2px 10px', fontSize: 11, marginTop: 4,
  },
  tierBadge: {
    display: 'inline-block', background: '#7c3aed', borderRadius: 12,
    padding: '2px 10px', fontSize: 10, marginLeft: 6, color: '#fff',
  },
  closeBtn: {
    background: 'none', border: 'none', color: '#9ca3af', fontSize: 24,
    cursor: 'pointer', padding: 0, lineHeight: 1,
  },
  scoreSection: { textAlign: 'center', margin: '16px 0' },
  scoreCircle: { position: 'relative', display: 'inline-block' },
  scoreText: {
    position: 'absolute', top: '50%', left: '50%',
    transform: 'translate(-50%, -50%)', fontSize: 22, fontWeight: 'bold',
  },
  ttf: { marginTop: 8, color: '#ef4444', fontSize: 13, fontWeight: 600 },
  metrics: { marginTop: 16 },
  sectionTitle: { fontSize: 13, color: '#9ca3af', marginBottom: 8, textTransform: 'uppercase', letterSpacing: 1 },
  metricRow: { display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid #1f2937' },
  metricLabel: { fontSize: 13, color: '#9ca3af', textTransform: 'capitalize' },
  metricValue: { fontSize: 13, fontWeight: 600 },
}
