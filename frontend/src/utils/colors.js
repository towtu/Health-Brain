/**
 * Map anomaly score (0-100) to a color.
 * 0 = green (#1D9E75), 50 = amber (#EF9F27), 100 = red (#E24B4A)
 */
export function scoreToColor(score) {
  if (score == null) return '#555555'
  const s = Math.max(0, Math.min(100, score))

  if (s <= 50) {
    const t = s / 50
    return lerpColor('#1D9E75', '#EF9F27', t)
  } else {
    const t = (s - 50) / 50
    return lerpColor('#EF9F27', '#E24B4A', t)
  }
}

function lerpColor(a, b, t) {
  const ar = parseInt(a.slice(1, 3), 16)
  const ag = parseInt(a.slice(3, 5), 16)
  const ab = parseInt(a.slice(5, 7), 16)
  const br = parseInt(b.slice(1, 3), 16)
  const bg = parseInt(b.slice(3, 5), 16)
  const bb = parseInt(b.slice(5, 7), 16)

  const r = Math.round(ar + (br - ar) * t)
  const g = Math.round(ag + (bg - ag) * t)
  const bv = Math.round(ab + (bb - ab) * t)

  return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${bv.toString(16).padStart(2, '0')}`
}

export function healthStatusLabel(status) {
  const labels = {
    healthy: 'Healthy',
    degraded: 'Degraded',
    warning: 'Warning',
    critical: 'Critical',
    unknown: 'Unknown',
  }
  return labels[status] || 'Unknown'
}
