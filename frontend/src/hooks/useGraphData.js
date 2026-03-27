import { useState, useEffect } from 'react'
import { useWebSocket } from './useWebSocket'

export function useGraphData() {
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] })
  const [alerts, setAlerts] = useState([])
  const { lastMessage, isConnected } = useWebSocket('/ws/graph')

  useEffect(() => {
    if (!lastMessage) return

    switch (lastMessage.type) {
      case 'full_graph':
        setGraphData(lastMessage.data)
        break
      case 'node_update':
        setGraphData(prev => ({
          ...prev,
          nodes: prev.nodes.map(n =>
            n.id === lastMessage.data.service_id
              ? { ...n, ...lastMessage.data }
              : n
          ),
        }))
        break
      case 'alert_new':
        setAlerts(prev => [lastMessage.data, ...prev].slice(0, 50))
        break
      case 'alert_resolved':
        setAlerts(prev => prev.filter(a => a.id !== lastMessage.data.alert_id))
        break
    }
  }, [lastMessage])

  return { graphData, alerts, isConnected }
}
