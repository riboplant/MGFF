import { useQuery } from '@tanstack/react-query'
import type { Country } from '../types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export function useCountries() {
  return useQuery<Country[]>({
    queryKey: ['countries'],
    queryFn: () =>
      fetch(`${API_BASE}/api/countries`).then((r) => {
        if (!r.ok) throw new Error(`countries fetch failed: ${r.status}`)
        return r.json()
      }),
    staleTime: Infinity,
  })
}
