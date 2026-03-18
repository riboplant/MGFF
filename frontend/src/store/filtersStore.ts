import { create } from 'zustand'
import type { FlowType } from '../types'

interface FiltersState {
  flowType: FlowType
  year: number
  setFlowType: (flowType: FlowType) => void
  setYear: (year: number) => void
}

export const useFiltersStore = create<FiltersState>((set) => ({
  flowType: 'FDI',
  year: 2022,
  setFlowType: (flowType) => set({ flowType }),
  setYear: (year) => set({ year }),
}))
