import React from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { scoreToColor } from '../utils/colors'

export default function HistoryChart({ data, threshold = 70 }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
        <XAxis
          dataKey="timestamp"
          tickFormatter={t => new Date(t).toLocaleTimeString()}
          stroke="#6b7280"
          fontSize={11}
        />
        <YAxis domain={[0, 100]} stroke="#6b7280" fontSize={11} />
        <Tooltip
          contentStyle={{ background: '#1a1f2e', border: '1px solid #1f2937', borderRadius: 8 }}
          labelFormatter={t => new Date(t).toLocaleString()}
          formatter={(value) => [value?.toFixed(1), 'Anomaly Score']}
        />
        <ReferenceLine y={threshold} stroke="#dc2626" strokeDasharray="5 5" label={{ value: 'Threshold', fill: '#dc2626', fontSize: 11 }} />
        <Line
          type="monotone"
          dataKey="anomaly_score"
          stroke="#1D9E75"
          strokeWidth={2}
          dot={false}
          activeDot={{ r: 4, fill: '#1D9E75' }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
