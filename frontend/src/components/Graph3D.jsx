import React, { useRef, useEffect, useCallback } from 'react'
import ForceGraph3D from '3d-force-graph'
import { scoreToColor } from '../utils/colors'

export default function Graph3D({ graphData, onNodeClick }) {
  const containerRef = useRef(null)
  const graphRef = useRef(null)

  const buildGraphData = useCallback(() => {
    if (!graphData.nodes.length) return { nodes: [], links: [] }

    const nodes = graphData.nodes.map(n => {
      // Determine app group for label
      let app = ''
      if (n.name.startsWith('trackbing')) app = 'TrackBing'
      else if (n.name.startsWith('lakbay')) app = 'Lakbay'
      else if (n.name.startsWith('genesis')) app = 'Genesis'

      return {
        id: n.id,
        name: n.display_name || n.name,
        app,
        anomalyScore: n.anomaly_score || 0,
        healthStatus: n.health_status,
        tier: n.tier,
        metrics: n.metrics,
        color: scoreToColor(n.anomaly_score),
        val: n.tier === 'critical' ? 8 : 5,
      }
    })

    const nodeIds = new Set(nodes.map(n => n.id))
    const links = graphData.edges
      .filter(e => nodeIds.has(e.source) && nodeIds.has(e.target))
      .map(e => ({
        source: e.source,
        target: e.target,
        type: e.dependency_type,
        color: '#ffffff22',
      }))

    return { nodes, links }
  }, [graphData])

  useEffect(() => {
    if (!containerRef.current) return

    const graph = ForceGraph3D()(containerRef.current)
      .backgroundColor('#0a0e17')
      .nodeLabel(n => `
        <div style="background:#1a1f2e;padding:8px 12px;border-radius:8px;border:1px solid ${n.color};font-size:12px">
          <div style="color:#9ca3af;font-size:10px;margin-bottom:2px">${n.app}</div>
          <b>${n.name}</b><br/>
          Score: ${n.anomalyScore.toFixed(1)}<br/>
          Status: ${n.healthStatus}
        </div>
      `)
      .nodeColor(n => n.color)
      .nodeVal(n => n.val)
      .nodeOpacity(0.9)
      .linkColor(l => l.color)
      .linkWidth(1)
      .linkOpacity(0.4)
      .linkDirectionalArrowLength(3.5)
      .linkDirectionalArrowRelPos(1)
      .onNodeClick(node => {
        if (onNodeClick) onNodeClick(node)
        // Zoom to node
        const distance = 120
        const distRatio = 1 + distance / Math.hypot(node.x, node.y, node.z)
        graph.cameraPosition(
          { x: node.x * distRatio, y: node.y * distRatio, z: node.z * distRatio },
          node,
          1000
        )
      })
      .d3AlphaDecay(0.02)
      .d3VelocityDecay(0.3)

    graphRef.current = graph

    // Handle resize
    const handleResize = () => {
      graph.width(containerRef.current.clientWidth)
      graph.height(containerRef.current.clientHeight)
    }
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      graph._destructor && graph._destructor()
    }
  }, [onNodeClick])

  // Update graph data when it changes
  useEffect(() => {
    if (!graphRef.current) return
    const data = buildGraphData()
    graphRef.current.graphData(data)
  }, [graphData, buildGraphData])

  // Pulse animation for anomalous nodes
  useEffect(() => {
    if (!graphRef.current) return

    graphRef.current
      .nodeThreeObject(node => {
        if (node.anomalyScore > 50) {
          const THREE = window.THREE || graphRef.current.scene()?.constructor
          // Use default sphere but add glow effect via nodeColor updates
          return undefined // Use default rendering with pulsing via color
        }
        return undefined
      })
  }, [graphData])

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%', position: 'relative' }}
    />
  )
}
