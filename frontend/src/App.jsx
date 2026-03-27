import React from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Header from './components/Header'
import Dashboard from './pages/Dashboard'
import History from './pages/History'
import { useGraphData } from './hooks/useGraphData'

export default function App() {
  const { graphData, alerts, isConnected } = useGraphData()

  return (
    <BrowserRouter>
      <div style={{ width: '100vw', height: '100vh', display: 'flex', flexDirection: 'column' }}>
        <Header isConnected={isConnected} />
        <Routes>
          <Route path="/" element={<Dashboard graphData={graphData} alerts={alerts} />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}
