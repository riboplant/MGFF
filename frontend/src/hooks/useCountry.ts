import { useQuery } from '@tanstack/react-query'
import { useGlobeStore } from '../store/globeStore'
import { useFiltersStore } from '../store/filtersStore'
import type { CountryDetail } from '../types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export function useCountry() {
  const { selectedCountry } = useGlobeStore()
  const { flowType } = useFiltersStore()

  return useQuery<CountryDetail>({
    queryKey: ['country', selectedCountry, flowType],
    queryFn: async () => {
      const res = await fetch(
        `${API_BASE}/api/countries/${selectedCountry}?flow_type=${flowType}`,
      )
      if (!res.ok) throw new Error('Failed to fetch country')
      return res.json() as Promise<CountryDetail>
    },
    enabled: !!selectedCountry,
    staleTime: 5 * 60 * 1000,
    retry: 2,
  })
}
