import React from 'react'
import { Link, useLocation } from 'react-router-dom'

export default function Header({ isConnected }) {
  const location = useLocation()

  return (
    <header style={styles.header}>
      <div style={styles.left}>
        <h1 style={styles.logo}>
          <span style={{ color: '#1D9E75' }}>Health</span>Brain
        </h1>
        <nav style={styles.nav}>
          <Link to="/" style={location.pathname === '/' ? styles.activeLink : styles.link}>
            Dashboard
          </Link>
          <Link to="/history" style={location.pathname === '/history' ? styles.activeLink : styles.link}>
            History
          </Link>
        </nav>
      </div>
      <div style={styles.right}>
        <span style={{
          ...styles.status,
          background: isConnected ? '#1D9E75' : '#dc2626',
        }} />
        <span style={{ fontSize: 12, color: '#9ca3af' }}>
          {isConnected ? 'Live' : 'Disconnected'}
        </span>
      </div>
    </header>
  )
}

const styles = {
  header: {
    height: 56, background: '#111827', borderBottom: '1px solid #1f2937',
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
    padding: '0 20px', position: 'relative', zIndex: 20,
  },
  left: { display: 'flex', alignItems: 'center', gap: 24 },
  logo: { fontSize: 18, fontWeight: 700, margin: 0 },
  nav: { display: 'flex', gap: 16 },
  link: { color: '#9ca3af', textDecoration: 'none', fontSize: 13 },
  activeLink: { color: '#1D9E75', textDecoration: 'none', fontSize: 13, fontWeight: 600 },
  right: { display: 'flex', alignItems: 'center', gap: 8 },
  status: { width: 8, height: 8, borderRadius: '50%' },
}
