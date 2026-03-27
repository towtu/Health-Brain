import React, { useState } from 'react'
import Graph3D from '../components/Graph3D'
import ServiceDetail from '../components/ServiceDetail'
import AlertFeed from '../components/AlertFeed'
import { scoreToColor, healthStatusLabel } from '../utils/colors'

// Map service names to their app group
const APP_GROUPS = {
  'trackbing-vercel': 'TrackBing',
  'trackbing-supabase': 'TrackBing',
  'lakbay-vercel': 'Lakbay',
  'lakbay-supabase': 'Lakbay',
  'genesis-vercel': 'Genesis',
  'genesis-render': 'Genesis',
}

const APP_COLORS = {
  TrackBing: '#3b82f6',
  Lakbay: '#8b5cf6',
  Genesis: '#f59e0b',
}

function groupNodesByApp(nodes) {
  const groups = {}
  for (const node of nodes) {
    const app = APP_GROUPS[node.name] || 'Other'
    if (!groups[app]) groups[app] = []
    groups[app].push(node)
  }
  return groups
}

function getAppHealth(nodes) {
  if (!nodes.length) return { score: null, status: 'unknown' }
  const scores = nodes.map(n => n.anomaly_score).filter(s => s != null)
  if (!scores.length) return { score: null, status: 'unknown' }
  const max = Math.max(...scores)
  let status = 'healthy'
  if (max >= 70) status = 'critical'
  else if (max >= 50) status = 'warning'
  else if (max >= 30) status = 'degraded'
  return { score: max, status }
}

function ServiceTypeIcon({ name }) {
  if (name.includes('vercel')) return <span style={s.typeIcon} title="Vercel">V</span>
  if (name.includes('supabase')) return <span style={{ ...s.typeIcon, background: '#3ecf8e' }} title="Supabase">S</span>
  if (name.includes('render')) return <span style={{ ...s.typeIcon, background: '#46e3b7' }} title="Render">R</span>
  return null
}

export default function Dashboard({ graphData, alerts }) {
  const [selectedNode, setSelectedNode] = useState(null)
  const appGroups = groupNodesByApp(graphData.nodes)

  return (
    <div style={{ position: 'relative', width: '100%', height: 'calc(100vh - 56px)', display: 'flex' }}>
      {/* Left: App Health Panel */}
      <div style={s.sidebar}>
        <h3 style={s.sidebarTitle}>My Apps</h3>
        {Object.entries(appGroups).map(([appName, nodes]) => {
          const health = getAppHealth(nodes)
          const appColor = APP_COLORS[appName] || '#6b7280'
          return (
            <div key={appName} style={s.appCard}>
              <div style={s.appHeader}>
                <span style={{ ...s.appDot, background: appColor }} />
                <span style={s.appName}>{appName}</span>
                <span style={{ ...s.statusBadge, color: scoreToColor(health.score), borderColor: scoreToColor(health.score) }}>
                  {healthStatusLabel(health.status)}
                </span>
              </div>
              <div style={s.serviceList}>
                {nodes.map(node => {
                  const score = node.anomaly_score
                  const color = scoreToColor(score)
                  return (
                    <div
                      key={node.id}
                      style={{
                        ...s.serviceRow,
                        ...(selectedNode?.id === node.id ? s.serviceRowActive : {}),
                      }}
                      onClick={() => setSelectedNode(node)}
                    >
                      <ServiceTypeIcon name={node.name} />
                      <span style={s.serviceName}>{node.display_name}</span>
                      <span style={{ ...s.serviceScore, color }}>
                        {score != null ? score.toFixed(0) : '--'}
                      </span>
                      <span style={{ ...s.serviceDot, background: color }} />
                    </div>
                  )
                })}
              </div>
            </div>
          )
        })}

        {/* Alerts section */}
        <div style={{ marginTop: 16 }}>
          <AlertFeed wsAlerts={alerts} inline />
        </div>
      </div>

      {/* Center: 3D Graph */}
      <div style={{ flex: 1, position: 'relative' }}>
        <Graph3D
          graphData={graphData}
          onNodeClick={(node) => setSelectedNode(node)}
        />

        {/* Legend */}
        <div style={s.legend}>
          {Object.entries(APP_COLORS).map(([app, color]) => (
            <div key={app} style={s.legendItem}>
              <span style={{ ...s.dot, background: color }} /> {app}
            </div>
          ))}
          <span style={{ color: '#4b5563' }}>|</span>
          <div style={s.legendItem}><span style={{ ...s.dot, background: '#1D9E75' }} /> Healthy</div>
          <div style={s.legendItem}><span style={{ ...s.dot, background: '#EF9F27' }} /> Degraded</div>
          <div style={s.legendItem}><span style={{ ...s.dot, background: '#E24B4A' }} /> Critical</div>
        </div>

        {/* Stats */}
        <div style={s.stats}>
          <span>{graphData.nodes.length} Services</span>
          <span>{graphData.edges.length} Dependencies</span>
          <span>{graphData.nodes.filter(n => n.health_status === 'critical').length} Critical</span>
        </div>
      </div>

      {/* Right: Service Detail Panel */}
      {selectedNode && (
        <ServiceDetail
          node={selectedNode}
          onClose={() => setSelectedNode(null)}
        />
      )}
    </div>
  )
}

