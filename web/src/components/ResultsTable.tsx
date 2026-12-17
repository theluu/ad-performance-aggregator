import { formatInteger, formatMoney } from '../format'
import type { ResultRow } from '../types'

interface Props {
  title: string
  caption: string
  rows: ResultRow[]
  downloadHref: string
}

export function ResultsTable({ title, caption, rows, downloadHref }: Props) {
  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h3>{title}</h3>
          <p className="muted">{caption}</p>
        </div>
        <a className="button-link" href={downloadHref} download>
          Download CSV
        </a>
      </header>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Campaign</th>
              <th className="num">Impressions</th>
              <th className="num">Clicks</th>
              <th className="num">Spend (USD)</th>
              <th className="num">Conversions</th>
              <th className="num">CTR</th>
              <th className="num">CPA</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={row.campaign_id} className={index === 0 ? 'top-row' : undefined}>
                <td>{index + 1}</td>
                <td>{row.campaign_id}</td>
                <td className="num">{formatInteger(row.total_impressions)}</td>
                <td className="num">{formatInteger(row.total_clicks)}</td>
                <td className="num">{formatMoney(row.total_spend)}</td>
                <td className="num">{formatInteger(row.total_conversions)}</td>
                <td className="num">{row.CTR}</td>
                <td className="num">{row.CPA}</td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={8} className="muted">
                  No campaigns qualify.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
