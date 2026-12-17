import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { ResultRow } from '../types'

interface Props {
  rows: ResultRow[]
  metric: 'CTR' | 'CPA'
  label: string
}

const DECIMALS = { CTR: 4, CPA: 3 } as const

// The CSV columns are rounded (CTR to 4 decimals), which hides the differences between top campaigns.
// The chart therefore recomputes each metric from the exact totals; CTR is shown as a percentage.
export function chartValue(row: ResultRow, metric: 'CTR' | 'CPA'): number {
  if (metric === 'CTR') return (Number(row.total_clicks) / Number(row.total_impressions)) * 100
  return Number(row.total_spend) / Number(row.total_conversions)
}

export function paddedDomain(values: number[]): [number, number] {
  const low = Math.min(...values)
  const high = Math.max(...values)
  const pad = (high - low) * 0.25 || Math.abs(high) * 0.01 || 0.01
  return [low - pad, high + pad]
}

export function MetricChart({ rows, metric, label }: Props) {
  const decimals = DECIMALS[metric]
  const data = rows.map((row) => ({ campaign: row.campaign_id, value: chartValue(row, metric) }))
  const domain = paddedDomain(data.map((point) => point.value))
  return (
    <figure className="chart">
      <div role="img" aria-label={`${label} by campaign, ranked`}>
        <ResponsiveContainer width="100%" height={240}>
          <LineChart data={data} margin={{ top: 12, right: 16, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="campaign" tick={{ fontSize: 11, fill: 'var(--muted)' }} />
            <YAxis
              domain={domain}
              tick={{ fontSize: 11, fill: 'var(--muted)' }}
              tickFormatter={(value: number) => value.toFixed(decimals)}
              width={64}
            />
            <Tooltip
              formatter={(value) => [Number(value).toFixed(decimals), label]}
              contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
            />
            <Line
              dataKey="value"
              stroke="var(--accent)"
              strokeOpacity={0.35}
              strokeDasharray="4 4"
              dot={{ r: 6, fill: 'var(--accent)', stroke: 'var(--surface)', strokeWidth: 2 }}
              activeDot={{ r: 8 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="muted">
        Ranked left to right. The value axis is zoomed to the data range, so small differences between
        campaigns are visible; it does not start at zero.
      </figcaption>
    </figure>
  )
}