const s = {
  sidebar: {
    width: 420, minWidth: 420, background: '#111827', borderRight: '1px solid #1f2937',
    padding: 20, overflowY: 'auto', zIndex: 10,
  },
  sidebarTitle: {
    fontSize: 16, textTransform: 'uppercase', letterSpacing: 1.5,
    color: '#e5e7eb', marginBottom: 16, marginTop: 0, fontWeight: 700,
  },
  appCard: {
    background: '#1a1f2e', borderRadius: 10, padding: 16,
    marginBottom: 12,
  },
  appHeader: {
    display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12,
  },
  appDot: { width: 12, height: 12, borderRadius: '50%', flexShrink: 0 },
  appName: { fontWeight: 700, fontSize: 18, flex: 1 },
  statusBadge: {
    fontSize: 11, border: '1px solid', borderRadius: 10,
    padding: '2px 10px', textTransform: 'uppercase', fontWeight: 600,
  },
  serviceList: { display: 'flex', flexDirection: 'column', gap: 6 },
  serviceRow: {
    display: 'flex', alignItems: 'center', gap: 10,
    padding: '10px 12px', borderRadius: 8, cursor: 'pointer',
    transition: 'background 0.15s', background: '#111827',
  },
  serviceRowActive: { background: '#2a3040', outline: '1px solid #3b82f6' },
  typeIcon: {
    width: 24, height: 24, borderRadius: 6, background: '#000',
    display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
    fontSize: 12, fontWeight: 700, color: '#fff', flexShrink: 0,
  },
  serviceName: { fontSize: 14, color: '#e5e7eb', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  serviceScore: { fontSize: 16, fontWeight: 700, minWidth: 30, textAlign: 'right' },
  serviceDot: { width: 10, height: 10, borderRadius: '50%', flexShrink: 0 },
  legend: {
    position: 'absolute', bottom: 20, right: 20,
    background: '#111827dd', borderRadius: 8, padding: '10px 16px',
    display: 'flex', gap: 14, fontSize: 12, zIndex: 10,
  },
  legendItem: { display: 'flex', alignItems: 'center', gap: 5 },
  dot: { width: 10, height: 10, borderRadius: '50%', display: 'inline-block' },
  stats: {
    position: 'absolute', bottom: 20, left: '50%', transform: 'translateX(-50%)',
    background: '#111827dd', borderRadius: 8, padding: '8px 20px',
    display: 'flex', gap: 20, fontSize: 12, color: '#9ca3af', zIndex: 10,
  },
}
