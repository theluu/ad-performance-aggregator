import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { ResultRow } from '../types'

interface Props {
  rows: ResultRow[]
  metric: 'CTR' | 'CPA'
  label: string
}

export function MetricChart({ rows, metric, label }: Props) {
  const data = rows.map((row) => ({ campaign: row.campaign_id, value: Number(row[metric]) }))
  return (
    <div className="chart" role="img" aria-label={`${label} by campaign`}>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--border)" />
          <XAxis dataKey="campaign" tick={{ fontSize: 11 }} />
          <YAxis tick={{ fontSize: 11 }} domain={[0, 'auto']} width={56} />
          <Tooltip formatter={(value) => [String(value), label]} />
          <Bar dataKey="value" fill="var(--accent)" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
