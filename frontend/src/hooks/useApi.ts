import { useCallback, useEffect, useState } from 'react'
import { ApiError } from '../api/client'

/** Load data on mount / when deps change, exposing loading + error state and a reload() for refreshes after mutations. */
export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [loading, setLoading] = useState(true)
  const [tick, setTick] = useState(0)

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(fetcher, deps)
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    run()
      .then((d) => { if (!cancelled) { setData(d); setError(null) } })
      .catch((e) => { if (!cancelled) setError(e as ApiError) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [run, tick])

  return { data, error, loading, reload: () => setTick((t) => t + 1) }
}

import { api } from '../api/client'
import type { District, Paginated } from '../types'

export function useDistricts() {
  const { data } = useApi(() => api.get<Paginated<District>>('/districts/', { page_size: 200 }), [])
  return data?.results ?? []
}
