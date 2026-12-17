import type { Dataset, RunDetail, RunSummary } from './types'

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') detail = body.detail
    } catch {
      // keep the status text when the body is not JSON
    }
    throw new ApiError(detail)
  }
  return response.json() as Promise<T>
}

export const listDatasets = () => request<Dataset[]>('/api/datasets')

export const listRuns = () => request<RunSummary[]>('/api/runs')

export const getRun = (id: string) => request<RunDetail>(`/api/runs/${id}`)

export const createRun = (dataset: string) =>
  request<RunSummary>('/api/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ dataset }),
  })

export const uploadRun = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return request<RunSummary>('/api/runs/upload', { method: 'POST', body: form })
}

export const csvUrl = (id: string, kind: 'ctr' | 'cpa') => `/api/runs/${id}/${kind}.csv`
