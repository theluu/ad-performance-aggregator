import { chartValue, paddedDomain } from './MetricChart'
import type { ResultRow } from '../types'

const row: ResultRow = {
  campaign_id: 'A',
  total_impressions: '1000',
  total_clicks: '25',
  total_spend: '50.00',
  total_conversions: '4',
  CTR: '0.0250',
  CPA: '12.50',
}

describe('chartValue', () => {
  it('computes CTR as a percentage and CPA in dollars from exact totals', () => {
    expect(chartValue(row, 'CTR')).toBeCloseTo(2.5)
    expect(chartValue(row, 'CPA')).toBeCloseTo(12.5)
  })
})

describe('paddedDomain', () => {
  it('pads around the data range', () => {
    const [low, high] = paddedDomain([19.29, 19.35])
    expect(low).toBeLessThan(19.29)
    expect(high).toBeGreaterThan(19.35)
  })

  it('handles identical values', () => {
    const [low, high] = paddedDomain([0.0275, 0.0275])
    expect(low).toBeLessThan(0.0275)
    expect(high).toBeGreaterThan(0.0275)
  })
})
