import { useQuery } from '@tanstack/react-query'
import { useFiltersStore } from '../store/filtersStore'
import type { FlowsResponse } from '../types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export function useFlows() {
  const { flowType, year } = useFiltersStore()

  return useQuery<FlowsResponse>({
    queryKey: ['flows', flowType, year],
    queryFn: async () => {
      const params = new URLSearchParams({
        flow_type: flowType,
        year_from: String(year),
        year_to: String(year),
        limit: '500',
      })
      const res = await fetch(`${API_BASE}/api/flows?${params}`)
      if (!res.ok) throw new Error('Failed to fetch flows')
      return res.json() as Promise<FlowsResponse>
    },
    staleTime: 5 * 60 * 1000, // 5 min
    retry: 2,
  })
}
