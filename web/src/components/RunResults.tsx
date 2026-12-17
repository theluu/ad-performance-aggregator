import { lazy, Suspense } from 'react'
import { csvUrl } from '../api'
import { formatInteger, formatSeconds } from '../format'
import { isTerminal, type RunDetail } from '../types'
import { ResultsTable } from './ResultsTable'
import { StatusBadge } from './StatusBadge'

const MetricChart = lazy(() =>
  import('./MetricChart').then((module) => ({ default: module.MetricChart })),
)

export function RunResults({ run }: { run: RunDetail }) {
  return (
    <div className="stack">
      <section className="card">
        <header className="card-header">
          <div>
            <h2>{run.dataset}</h2>
            <p className="muted">Run {run.id}</p>
          </div>
          <StatusBadge status={run.status} />
        </header>
        {!isTerminal(run.status) && (
          <div role="status" className="progress-wrap">
            <div className="progress" aria-hidden="true" />
            <p>
              {run.status === 'queued' ? 'Queued…' : 'Processing…'} Large files take up to a minute.
              This page updates automatically.
            </p>
          </div>
        )}
        {run.status === 'failed' && (
          <p role="alert" className="error">
            {run.error ?? 'The run failed.'}
          </p>
        )}
        {run.status === 'succeeded' && (
          <dl className="stats">
            <div>
              <dt>Rows aggregated</dt>
              <dd>{formatInteger(run.rows_ok ?? 0)}</dd>
            </div>
            <div>
              <dt>Malformed rows skipped</dt>
              <dd>{formatInteger(run.rows_bad ?? 0)}</dd>
            </div>
            <div>
              <dt>Campaigns</dt>
              <dd>{formatInteger(run.campaigns ?? 0)}</dd>
            </div>
            <div>
              <dt>Processing time</dt>
              <dd>{formatSeconds(run.seconds)}</dd>
            </div>
          </dl>
        )}
        {run.status === 'succeeded' && (run.bad_samples?.length ?? 0) > 0 && (
          <details>
            <summary>Sample of skipped rows</summary>
            <ul className="samples">
              {run.bad_samples?.map((sample) => (
                <li key={sample}>
                  <code>{sample}</code>
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>
      {run.status === 'succeeded' && run.top_ctr && run.top_cpa && (
        <>
          <ResultsTable
            title="Top 10 by CTR"
            caption="Highest click-through rate (clicks / impressions)"
            rows={run.top_ctr}
            downloadHref={csvUrl(run.id, 'ctr')}
          />
          <section className="card">
            <h3>CTR by campaign (%)</h3>
            <Suspense fallback={<p className="muted">Loading chart…</p>}>
              <MetricChart rows={run.top_ctr} metric="CTR" label="CTR (%)" />
            </Suspense>
          </section>
          <ResultsTable
            title="Top 10 by lowest CPA"
            caption="Lowest cost per acquisition (spend / conversions); zero-conversion campaigns excluded"
            rows={run.top_cpa}
            downloadHref={csvUrl(run.id, 'cpa')}
          />
          <section className="card">
            <h3>CPA by campaign (USD)</h3>
            <Suspense fallback={<p className="muted">Loading chart…</p>}>
              <MetricChart rows={run.top_cpa} metric="CPA" label="CPA (USD)" />
            </Suspense>
          </section>
        </>
      )}
    </div>
  )
}
