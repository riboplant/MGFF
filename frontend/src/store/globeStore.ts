import { create } from 'zustand'

interface GlobeState {
  selectedCountry: string | null // ISO3
  setSelectedCountry: (iso3: string | null) => void
}

export const useGlobeStore = create<GlobeState>((set) => ({
  selectedCountry: null,
  setSelectedCountry: (iso3) => set({ selectedCountry: iso3 }),
}))
