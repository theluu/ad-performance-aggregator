import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { RunForm } from './RunForm'
import * as api from '../api'
import type { RunSummary } from '../types'

vi.mock('../api')

const summary = { id: 'run-1', dataset: 'ad_data.csv', status: 'queued' } as RunSummary

describe('RunForm', () => {
  beforeEach(() => {
    vi.mocked(api.listDatasets).mockResolvedValue([
      { name: 'ad_data.csv', size_bytes: 1043304870 },
      { name: 'other.csv', size_bytes: 2048 },
    ])
    vi.mocked(api.createRun).mockResolvedValue(summary)
  })

  it('submits the selected dataset', async () => {
    const onStarted = vi.fn()
    render(<RunForm onStarted={onStarted} disabled={false} />)
    await screen.findByRole('option', { name: /other\.csv/ })
    await userEvent.selectOptions(screen.getByRole('combobox'), 'other.csv')
    await userEvent.click(screen.getByRole('button', { name: /run analysis/i }))
    await waitFor(() => expect(onStarted).toHaveBeenCalledWith(summary))
    expect(api.createRun).toHaveBeenCalledWith('other.csv')
  })

  it('shows the API error', async () => {
    vi.mocked(api.createRun).mockRejectedValue(new Error('unknown dataset'))
    render(<RunForm onStarted={vi.fn()} disabled={false} />)
    await screen.findByRole('option', { name: /ad_data\.csv/ })
    await userEvent.click(screen.getByRole('button', { name: /run analysis/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('unknown dataset')
  })

  it('disables the button while another run is active', async () => {
    render(<RunForm onStarted={vi.fn()} disabled />)
    await screen.findByRole('option', { name: /ad_data\.csv/ })
    expect(screen.getByRole('button', { name: /run analysis/i })).toBeDisabled()
  })
})
