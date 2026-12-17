import { useEffect, useState, type FormEvent } from 'react'
import { createRun, listDatasets, uploadRun } from '../api'
import { formatBytes } from '../format'
import type { Dataset, RunSummary } from '../types'

interface Props {
  onStarted: (run: RunSummary) => void
  disabled: boolean
}

export function RunForm({ onStarted, disabled }: Props) {
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [selected, setSelected] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    listDatasets()
      .then((items) => {
        setDatasets(items)
        setSelected((current) => current || items[0]?.name || '')
      })
      .catch((caught: Error) => setError(caught.message))
  }, [])

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const run = file ? await uploadRun(file) : await createRun(selected)
      onStarted(run)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Request failed')
    } finally {
      setSubmitting(false)
    }
  }

  const canSubmit = !disabled && !submitting && (file !== null || selected !== '')

  return (
    <form className="card form" onSubmit={submit}>
      <h2>New analysis</h2>
      <label>
        Dataset on the server
        <select
          value={selected}
          onChange={(event) => setSelected(event.target.value)}
          disabled={file !== null || datasets.length === 0}
        >
          {datasets.length === 0 && <option value="">No datasets found</option>}
          {datasets.map((dataset) => (
            <option key={dataset.name} value={dataset.name}>
              {dataset.name} ({formatBytes(dataset.size_bytes)})
            </option>
          ))}
        </select>
      </label>
      <label>
        …or upload a small CSV (up to 50 MB)
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
      </label>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button type="submit" disabled={!canSubmit}>
        {submitting ? 'Starting…' : 'Run analysis'}
      </button>
    </form>
  )
}
