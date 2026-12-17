export type RunStatus = 'queued' | 'running' | 'succeeded' | 'failed'

export interface ResultRow {
  campaign_id: string
  total_impressions: string
  total_clicks: string
  total_spend: string
  total_conversions: string
  CTR: string
  CPA: string
}

export interface RunSummary {
  id: string
  dataset: string
  status: RunStatus
  created_at: string
  started_at: string | null
  finished_at: string | null
  rows_ok: number | null
  rows_bad: number | null
  campaigns: number | null
  seconds: number | null
  error: string | null
}

export interface RunDetail extends RunSummary {
  top_ctr: ResultRow[] | null
  top_cpa: ResultRow[] | null
  bad_samples: string[] | null
}

export interface Dataset {
  name: string
  size_bytes: number
}

export const isTerminal = (status: RunStatus): boolean =>
  status === 'succeeded' || status === 'failed'
