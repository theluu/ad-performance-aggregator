import { render, screen, within } from '@testing-library/react'
import { ResultsTable } from './ResultsTable'
import type { ResultRow } from '../types'

const makeRows = (count: number): ResultRow[] =>
  Array.from({ length: count }, (_, index) => ({
    campaign_id: `CMP${String(index + 1).padStart(3, '0')}`,
    total_impressions: '13648608306',
    total_clicks: '375627610',
    total_spend: '394780333.96',
    total_conversions: '20403485',
    CTR: '0.0275',
    CPA: '19.35',
  }))

describe('ResultsTable', () => {
  it('renders 10 rows with CTR to 4 decimals and CPA to 2 decimals', () => {
    render(<ResultsTable title="Top" caption="c" rows={makeRows(10)} downloadHref="/x.csv" />)
    const body = screen.getAllByRole('rowgroup')[1]
    const rows = within(body).getAllByRole('row')
    expect(rows).toHaveLength(10)
    expect(within(rows[0]).getByText('0.0275')).toBeInTheDocument()
    expect(within(rows[0]).getByText('19.35')).toBeInTheDocument()
    expect(within(rows[0]).getByText('13,648,608,306')).toBeInTheDocument()
    expect(within(rows[0]).getByText('394,780,333.96')).toBeInTheDocument()
  })

  it('links to the CSV download', () => {
    render(<ResultsTable title="Top" caption="c" rows={makeRows(1)} downloadHref="/api/runs/1/ctr.csv" />)
    expect(screen.getByRole('link', { name: /download csv/i })).toHaveAttribute(
      'href',
      '/api/runs/1/ctr.csv',
    )
  })

  it('shows an empty state', () => {
    render(<ResultsTable title="Top" caption="c" rows={[]} downloadHref="/x.csv" />)
    expect(screen.getByText('No campaigns qualify.')).toBeInTheDocument()
  })
})
