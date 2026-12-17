import { render, screen } from '@testing-library/react'
import { RunResults } from './RunResults'
import type { RunDetail } from '../types'

vi.mock('./MetricChart', () => ({ MetricChart: () => null }))

const base: RunDetail = {
  id: 'abc',
  dataset: 'ad_data.csv',
  status: 'running',
  created_at: '2026-12-17T00:00:00Z',
  started_at: null,
  finished_at: null,
  rows_ok: null,
  rows_bad: null,
  campaigns: null,
  seconds: null,
  error: null,
  top_ctr: null,
  top_cpa: null,
  bad_samples: null,
}

describe('RunResults', () => {
  it('shows progress while the run is active', () => {
    render(<RunResults run={base} />)
    expect(screen.getByRole('status')).toHaveTextContent('Processing')
  })

  it('shows an error banner for a failed run', () => {
    render(<RunResults run={{ ...base, status: 'failed', error: 'OSError: disk exploded' }} />)
    expect(screen.getByRole('alert')).toHaveTextContent('disk exploded')
  })

  it('shows stats and both tables for a succeeded run', () => {
    const row = {
      campaign_id: 'CMP001',
      total_impressions: '26000',
      total_clicks: '640',
      total_spend: '93.70',
      total_conversions: '27',
      CTR: '0.0246',
      CPA: '3.47',
    }
    render(
      <RunResults
        run={{
          ...base,
          status: 'succeeded',
          rows_ok: 5,
          rows_bad: 1,
          campaigns: 3,
          seconds: 0.5,
          top_ctr: [row],
          top_cpa: [row],
          bad_samples: ['not,a,valid,row'],
        }}
      />,
    )
    expect(screen.getByText('Top 10 by CTR')).toBeInTheDocument()
    expect(screen.getByText('Top 10 by lowest CPA')).toBeInTheDocument()
    expect(screen.getAllByText('CMP001')).toHaveLength(2)
    expect(screen.getByText('not,a,valid,row')).toBeInTheDocument()
  })
})
