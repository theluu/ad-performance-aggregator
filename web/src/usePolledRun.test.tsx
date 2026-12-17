import { act, renderHook } from '@testing-library/react'
import * as api from './api'
import type { RunDetail } from './types'
import { usePolledRun } from './usePolledRun'

vi.mock('./api')

const detail = (status: RunDetail['status']) => ({ id: 'r', status }) as RunDetail

describe('usePolledRun', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('keeps polling until the run is terminal, then stops', async () => {
    vi.mocked(api.getRun)
      .mockResolvedValueOnce(detail('running'))
      .mockResolvedValueOnce(detail('succeeded'))
    const { result } = renderHook(() => usePolledRun('r'))

    await act(async () => {})
    expect(result.current.run?.status).toBe('running')

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1000)
    })
    expect(result.current.run?.status).toBe('succeeded')

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })
    expect(api.getRun).toHaveBeenCalledTimes(2)
  })

  it('reports request errors', async () => {
    vi.mocked(api.getRun).mockRejectedValue(new Error('boom'))
    const { result } = renderHook(() => usePolledRun('r'))
    await act(async () => {})
    expect(result.current.error).toBe('boom')
  })

  it('does nothing without a run id', () => {
    renderHook(() => usePolledRun(null))
    expect(api.getRun).not.toHaveBeenCalled()
  })
})
