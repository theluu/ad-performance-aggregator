import { useCallback, useEffect, useState } from 'react'
import { listRuns } from './api'
import { RunForm } from './components/RunForm'
import { RunHistory } from './components/RunHistory'
import { RunResults } from './components/RunResults'
import { isTerminal, type RunSummary } from './types'
import { usePolledRun } from './usePolledRun'

export default function App() {
  const [runs, setRuns] = useState<RunSummary[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const { run, error } = usePolledRun(selectedId)

  const refreshHistory = useCallback(() => {
    listRuns()
      .then(setRuns)
      .catch(() => undefined)
  }, [])

  useEffect(refreshHistory, [refreshHistory])
  useEffect(() => {
    if (run && isTerminal(run.status)) refreshHistory()
  }, [run, refreshHistory])

  const started = (summary: RunSummary) => {
    setSelectedId(summary.id)
    refreshHistory()
  }

  const busy = run !== null && !isTerminal(run.status)

  return (
    <div className="layout">
      <header className="topbar">
        <h1>Ad Performance Aggregator</h1>
        <p className="muted">
          Streams a large ad-performance CSV and ranks campaigns by CTR and CPA.
        </p>
      </header>
      <main className="columns">
        <aside className="stack">
          <RunForm onStarted={started} disabled={busy} />
          <RunHistory runs={runs} selectedId={selectedId} onSelect={setSelectedId} />
        </aside>
        <div>
          {error && (
            <p role="alert" className="error card">
              {error}
            </p>
          )}
          {run ? (
            <RunResults run={run} />
          ) : (
            <section className="card empty">
              <h2>No run selected</h2>
              <p className="muted">Start an analysis or pick one from the history.</p>
            </section>
          )}
        </div>
      </main>
      <footer className="footer">
        Source code:{' '}
        <a href="https://github.com/theluu/ad-performance-aggregator" target="_blank" rel="noreferrer">
          github.com/theluu/ad-performance-aggregator
        </a>
      </footer>
    </div>
  )
}
