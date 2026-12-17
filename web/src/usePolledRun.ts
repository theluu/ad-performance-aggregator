import { useEffect, useState } from 'react'
import { getRun } from './api'
import { isTerminal, type RunDetail } from './types'

const POLL_INTERVAL_MS = 1000

export function usePolledRun(runId: string | null) {
  const [run, setRun] = useState<RunDetail | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setRun(null)
    setError(null)
    if (runId === null) return
    let cancelled = false
    let timer: ReturnType<typeof setTimeout> | undefined

    const poll = async () => {
      try {
        const latest = await getRun(runId)
        if (cancelled) return
        setRun(latest)
        if (!isTerminal(latest.status)) timer = setTimeout(poll, POLL_INTERVAL_MS)
      } catch (caught) {
        if (cancelled) return
        setError(caught instanceof Error ? caught.message : 'Request failed')
      }
    }
    void poll()
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [runId])

  return { run, error }
}
