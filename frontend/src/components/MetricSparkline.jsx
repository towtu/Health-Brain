import React from 'react'
import { LineChart, Line, ResponsiveContainer, YAxis } from 'recharts'

export default function MetricSparkline({ data, color = '#1D9E75', height = 60 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data}>
        <YAxis domain={[0, 100]} hide />
        <Line
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={2}
          dot={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
