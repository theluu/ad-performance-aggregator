import { formatSeconds, formatTimestamp } from '../format'
import type { RunSummary } from '../types'
import { StatusBadge } from './StatusBadge'

interface Props {
  runs: RunSummary[]
  selectedId: string | null
  onSelect: (id: string) => void
}

export function RunHistory({ runs, selectedId, onSelect }: Props) {
  return (
    <section className="card">
      <h2>History</h2>
      {runs.length === 0 ? (
        <p className="muted">No runs yet.</p>
      ) : (
        <ul className="history">
          {runs.map((run) => (
            <li key={run.id}>
              <button
                type="button"
                className={run.id === selectedId ? 'history-item selected' : 'history-item'}
                onClick={() => onSelect(run.id)}
              >
                <span className="history-name">{run.dataset}</span>
                <StatusBadge status={run.status} />
                <span className="muted">
                  {formatTimestamp(run.created_at)} · {formatSeconds(run.seconds)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
